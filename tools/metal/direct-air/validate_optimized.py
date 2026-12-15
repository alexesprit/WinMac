"""Check optimized MSC and Direct AIR pipelines on Metal without dispatching shaders."""
import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from gather_evidence import digest

GEOMETRY = re.compile(r"bridge created pipeline (\d+)x(\d+)x(\d+)")
METADATA = re.compile(r"bridge metadata width=(\d+) shared=(\d+) max_threads=(\d+)")


def invoke(probe, bridge, reference, identity, environment, log):
    result = subprocess.run([probe, bridge, reference, identity, "pso-only"], env=environment,
                            capture_output=True, text=True, timeout=45)
    output = result.stdout + result.stderr
    log.write_text(output)
    geometry = GEOMETRY.search(output)
    metadata = METADATA.search(output)
    if result.returncode or not geometry or not metadata:
        raise ValueError(f"pipeline creation failed; see {log}")
    return tuple(map(int, geometry.groups())), tuple(map(int, metadata.groups())), output


def validate(args):
    compiled = json.loads(args.pairs.read_text())
    args.out.mkdir(parents=True, exist_ok=False)
    seed = args.out / "seed"
    seed.mkdir()
    reports = []
    entries = {}
    base = {k: v for k, v in os.environ.items() if not k.startswith("WINMAC_") and k != "MTL_SHADER_VALIDATION"}
    base["WINMAC_MSC_LIB"] = str(args.converter)
    scratch = args.out / "validation-candidates"
    scratch.mkdir()
    (scratch / "manifest-v1.json").write_text("{}")
    for case in compiled["results"]:
        result = {k: v for k, v in case.items() if k != "row"}
        reports.append(result)
        if "row" not in case:
            continue
        row = case["row"].copy()
        reference = Path(case["optimized_reference"])
        artifact = Path(case["artifact"])
        identity = case["original_blake3"]
        key = f"{identity}:{case['optimized_dxil']}"
        if digest(reference) != case["optimized_dxil"] or digest(artifact) != row["metallib"]:
            raise ValueError(f"{case['shader']}: optimized files differ from their recorded identity")
        label = Path(case["case"]).name
        try:
            msc_env = dict(base, WINMAC_DIRECT_AIR="0", WINMAC_METAL_NO_CACHE="1")
            if case["shader"] in args.save_msc:
                cache = args.out / "msc-ir" / label
                msc_env = dict(base, WINMAC_DIRECT_AIR="0", WINMAC_METAL_CACHE=str(cache))
            threads, msc, _ = invoke(args.probe, args.bridge, reference, identity, msc_env, args.out / f"{label}.msc.log")
            if threads != tuple(row["threads"]):
                raise ValueError("MSC threadgroup differs from optimized graph")
            result["msc_pso"] = True
            row.update(width=msc[0], shared=msc[1])

            local = scratch / artifact.name
            if not local.exists():
                shutil.copyfile(artifact, local)
            (scratch / "manifest-v1.json").write_text(json.dumps(dict(version=1, pipelines={key: row})))
            direct_env = dict(base, WINMAC_DIRECT_AIR="experimental", WINMAC_METAL_NO_CACHE="1",
                              WINMAC_DIRECT_AIR_DIR=str(scratch))
            actual, direct, trace = invoke(args.probe, args.bridge, reference, identity, direct_env,
                                           args.out / f"{label}.direct.log")
            if f"direct-air selected shader={case['shader']} handle=" not in trace:
                raise ValueError(f"bridge used MSC fallback; see {label}.direct.log")
            if actual != threads or direct[:2] != msc[:2] or direct[2] < threads[0]*threads[1]*threads[2]:
                raise ValueError("Direct AIR execution width, static shared memory or geometry differs")
            result.update(direct_pso=True, width=msc[0], shared=msc[1])
            entries[key] = row
            dst = seed / artifact.name
            if not dst.exists():
                shutil.copyfile(artifact, dst)
        except ValueError as error:
            result["pso_refusal"] = str(error)
            print(label, error, flush=True)
        if len(reports) % 20 == 0:
            print(f"{len(entries)} admitted after {len(reports)} checks", flush=True)
    (seed / "manifest-v1.json").write_text(json.dumps(dict(version=1, pipelines=entries), indent=2)+"\n")
    (args.out / "results.json").write_text(json.dumps(dict(options=compiled["options"], results=reports), indent=2)+"\n")
    print(f"{len(entries)} matched optimized MSC / Direct AIR pipelines admitted")
    return 0 if entries else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pairs", type=Path)
    parser.add_argument("probe", type=Path)
    parser.add_argument("bridge", type=Path)
    parser.add_argument("converter", type=Path)
    parser.add_argument("out", type=lambda p: Path(p).resolve())
    parser.add_argument("--save-msc", action="append", default=[], help="keep the runtime converter IR cache for a fixture shader")
    raise SystemExit(validate(parser.parse_args()))


if __name__ == "__main__":
    main()
