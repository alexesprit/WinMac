"""Build a separate strict manifest from all compiled capture candidates."""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from gather_evidence import digest
from validate_optimized import invoke


def family(row):
    if row["family"] != "Other":
        return row["family"]
    name = re.sub(r"_[0-9a-f]{8}$", "", row["name"])
    for prefix, label in (("CS_RaytracingResolve", "Resolve"), ("CS_Primary_", "Primary"),
                          ("CS_IrradianceCache_", "IrradianceCache"), ("CS_ScreenProbe", "ScreenProbes"),
                          ("CS_LightMixer_", "LightMixer"), ("LightMixOutput", "LightMixer"),
                          ("CS_MinMaxDilate", "MinMaxDilate"), ("CS_ResolveToGBufferTiled", "ResolveToGBufferTiled")):
        if name.startswith(prefix):
            return label
    if row.get("selector") == "matrix":
        return "MatMul"
    return name.removeprefix("CS_") or "Other"


def check_pipeline(args, base, cases, prior, row):
    reference = Path(row["captured_dxil"])
    artifact = Path(row["metallib"])
    shader = row["shader"]
    original = row["original_blake3"]
    key = f"{original}:{row['rooted_dxil']}"
    report = dict(shader=shader, family=family(row), key=key, admitted=False,
                  gpu_ms=row["gpu_ms"], dispatch=row["dispatch"], indirect_slots=row["indirect_slots"])
    case = cases / f"{shader}-{row['rooted_dxil']}"
    case.mkdir()
    try:
        if digest(reference) != row["rooted_dxil"] or digest(artifact) != artifact.stem:
            raise ValueError("captured DXIL or Direct AIR artifact differs from its recorded identity")
        earlier = prior.get(key)
        if earlier and earlier["metallib"] != artifact.stem:
            raise ValueError("the carried-over candidate does not match the previously admitted library")
        threads, msc, _ = invoke(args.probe, args.bridge, reference, original,
                                  dict(base, WINMAC_DIRECT_AIR="0"), case/"msc.log")
        if threads != tuple(row["threads"]):
            raise ValueError("MSC threadgroup differs from the capture")
        # These emitters omit the sampler heap. The bridge must reflect the
        # exact declared mask even when one of the declared buffers is unused.
        mask = 5 if row.get("selector") in ("lighting", "matrix") or row["family"] == "Lighting" else 7
        validated = bool(earlier and earlier["validated"])
        # Only the original stock 133 were exercised in the earlier in-game B runs.
        in_game = row["prior_admission"] in ("validated", "experimental")
        entry = dict(shader=shader, family=report["family"], metallib=artifact.stem, threads=list(threads),
                     width=msc[0], shared=msc[1], buffer_mask=mask, validated=validated,
                     execution_evidence=dict(synthetic_differential=validated, prior_in_game_completion=in_game))
        shutil.copyfile(artifact, case/artifact.name)
        (case / "manifest-v1.json").write_text(json.dumps(dict(version=1, pipelines={key: entry})))
        direct = dict(base, WINMAC_DIRECT_AIR="experimental", WINMAC_DIRECT_AIR_DIR=str(case))
        geometry, metadata, trace = invoke(args.probe, args.bridge, reference, original, direct, case/"direct.log")
        if (f"direct-air selected shader={shader} handle=" not in trace or geometry != threads
                or metadata[:2] != msc[:2] or metadata[2] < math.prod(threads)):
            raise ValueError("strict Direct AIR substitution was refused; see direct.log")
        report.update(admitted=True, entry=entry, artifact=str(artifact))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        report["refusal"] = str(error)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("census", "prior_seed", "probe", "bridge", "converter", "out"):
        p.add_argument(arg, type=lambda path: Path(path).resolve())
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--expect", type=int, default=471)
    args = p.parse_args()
    rows = [row for row in json.loads(args.census.read_text())["results"] if row.get("pipeline_created")]
    identities = {(row["original_blake3"], row["rooted_dxil"]) for row in rows}
    if len(rows) != args.expect or len(identities) != len(rows):
        p.error(f"expected {args.expect} distinct pipeline candidates")
    old = json.loads((args.prior_seed / "manifest-v1.json").read_text())
    if old["version"] != 1 or not old["pipelines"].keys() <= {f"{a}:{b}" for a, b in identities}:
        p.error("the previous seed does not match this capture")
    args.out.mkdir(parents=True, exist_ok=False)
    cases = args.out/"checks"
    cases.mkdir()
    base = {k: v for k, v in os.environ.items() if not k.startswith(("WINMAC_", "MTL_"))}
    base.update(WINMAC_MSC_LIB=str(args.converter), WINMAC_METAL_NO_CACHE="1")
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = []
        for report in pool.map(lambda row: check_pipeline(args, base, cases, old["pipelines"], row), rows):
            results.append(report)
            if report.get("refusal"):
                print(report["shader"], report["refusal"], flush=True)
            if len(results) % 40 == 0:
                print(f"Checked {len(results)}/{len(rows)}", flush=True)
    (args.out/"results.json").write_text(json.dumps(dict(results=results), indent=2)+"\n")
    entries = {row["key"]: row["entry"] for row in results if row["admitted"]}
    print(f"{len(entries)}/{len(rows)} passed strict admission", flush=True)
    if len(entries) != len(rows):
        return 1
    seed = args.out/"seed"
    seed.mkdir()
    for row in results:
        artifact = Path(row["artifact"])
        target = seed/artifact.name
        if not target.exists():
            shutil.copyfile(artifact, target)
    (seed/"manifest-v1.json").write_text(json.dumps(dict(version=1, pipelines=entries), indent=2)+"\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
