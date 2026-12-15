"""Offline, resumable coverage for the shipped shader inventory. Never dispatches."""
import argparse
import csv
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import traceback
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from admit_all import family
from emit import library, llvm
from gather_evidence import digest, sha
from light_air import CODES, MATH, Light, sampler_offset
from optimize_workload import export
from rt_air import MORE, ROOT_SIG, RT
from ssa import OPS, Backend
from validate_optimized import invoke

ROUTES = ("rt", "lighting", "matrix")
COMPUTE = {"Cs", "compute"}
SHAPES = {"rt": {(8, 4, 1), (32, 1, 1)}, "lighting": {(4, 8, 1), (8, 8, 1)},
          "matrix": {(8, 8, 1), (16, 16, 1)}}
MISSING_STAGE = {"PS": "Ps", "VS": "Vs", "GS": "Gs", "ES": "Es",
                 "HS": "Hs", "LS": "Ls", "CS": "Cs", "fetch": "Fetch"}
BACKEND_ERRORS = (AssertionError, AttributeError, IndexError, KeyError, RuntimeError, TypeError, ValueError)
IO_ERRORS = (OSError, ValueError, subprocess.SubprocessError)


def status(state, reason="", **fields):
    return dict(status=state, reason=reason, **fields)


def write_json(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    temp.replace(path)


def display_family(name):
    name = re.sub(r"_(?:Wrapped|Unwrapped)$", "", name)
    name = re.sub(r"_[0-9a-f]{8}$", "", name)
    labels = (("CS_Gather_Classified", "Gather"), ("CS_ClassifyRayTiles", "Classifier"),
              ("CS_GenerateShadowMasks", "Lighting"), ("CS_RaytracingResolve", "Resolve"))
    for prefix, label in labels:
        if name.startswith(prefix):
            return label
    if "MatMul" in name:
        return "MatMul"
    if name.startswith("CS_"):
        return family(dict(family="Other", name=name))
    return re.sub(r"^(PS|VS|MS|GS|ES|HS|DS|LS|CS)_", "", name) or "Unnamed"


def inventory(directory):
    rows, programs, engine = {}, defaultdict(set), defaultdict(set)
    with (directory / "sources.tsv").open() as stream:
        for src in csv.DictReader(stream, delimiter="\t"):
            identity = src["blake3"] or f"{src['file']}:{src['offset']}"
            row = rows.setdefault(identity, dict(id=identity, shader=src["blake3"][:16], stage=src["stage"],
                                                  kind="container", sources=[], pack_roles=[]))
            row["sources"].append(src)
            for key in filter(None, src["programs"].split(",")):
                native_stage, program = key.split(":")
                programs[program].add((identity, native_stage))
                if src["engine"]:
                    engine[src["engine"]].add(identity)
    packs = defaultdict(set)
    with (directory / "pack.tsv").open() as stream:
        for packed in csv.DictReader(stream, delimiter="\t"):
            role, program, variant = (packed[k] for k in ("role", "program", "fspx_blake3"))
            matches = programs[program]
            if role == "CS":
                matches = {(key, stage) for key, stage in matches if stage == "Cs"}
            exact = matches & {(key, stage) for key, stage in matches if key in engine[packed["engine"]]}
            if exact:
                matches = exact
            if variant or not matches:
                identity = variant or f"pack:{role}:{program}"
                row = rows.setdefault(identity, dict(id=identity, shader=variant[:16],
                    stage=MISSING_STAGE[role], kind="packed_variant" if variant else "pack_only",
                    sources=[], pack_roles=[], pack_reason=packed["reason"], related_containers=[]))
                row["related_containers"] = sorted(set(row["related_containers"]) | {key for key, _ in matches})
                packs[identity].add(role)
            for key, _ in matches:
                packs[key].add(role)
    for key, row in rows.items():
        row["pack_roles"] = sorted(packs[key])
        row["names"] = sorted({s["name"] for s in row["sources"] if s["name"]})
        row["family"] = display_family(row["names"][0]) if row["names"] else "Unnamed"
    return rows


def error_record(error, phase):
    frame = next((f for f in reversed(traceback.extract_tb(error.__traceback__))
                  if f.name != "need"), None)
    text = f"{type(error).__name__}: {error}"
    code = frame.line if frame and frame.line else ""
    context = (text + " " + code).lower()
    if phase == "llvm":
        group = "LLVM verification"
    elif phase == "metallib":
        group = "metallib packaging"
    elif any(x in context for x in ("root abi", "'layout'", "root binding")):
        group = "root layout"
    elif any(x in context for x in ("'threads'", "workgroup", "barrier mode", "reduction mode", "unknown shared type")):
        group = "workgroup, LDS or wave semantics"
    elif any(x in context for x in ("texture", "sampler", "stride", "descriptor", "binding", "buffer", "heap class", "dynamic offset")) and not (
            code.startswith("need(CODES") or code.startswith("need(fn.startswith")):
        group = "resource or binding form"
    elif any(x in context for x in ("'operation'", "dx.op.", "need(codes", "name,code", "'extract from'", "unarybits")):
        group = "unsupported operation"
    else:
        group = "lowering constraint"
    return status("failed", text, category=group, check=code,
                  location=f"{Path(frame.filename).name}:{frame.lineno}" if frame else "")


def scan_features(graph, layout):
    _, x, y, z, words, root = graph.split("\n", 1)[0].split()
    threads = tuple(map(int, (x, y, z)))
    words, root = int(words), int(root)
    blockers = {route: set() for route in ROUTES}
    layout_signature = layout.splitlines()[0]
    for route, checks in blockers.items():
        if root != 32:
            checks.add("32-byte inline root payload")
        if threads not in SHAPES[route]:
            checks.add("workgroup geometry")
    if words:
        blockers["rt"].add("RT shared memory")
    if layout_signature != ROOT_SIG:
        blockers["rt"].add("RT root signature")

    calls, ops, annotations = set(), set(), set()
    constants = {}
    for line in graph.splitlines()[1:]:
        fields = line.split()
        if len(fields) < 3:
            continue
        key, _, op, *operands = fields
        if key.startswith("c") and op in ("int", "record"):
            constants[key] = operands
        if not key.startswith("v") or not key[1:].isdigit():
            continue
        if op in ("atomic", "cmpxchg"):
            ops.add(f"raw {op}" + (f" {operands[0]}" if op == "atomic" else ""))
        elif op == "call":
            name = operands[0].removeprefix("dx.op.")
            values = constants.get(operands[1], []) if len(operands) >= 2 else []
            opcode = int(values[0]) if len(values) == 1 and values[0].lstrip("-").isdigit() else None
            calls.add((name, opcode))
            if name == "annotateHandle":
                properties = constants.get(operands[-1], [])
                if len(properties) == 2 and all(c in constants and len(constants[c]) == 1 for c in properties):
                    annotations.add(tuple(constants[c][0] for c in properties))
    supported = {
        "matrix": {name: {code} for name, code in OPS.items()},
        "lighting": {**{name: {code} for name, code in CODES.items()},
                     **{name: set(codes) for name, codes in MATH.items()}, "unaryBits.i32": {31, 32}},
    }
    supported["rt"] = {**supported["lighting"], **{name: {code} for name, code in MORE.items()},
                       "unary.f32": supported["lighting"]["unary.f32"] | {27, 28},
                       "unaryBits.i32": {31, 32, 33}}
    for route, checks in blockers.items():
        checks.update(ops)
        checks.update(f"DXIL {name} opcode {opcode}" for name, opcode in calls
                      if opcode not in supported[route].get(name, set()))
    return dict(threads=list(threads), lds_words=words, root_bytes=root, layout=layout,
                resource_properties=sorted(annotations), selector_blockers={k: sorted(v) for k, v in blockers.items()})


def lower(graph, layout, route, case):
    attempt = dict(selector=route)
    if route == "lighting":
        attempt["sampler_offset"] = sampler_offset(layout)
    try:
        backend = {"rt": lambda: RT(graph, layout), "lighting": lambda: Light(graph, layout),
                   "matrix": lambda: Backend(graph, "inline")}[route]()
        ir = backend.render()
        if "dx.op" in ir:
            raise ValueError("unlowered DXIL operation in AIR")
        attempt["air"] = status("passed")
    except BACKEND_ERRORS as error:
        attempt["air"] = error_record(error, "air")
        return attempt, None
    try:
        with llvm.create_context() as ctx, llvm.parse_assembly(ir, context=ctx) as module:
            module.verify()
            if route != "matrix":
                passes = llvm.create_module_pass_manager()
                passes.add_instruction_combining_pass()
                passes.add_cfg_simplification_pass()
                passes.add_gvn_pass()
                passes.add_dead_code_elimination_pass()
                passes.run(module)
                module.verify()
            attempt["llvm"] = status("passed")
            ir, bitcode = str(module), module.as_bitcode()
    except BACKEND_ERRORS as error:
        attempt["llvm"] = error_record(error, "llvm")
        return attempt, None
    try:
        blob = library(bitcode, b"main")
        path = case / f"{sha(blob)}.metallib"
        path.write_bytes(blob)
        (case / f"{route}.ll").write_text(ir)
        attempt["metallib"] = status("passed", path=str(path), sha256=path.stem)
        return attempt, path
    except (*BACKEND_ERRORS, OSError) as error:
        attempt["metallib"] = error_record(error, "metallib")
        return attempt, None


def probe(args, env, row, dxil, lib, route, case):
    threads = tuple(row["threads"])
    standalone = subprocess.run([args.probe, "probe", lib, *map(str, threads)], env=env,
                                capture_output=True, text=True, timeout=45)
    detail = standalone.stdout + standalone.stderr
    (case / f"{route}.metal.log").write_text(detail)
    pipeline = status("passed" if standalone.returncode == 0 else "failed",
                      "" if standalone.returncode == 0 else detail.strip() or f"exit {standalone.returncode}")
    if standalone.returncode:
        return pipeline, status("blocked", "Metal pipeline creation failed")
    try:
        expected, metadata, _ = invoke(args.probe, args.bridge, dxil, row["id"],
                                      dict(env, WINMAC_DIRECT_AIR="0"), case / f"{route}.msc.log")
        if expected != threads:
            return pipeline, status("failed", f"MSC threadgroup {expected} differs from graph {threads}")
    except IO_ERRORS as error:
        return pipeline, status("unverified", f"MSC reference unavailable: {error}")
    mask = 7 if route == "rt" else 5
    key = f"{row['id']}:{row['rooted_dxil']}"
    entry = dict(shader=row["id"][:16], family=row["family"], metallib=lib.stem,
                 threads=list(threads), width=metadata[0], shared=metadata[1], buffer_mask=mask, validated=False)
    # A single probe process sees this throwaway manifest. No runtime seed is published.
    with tempfile.TemporaryDirectory(dir=case) as scratch:
        scratch = Path(scratch)
        shutil.copyfile(lib, scratch / lib.name)
        write_json(scratch / "manifest-v1.json", dict(version=1, pipelines={key: entry}))
        try:
            actual, direct, trace = invoke(args.probe, args.bridge, dxil, row["id"],
                dict(env, WINMAC_DIRECT_AIR="experimental", WINMAC_DIRECT_AIR_DIR=str(scratch)), case / f"{route}.bridge.log")
        except IO_ERRORS as error:
            return pipeline, status("unverified", f"bridge probe unavailable: {error}")
    selected = f"direct-air selected shader={entry['shader']} handle=" in trace
    if not selected or actual != threads or metadata[:2] != direct[:2] or direct[2] < math.prod(threads):
        detail = "; ".join(line for line in trace.splitlines() if "direct-air fallback" in line)
        return pipeline, status("failed", detail or "bridge selection or pipeline metadata mismatch", buffer_mask=mask)
    return pipeline, status("passed", buffer_mask=mask, simd_width=direct[0], shared_bytes=direct[1])


def historical_graph(rows, options):
    for previous in rows:
        graph = Path(previous.get("graph_path", "/nonexistent"))
        config = graph.with_suffix(".options")
        if graph.is_file() and config.is_file() and config.read_text().strip() == options:
            if digest(graph) == previous["exact_graph"]:
                dxil = graph.with_suffix(".dxil")
                if dxil.is_file() and digest(dxil) == previous["rooted_dxil"] and graph.with_suffix(".layout").is_file():
                    return graph, previous
    return None, None


def examine(args, env, row, options, history, admission):
    phase_names = ("graph", "air", "llvm", "metallib", "metal_pipeline", "abi")
    row["runtime_admission"] = status("unchanged", "the census never modifies runtime manifests")
    if row["stage"] not in COMPUTE | {"unknown"}:
        row.update({p: status("unsupported_stage", f"{row['stage']}: Direct AIR only exports and lowers compute")
                    for p in phase_names})
        return row
    source = args.inventory / "containers" / f"{row['id']}.cdxil"
    if not source.is_file() or row["stage"] == "unknown":
        reason = (row.get("pack_reason") or next((s["reason"] for s in row["sources"] if s["reason"]), "")
                  or "no source container or identifiable native stage")
        row["graph"] = status("unavailable", reason)
        row.update({p: status("blocked", "SSA graph unavailable") for p in phase_names[1:]})
        return row

    case = args.out / "cases" / row["id"]
    checkpoint = case / "result.json"
    if checkpoint.is_file():
        return json.loads(checkpoint.read_text())
    case.mkdir(exist_ok=True)
    graph_path, previous = historical_graph(history, options)
    if graph_path is None:
        graph_path = case / "source.ssa"
        try:
            config = options + "\n"
            exported = export(args.exporter, source, config, graph_path)
            if not exported or not graph_path.is_file():
                log = graph_path.with_suffix(".log").read_text().strip()
                raise ValueError(log or "exporter did not produce the selected SSA graph")
        except IO_ERRORS as error:
            row["graph"] = status("failed", str(error))
            row.update({p: status("blocked", "SSA export failed") for p in phase_names[1:]})
            if not isinstance(error, (subprocess.TimeoutExpired, OSError)):
                write_json(checkpoint, row)
            return row
        row["graph"] = status("passed", path=str(graph_path))
    else:
        row["graph"] = status("passed", path=str(graph_path), reused=True)
    graph = graph_path.read_text()
    dxil = graph_path.with_suffix(".dxil")
    layout = graph_path.with_suffix(".layout").read_text()
    row["rooted_dxil"] = digest(dxil)
    row.update(scan_features(graph, layout))
    key = f"{row['id']}:{row['rooted_dxil']}"
    prior = admission.get(key)
    if prior:
        row["runtime_admission"] = status("already_admitted", execution_evidence=prior["entry"]["execution_evidence"])
    if previous and prior:
        lib = Path(prior["artifact"])
        if lib.is_file() and digest(lib) == prior["entry"]["metallib"]:
            for phase in phase_names[1:]:
                row[phase] = status("passed", reused=True)
            row["metallib"].update(path=str(lib), sha256=lib.stem)
            row["abi"].update(buffer_mask=prior["entry"]["buffer_mask"])
            row["attempts"] = []
            write_json(checkpoint, row)
            return row

    row["attempts"] = []
    # Contract failures stay distinct from an exception raised inside an eligible selector.
    for route in ROUTES:
        structural = set(row["selector_blockers"][route]) & {
            "32-byte inline root payload", "workgroup geometry", "RT shared memory", "RT root signature"}
        if structural:
            row["attempts"].append(dict(selector=route, air=status("refused", ", ".join(sorted(structural)),
                                                                 category="selector contract")))
            continue
        attempt, lib = lower(graph, layout, route, case)
        row["attempts"].append(attempt)
        if lib:
            try:
                attempt["metal_pipeline"], attempt["abi"] = probe(args, env, row, dxil, lib, route, case)
            except IO_ERRORS as error:
                attempt["metal_pipeline"] = status("unverified", str(error))
            if attempt.get("abi", {}).get("status") == "passed":
                break
    for phase in phase_names[1:]:
        states = [attempt[phase] for attempt in row["attempts"] if phase in attempt]
        passed = next((state for state in states if state["status"] == "passed"), None)
        if passed:
            row[phase] = passed
        elif states:
            row[phase] = states[0] if len(states) == 1 else status("failed", "all attempted selectors refused",
                                                                  categories=sorted({s.get("category", s["status"]) for s in states}))
        else:
            row[phase] = status("blocked", "preceding phase did not succeed")
    transient = any(a.get("metal_pipeline", {}).get("status") == "unverified" or
                    a.get("abi", {}).get("status") == "unverified" for a in row["attempts"])
    if not transient:
        write_json(checkpoint, row)
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("inventory", "profile", "previous", "admission", "exporter", "probe", "bridge", "converter", "out"):
        p.add_argument(name, type=lambda path: Path(path).resolve())
    p.add_argument("--jobs", type=int, default=6)
    args = p.parse_args()
    if args.jobs < 1:
        p.error("--jobs must be positive")
    history = defaultdict(list)
    for row in json.loads(args.previous.read_text())["results"]:
        if row.get("original_blake3"):
            history[row["original_blake3"]].append(row)
    admission = {row["key"]: row for row in json.loads(args.admission.read_text())["results"] if row["admitted"]}
    options = args.profile.read_text().strip()
    inputs = {str(path): digest(path) for path in (args.profile, args.previous, args.admission, args.exporter,
        args.probe, args.bridge, args.converter, args.inventory / "sources.tsv", args.inventory / "pack.tsv",
        *(Path(__file__).with_name(f) for f in ("pack_census.py", "ssa.py", "light_air.py", "rt_air.py", "emit.py")))}
    args.out.mkdir(parents=True, exist_ok=True)
    stamp = args.out / "inputs.json"
    if stamp.exists() and inputs != json.loads(stamp.read_text()):
        p.error("census inputs changed; choose a fresh output directory")
    write_json(stamp, inputs)
    (args.out / "cases").mkdir(exist_ok=True)
    env = {key: val for key, val in os.environ.items() if not key.startswith(("WINMAC_", "MTL_"))}
    env.update(WINMAC_MSC_LIB=str(args.converter), WINMAC_METAL_NO_CACHE="1")
    rows = inventory(args.inventory)
    print(f"Inventoried {len(rows)} unique rows {dict(Counter(row['stage'] for row in rows.values()))}", flush=True)
    ordered = sorted(rows.values(), key=lambda row: (row["stage"] not in COMPUTE, row["id"]))

    def run(row):
        return examine(args, env, row, options, history.get(row["id"], ()), admission)

    partial = args.out / "results.jsonl.partial"
    with ThreadPoolExecutor(max_workers=args.jobs) as pool, partial.open("w", buffering=1) as stream:
        for count, row in enumerate(pool.map(run, ordered), 1):
            stream.write(json.dumps(row, separators=(",", ":")) + "\n")
            if count == 1 or count % 200 == 0 or count == len(rows):
                print(f"{count}/{len(rows)} complete", flush=True)
    partial.replace(args.out / "results.jsonl")


if __name__ == "__main__":
    main()
