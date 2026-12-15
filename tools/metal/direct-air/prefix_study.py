"""Prepare exact optimized-parent pairs for offline coefficient-prefix evaluation."""
import argparse
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from gather_evidence import digest, sha
from optimize_workload import emit_air, options_for_capture
from validate_optimized import invoke


def emit_graph(exporter, source, options, stem, study):
    config = stem.with_suffix(".options")
    config.write_text(options)
    env = {key: value for key, value in os.environ.items() if not key.startswith("STUDY_")}
    env.update(STUDY_SSA=str(stem), STUDY_PREFIX=study)
    if study == "all":
        env["STUDY_STABLE_INPUTS"] = "checked"
    result = subprocess.run([exporter, source, config], env=env, capture_output=True, text=True, timeout=120)
    stem.with_suffix(".log").write_text(result.stdout + result.stderr)
    if result.returncode:
        raise ValueError(f"prefix exporter failed at {stem}")
    return result.stderr


def validate_pipelines(args, directory, row, dxil, artifact):
    env = {key: value for key, value in os.environ.items() if not key.startswith(("WINMAC_", "MTL_"))}
    env.update(WINMAC_DIRECT_AIR="0", WINMAC_METAL_NO_CACHE="1", WINMAC_MSC_LIB=str(args.converter))
    threads, metadata, _ = invoke(args.probe, args.bridge, dxil, row["original_blake3"], env,
                                   directory/"prefix.msc.log")
    if threads != tuple(row["threads"]) or metadata[:2] != (32, 0):
        raise ValueError("MSC pipeline changed the retained Resolve geometry or shared memory")
    probe = subprocess.run([args.probe, "probe", artifact, *map(str, threads)], env=env,
                           capture_output=True, text=True, timeout=120)
    (directory/"prefix.direct.log").write_text(probe.stdout + probe.stderr)
    if probe.returncode or "width=32 shared=0" not in probe.stdout:
        raise ValueError("Direct AIR candidate failed offline pipeline creation")


def prepare(args, row, parent, options):
    stem = args.out / row["shader"]
    stem.mkdir()
    entry = dict(shader=row["shader"], name=row["name"], gpu_ms=row["gpu_ms"],
                 dispatch=row["dispatch"], indirect_slots=row["indirect_slots"])
    try:
        parent_graph = Path(parent["case"]) / "optimized.ssa"
        retained_options = parent_graph.with_suffix(".options")
        live = retained_options.read_text() if retained_options.is_file() else options_for_capture(row["options"][0], options)
        scan = stem / "parent.ssa"
        log = emit_graph(args.exporter, row["source"], live, scan, "scan")
        exact = (digest(scan) == digest(parent_graph)
                 and digest(scan.with_suffix(".dxil")) == parent["optimized_dxil"])
        if not exact:
            raise ValueError("optimized parent graph or rooted DXIL differs")
        sites = len(re.findall(r"^candidate ", log, re.M))
        entry.update(exact_parent=True, sites=sites)
        if not sites or not args.fixture_contract:
            return entry
        candidate = stem / "prefix.ssa"
        changes = emit_graph(args.exporter, row["source"], live, candidate, "all")
        if len(re.findall(r"^transform ", changes, re.M)) != sites:
            raise ValueError("rewrite count differs from scan")
        for suffix in (".layout", ".root"):
            if candidate.with_suffix(suffix).read_bytes() != scan.with_suffix(suffix).read_bytes():
                raise ValueError(f"rewritten binding layout changed ({suffix})")
        graph = candidate.read_text()
        if graph.split("\n", 1)[0] != scan.read_text().split("\n", 1)[0]:
            raise ValueError("rewritten graph changed its threadgroup or LDS geometry")
        blob, ir = emit_air(graph, candidate.with_suffix(".layout").read_text(), row["family"])
        artifact = stem / f"{sha(blob)}.metallib"
        artifact.write_bytes(blob)
        candidate.with_suffix(".ll").write_text(ir)
        dxil = candidate.with_suffix(".dxil")
        entry.update(candidate_dxil=str(dxil), candidate_sha256=digest(dxil), direct_air=str(artifact))
        if args.probe:
            validate_pipelines(args, stem, row, dxil, artifact)
            entry["pipelines_created"] = True
    except (AssertionError, OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        entry["refusal"] = str(error)
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("exporter", "census", "optimized", "out"):
        parser.add_argument(opt, type=lambda p: Path(p).resolve())
    parser.add_argument("--shader", action="append", help="limit to a shader, repeatable")
    parser.add_argument("--jobs", default=3, type=int)
    parser.add_argument("--fixture-contract", action="store_true",
                        help="emit comparison files for synthetic replay assuming stable, valid and disjoint reads")
    for opt in ("probe", "bridge", "converter"):
        parser.add_argument("--"+opt, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if any((args.probe, args.bridge, args.converter)) and not (
            args.fixture_contract and args.probe and args.bridge and args.converter):
        parser.error("offline pipeline checking requires --fixture-contract, --probe, --bridge and --converter")
    data = json.loads(args.optimized.read_text())
    capture = {row["shader"]: row for row in json.loads(args.census.read_text())["results"]}
    parents = [row for row in data["results"]
               if "artifact" in row and (not args.shader or row["shader"] in args.shader)]
    args.out.mkdir(parents=True, exist_ok=False)
    def one(parent):
        return prepare(args, capture[parent["shader"]], parent, data["options"])
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(one, parents))
    (args.out / "results.json").write_text(json.dumps(rows, indent=2) + "\n")
    print(len(rows), "shaders,", sum(r.get("sites", 0) for r in rows), "matching sites,",
          sum("direct_air" in r for r in rows), "offline candidates")
    return int(any("refusal" in r for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
