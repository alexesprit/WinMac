"""Join a completed capture to exact Direct AIR candidates, with optional CPU-only screening."""
import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

from gather_evidence import digest


def workload_candidates(workload):
    for pipeline in workload["pipelines"]:
        stages = pipeline["stages"]
        if len(stages) != 1 or stages[0]["stage"] != "compute":
            continue
        stage = stages[0]
        ops = pipeline["operations"]
        spans = pipeline["compute_variants"]
        yield dict(
            shader=stage["shader"], source=stage["source"], variants=spans,
            captured_files=stage["variants"], options=stage["options"], threads=pipeline["threads"],
            dispatch=ops.get("dispatch", 0), indirect_slots=ops.get("indirect_dispatch_slots", 0),
            gpu_ms=pipeline["gpu_ms_pure_compute"] or 0,
        )


def match_pipeline(row, entries, seed, original_hash):
    if len(row["variants"]) != 1:
        return "ambiguous variant"
    paths = [Path(path) for path in row["captured_files"] if Path(path).stem == row["variants"][0]]
    if len(paths) != 1 or not paths[0].is_file():
        return "missing captured DXIL"
    row["captured_dxil"] = str(paths[0])
    row["rooted_dxil"] = digest(paths[0])
    if not original_hash or not original_hash.startswith(row["shader"]):
        return "missing or mismatched original container"
    row["original_blake3"] = original_hash
    entry = entries.get(f"{original_hash}:{row['rooted_dxil']}")
    if not entry:
        return "unlisted"
    if entry["threads"] != row["threads"]:
        return "threadgroup mismatch"
    library = seed / f"{entry['metallib']}.metallib"
    if not library.is_file() or digest(library) != entry["metallib"]:
        return "artifact mismatch"
    row["family"] = entry["family"]
    return "validated" if entry["validated"] else "experimental"


def screen_unlisted(row, exporter, out):
    from census import screen

    if not row["options"]:
        return dict(status="missing effective options")
    base = out / row["rooted_dxil"]
    attempts = []
    for i, options in enumerate(row["options"]):
        case = base / str(i)
        case.mkdir(parents=True, exist_ok=True)
        opt = case / "effective-options.txt"
        opt.write_text(options + "\n")
        result = screen(Path(row["source"]), row["shader"], str(opt), exporter, case)
        candidate = case / f"{row['shader']}.dxil"
        exact = candidate.is_file() and digest(candidate) == row["rooted_dxil"]
        attempts.append(dict(**result, exact_rooted_dxil=exact))
        if exact:
            return dict(status="exact rooted DXIL", attempts=attempts)
    return dict(status="different rooted DXIL or export failed", attempts=attempts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workload", type=Path, help="workload.json from workload.py after quitting the game")
    parser.add_argument("seed", type=Path)
    parser.add_argument("exporter", type=lambda p: Path(p).resolve())
    parser.add_argument("out", type=Path)
    parser.add_argument("--screen-top", type=int, default=0, help="CPU-screen up to N unlisted variants by GPU time and count")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    workload = json.loads(args.workload.read_text())
    seed = json.loads((args.seed / "manifest-v1.json").read_text())
    if seed["version"] != 1:
        raise ValueError("expected a manifest-v1 seed")
    candidates = list(workload_candidates(workload))
    sources = sorted({row["source"] for row in candidates if row["source"] and Path(row["source"]).is_file()})
    hashes = {}
    for start in range(0, len(sources), 128):
        chunk = sources[start:start + 128]
        values = subprocess.check_output([args.exporter, "--hash", *chunk], text=True).splitlines()
        if len(values) != len(chunk) or any(not re.fullmatch("[0-9a-f]{64}", value) for value in values):
            raise ValueError("invalid original container digest")
        hashes.update(zip(chunk, values))
    candidates.sort(key=lambda row: (row["gpu_ms"], row["dispatch"] + row["indirect_slots"]), reverse=True)
    counts = Counter()
    slots = Counter()
    gpu = Counter()
    screened = {}
    for row in candidates:
        status = match_pipeline(row, seed["pipelines"], args.seed, hashes.get(row["source"]))
        row["eligibility"] = status
        counts[status] += 1
        slots[status] += row["dispatch"] + row["indirect_slots"]
        gpu[status] += row["gpu_ms"]
        if status == "unlisted":
            key = (row["original_blake3"], row["rooted_dxil"])
            if key not in screened and len(screened) < args.screen_top:
                screened[key] = screen_unlisted(row, args.exporter, args.out)
            if key in screened:
                row["offline_screen"] = screened[key]
    report = dict(pipelines=candidates, counts=dict(counts), dispatch_slots=dict(slots), gpu_ms=dict(gpu),
                  unresolved=workload["ambiguous_or_unknown_operations"])
    (args.out / "eligibility.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("counts", "dispatch_slots", "gpu_ms")}, indent=2))


if __name__ == "__main__":
    main()
