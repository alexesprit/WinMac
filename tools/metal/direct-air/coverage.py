"""Audit exact live compute identities and prepare the stock expanded candidate set."""
import argparse
import csv
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from census import failure_group
from emit import library, llvm
from gather_evidence import digest, sha
from optimize_workload import emit_air, export
from prepare_workload import match_pipeline, workload_candidates
from ssa import Backend


AIR_ERRORS = (AssertionError, IndexError, KeyError, RuntimeError, ValueError, TypeError)


def supplemental_air(graph, threads, root_size, layout):
    """Try the existing Lighting and matrix selectors for compile-only census coverage."""
    if root_size != 32:
        return None
    if threads in ([4, 8, 1], [8, 8, 1]):
        try:
            blob, ir = emit_air(graph, layout, "Lighting")
            return "lighting", blob, ir
        except AIR_ERRORS:
            pass
    if threads in ([8, 8, 1], [16, 16, 1]):
        try:
            ir = Backend(graph, "inline").render()
            if "dx.op" in ir:
                raise ValueError("unlowered DXIL operation")
            with llvm.create_context() as ctx, llvm.parse_assembly(ir, context=ctx) as module:
                module.verify()
                return "matrix", library(module.as_bitcode(), b"main"), ir
        except AIR_ERRORS:
            pass
    return None


def family_of(name):
    if name.startswith("CS_Gather_Classified_"):
        return "Gather"
    if name.startswith("CS_ClassifyRayTiles_"):
        return "Classifier"
    return "Other"


def entry_for(args, row, names, seed, hashes):
    shader = row["shader"]
    name = names.get(shader, "")
    family = family_of(name)
    old_status = match_pipeline(row, seed, args.seed, hashes.get(row["source"]))
    row.update(name=name, family=row.get("family", family), prior_admission=old_status)
    if "rooted_dxil" not in row or "original_blake3" not in row:
        return dict(row, status=old_status)
    case = args.out / f"{shader}-{row['rooted_dxil']}"
    case.mkdir()
    attempts = []
    for index, options in enumerate(row["options"]):
        stem = case / f"case-{index}.ssa"
        exported = export(args.exporter, row["source"], options, stem)
        reference = stem.with_suffix(".dxil")
        exact = reference.exists() and digest(reference) == row["rooted_dxil"]
        attempts.append(dict(exact=exact, graph=exported, log=str(stem.with_suffix(".log"))))
        if exact and exported:
            break
    else:
        status = "exact graph unavailable" if any(x["exact"] for x in attempts) else "rooted DXIL not reproduced"
        return dict(row, status=status, attempts=attempts)
    graph = stem.read_text()
    threads_and_layout = graph.split("\n", 1)[0].split()[1:]
    threads = list(map(int, threads_and_layout[:3]))
    row.update(graph=True, exact_graph=digest(stem), attempts=attempts,
               shared_words=int(threads_and_layout[3]), root_size=int(threads_and_layout[4]),
               graph_path=str(stem), reference=str(reference))
    if threads != row["threads"]:
        return dict(row, status="threadgroup mismatch")
    binding = stem.with_suffix(".layout").read_text()
    try:
        blob, ir = emit_air(graph, binding, row["family"])
        selector = "lighting" if row["family"] == "Lighting" else "rt"
    except AIR_ERRORS as error:
        extra = supplemental_air(graph, threads, row["root_size"], binding)
        if extra is None:
            return dict(row, status="AIR refused", failure=failure_group(error), detail=f"{type(error).__name__}: {error}")
        selector, blob, ir = extra
    artifact = case / f"{sha(blob)}.metallib"
    artifact.write_bytes(blob)
    stem.with_suffix(".ll").write_text(ir)
    key = f"{row['original_blake3']}:{row['rooted_dxil']}"
    old = seed.get(key)
    row.update(air_verified=True, metallib=str(artifact), status="compiled", selector=selector,
               matches_prior_artifact=bool(old and old["metallib"] == artifact.stem))
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("workload", type=Path)
    p.add_argument("seed", type=Path)
    p.add_argument("exporter", type=lambda path: Path(path).resolve())
    p.add_argument("inventory", type=Path, help="Astra's retained name ledger")
    p.add_argument("out", type=lambda path: Path(path).resolve())
    p.add_argument("--jobs", type=int, default=3)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    with args.inventory.open() as stream:
        names = {row["hash"]:row["name"] for row in csv.DictReader(stream)}
    workload = json.loads(args.workload.read_text())
    seed = json.loads((args.seed / "manifest-v1.json").read_text())["pipelines"]
    rows = list(workload_candidates(workload))
    sources = sorted({row["source"] for row in rows if row["source"] and Path(row["source"]).is_file()})
    hashes = {}
    for start in range(0, len(sources), 128):
        chunk = sources[start:start + 128]
        values = subprocess.check_output([args.exporter, "--hash", *chunk], text=True).splitlines()
        if len(values) != len(chunk) or any(not re.fullmatch("[0-9a-f]{64}", value) for value in values):
            raise ValueError("invalid captured source digest")
        hashes.update(zip(chunk, values))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda row: entry_for(args, row, names, seed, hashes), rows))
    (args.out / "coverage.json").write_text(json.dumps(dict(results=results), indent=2) + "\n")
    print(f"{len(results)} exact pipeline candidates", flush=True)


if __name__ == "__main__":
    main()
