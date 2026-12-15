"""Create Metal PSOs and publish only the unmodified Gather/classifier additions."""
import argparse
import csv
import json
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from gather_evidence import digest
from validate_optimized import invoke


def classifier_differential(directory):
    """Recover the exact Direct AIR library identity from completed device panels."""
    with (directory / "host.csv").open() as stream:
        tags = {row["tag"] for row in csv.DictReader(stream)}
    with (directory / "device.csv").open() as stream:
        observed = [(row["tag"], row["route"], int(row["trial"])) for row in csv.DictReader(stream)]
    expected = {(tag, path, trial) for tag in tags for path in ("msc", "direct") for trial in range(5)}
    if len(tags) != 15 or len(observed) != len(expected) or set(observed) != expected:
        raise ValueError("classifier differential evidence is incomplete")
    identities = set()
    fixture = digest(directory / "class_inputs.hpp")
    for tag in tags:
        info = json.loads((directory / tag / "info.json").read_text())
        if info["fixture"] != fixture:
            raise ValueError("classifier fixture identity differs")
        identities.add(tuple(info["libs"]))
    if len(identities) != 1:
        raise ValueError("classifier panels disagree on the tested library identities")
    return identities.pop()[1]


def probe_row(args, row, base, evidence, cases, classifier_library):
    shader = row["shader"]
    threads = tuple(row["threads"])
    artifact = Path(row["metallib"])
    case = cases / f"{shader}-{row['rooted_dxil']}"
    case.mkdir()
    try:
        result = subprocess.run([args.probe, "probe", artifact, *map(str, threads)],
                                env=base, capture_output=True, text=True, timeout=45)
        (case / "standalone.log").write_text(result.stdout + result.stderr)
        if result.returncode:
            raise ValueError("standalone Metal PSO refused")
        row["pipeline_created"] = True
        if row["prior_admission"] in ("validated", "experimental") or shader not in evidence:
            return None
        reference = Path(row["reference"])
        if digest(reference) != row["rooted_dxil"] or digest(artifact) != artifact.stem:
            raise ValueError("candidate identity changed")
        identity = row["original_blake3"]
        key = f"{identity}:{row['rooted_dxil']}"
        expected_threads, msc, _ = invoke(args.probe, args.bridge, reference, identity,
                                          dict(base, WINMAC_DIRECT_AIR="0"), case / "msc.log")
        if expected_threads != threads:
            raise ValueError("MSC threadgroup mismatch")
        proof = evidence[shader]
        if row["family"] not in ("Gather", "Classifier") or proof["library"] != artifact.stem:
            raise ValueError("artifact differs from the reflected research build")
        entry = dict(shader=shader, family=row["family"], metallib=artifact.stem,
                     threads=list(threads), width=msc[0], shared=msc[1], validated=False, buffer_mask=7)
        shutil.copyfile(artifact, case / artifact.name)
        (case / "manifest-v1.json").write_text(json.dumps(dict(version=1, pipelines={key:entry})))
        direct = dict(base, WINMAC_DIRECT_AIR="experimental", WINMAC_DIRECT_AIR_DIR=str(case))
        actual, metadata, log = invoke(args.probe, args.bridge, reference, identity, direct, case / "direct.log")
        if (f"direct-air selected shader={shader} handle=" not in log
                or actual != threads or metadata[:2] != msc[:2]):
            raise ValueError("bridge ABI validation refused")
        row["bridge_abi"] = True
        row["research_artifact_matches"] = True
        entry["validated"] = row["family"] == "Classifier" and artifact.stem == classifier_library
        row["gpu_differential"] = entry["validated"]
        row["expanded_admission"] = True
        return key, entry
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        row["validation_refusal"] = str(error)
        return None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("census", "seed", "reflection", "probe", "bridge", "converter", "out"):
        p.add_argument(arg, type=lambda path: Path(path).resolve())
    p.add_argument("--jobs", default=3, type=int)
    p.add_argument("--classifier-evidence", type=Path)
    args = p.parse_args()
    with args.reflection.open() as stream:
        evidence = {row["hash"]: row for row in csv.DictReader(stream) if
                    (row["route"], row["slot"], row["strict"], row["mask"]) == ("direct", "0", "1", "7")}
    if len(evidence) != 26:
        raise ValueError("expected the 25 Gather holdouts and the classifier")
    classifier_library = classifier_differential(args.classifier_evidence) if args.classifier_evidence else None
    args.out.mkdir(parents=True, exist_ok=False)
    cases = args.out / "checks"
    cases.mkdir()
    seed = args.out / "seed"
    seed.mkdir()
    entries = json.loads((args.seed / "manifest-v1.json").read_text())["pipelines"]
    for name in {row["metallib"] for row in entries.values()}:
        artifact = args.seed / f"{name}.metallib"
        if digest(artifact) != name:
            raise ValueError("original stock seed failed its artifact digest")
        shutil.copyfile(artifact, seed / artifact.name)
    base = {k:v for k,v in os.environ.items() if not k.startswith(("WINMAC_", "MTL_"))}
    base.update(WINMAC_MSC_LIB=str(args.converter), WINMAC_METAL_NO_CACHE="1")
    results = json.loads(args.census.read_text())["results"]
    compiled = [row for row in results if row.get("air_verified")]
    compiled.sort(key=lambda row: row["shader"] not in evidence)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        probes = pool.map(lambda row: probe_row(args, row, base, evidence, cases, classifier_library), compiled)
        for row, admitted in zip(compiled, probes):
            if admitted:
                key, entry = admitted
                entries[key] = entry
                artifact = Path(row["metallib"])
                shutil.copyfile(artifact, seed / artifact.name)
            if admitted or row.get("validation_refusal"):
                print(row["shader"], "admitted" if admitted else row["validation_refusal"], flush=True)
    (seed / "manifest-v1.json").write_text(json.dumps(dict(version=1, pipelines=entries), indent=2) + "\n")
    (args.out / "results.json").write_text(json.dumps(dict(results=results), indent=2) + "\n")


if __name__ == "__main__":
    main()
