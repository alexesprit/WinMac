"""Recheck retained undefined-Lighting-lane census rows without dispatching."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from light_air import sampler_offset
from pack_census import IO_ERRORS, lower, probe, status, write_json
from pack_report import root_argument_check
from study_environment import offline_environment


def affected(row):
    return any(a["selector"] == "lighting" and "undefined value '%lane'" in a.get("llvm", {}).get("reason", "")
               for a in row.get("attempts", []))


def check(args, env, original):
    case = args.out / original["id"]
    case.mkdir()
    graph = Path(original["graph"]["path"])
    dxil = graph.with_suffix(".dxil")
    attempt, lib = lower(graph.read_text(), original["layout"], "lighting", case)
    if lib:
        try:
            attempt["metal_pipeline"], attempt["bridge_abi"] = probe(args, env, original, dxil, lib, "lighting", case)
            attempt["root_arguments"] = root_argument_check(original, sampler_offset(original["layout"]))
        except IO_ERRORS as error:
            attempt["metal_pipeline"] = status("unverified", str(error))
    result = {k: original[k] for k in ("id", "kind", "family", "threads", "rooted_dxil")}
    write_json(case / "result.json", dict(result, **attempt))
    return dict(result, **attempt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("census", "probe", "bridge", "converter", "out"):
        parser.add_argument(arg, type=lambda path: Path(path).resolve())
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    with args.census.open() as stream:
        inputs = [row for row in map(json.loads, stream) if affected(row)]
    if not inputs:
        parser.error("no retained Lighting lane failures")
    args.out.mkdir()
    env = offline_environment(args.converter)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda row: check(args, env, row), inputs))
    write_json(args.out / "results.json", results)
    phases = ("air", "llvm", "metal_pipeline", "bridge_abi", "root_arguments")
    for key in phases:
        print(key, sum(r.get(key, {}).get("status") == "passed" for r in results), "/", len(results))
    return int(any(r.get(key, {}).get("status") != "passed" for r in results for key in phases))


if __name__ == "__main__":
    raise SystemExit(main())
