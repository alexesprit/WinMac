"""Audit Astra's stock Gather pairs and optionally replay copied CPU fixtures."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

REVISION = "5f8150398631a8327cef93f6ecfb38359244625b"
SOURCE_FILES = ("full.cpp", "wide.hpp", "ops.h")
STOCK_ROUTES = ("msc", "direct")
SLOTS = set(range(281, 291))
LEDGERS = {
    "grid.csv": "732528cb593ec7d11c072a3e7fc7396002c94b2b4164fa1bab727c1b8cb75ae2",
    "reflect.csv": "d9bc575e2931d3d922cccc25dd6ada21b0b31da7a05d244f58f7458febeb7dd6",
    "model/shapes.csv": "f507dea4756896abbaa3d42459f6e9a20742f41e06429272e4c6ed04da2af442",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    return sha(path.read_bytes())


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def stock_evidence(research):
    rt = research / "rt"
    raw = rt / "raw/family"
    artifacts = rt / "artifacts/family"
    graphs = research / "direct/artifacts/rt"
    for name, expected in LEDGERS.items():
        require(digest(raw / name) == expected, f"{name}: Gather milestone ledger changed")
    shape = {row["hash"]: row for row in rows(raw / "model/shapes.csv")}
    reflect = {row["file"]: row for row in rows(raw / "reflect.csv")}
    grid = defaultdict(dict)
    for row in rows(raw / "grid.csv"):
        if row["build"] in STOCK_ROUTES:
            key = row["tag"]
            require(row["build"] not in grid[key], f"{key}: duplicate stock route")
            grid[key][row["build"]] = row
    require(len(shape) == 7 and len(grid) == 10, "incomplete Gather evidence")

    results = {}
    for tag, pair in sorted(grid.items()):
        record = raw / tag
        files = artifacts / tag
        run = json.loads((record / "meta.json").read_text())
        shader = run["hash"]
        layout = shape[shader]
        sampler = int(layout["sampler"])
        mask = int(run["env"]["STUDY_MASK"])
        require(run["tag"] == tag and run["case"] == "short" and run["groups"] == 1024
                and run["sets"] == 1 and set(pair) == set(STOCK_ROUTES)
                and int(run["env"]["STUDY_COMPARE"]) == sampler
                and mask in (0, 1) and (mask == 0 or layout["extra"] == "1"),
                f"{tag}: unexpected fixture configuration")
        require(run["layout"] == layout["layout"]
                and digest(artifacts / "model" / f"{shader}.slots") == layout["layout"]
                and digest(graphs / f"{shader}.ssa") == layout["ssa"],
                f"{tag}: root fixture or graph identity differs")
        reference = rt / "artifacts" / f"{shader}.metallib"
        if not reference.is_file():
            reference = reference.parent / "series" / reference.name
        libraries = {"msc": reference, "direct": graphs / f"{shader}-rt.metallib"}
        images = defaultdict(dict)
        for row in rows(record / "images.csv"):
            if row["build"] in STOCK_ROUTES:
                slot = int(row["slot"])
                require(slot not in images[row["build"]], f"{tag}: duplicate surface {slot}")
                images[row["build"]][slot] = row
        surfaces = {}
        for route, library in libraries.items():
            stock = files / f"{route}.metallib"
            reflection = reflect[f"{shader}-{route}-0.metallib"]
            require((reflection["strict"], reflection["width"], reflection["shared"], reflection["count"],
                     reflection["mask"], reflection["slot"]) == ("1", "32", "0", "3", "7", "-1"),
                    f"{tag}: unexpected {route} binding reflection")
            require(pair[route]["hash"] == shader and pair[route]["equal"] == "10"
                    and pair[route]["ranges"] == pair[route]["voxels"] == "0"
                    and digest(stock) == digest(library)
                    and digest(files / f"{route}.metallib.archive.bin") == pair[route]["native"],
                    f"{tag}: {route} is not the verified stock library")
            index = run["kinds"].index(route)
            require(set(images[route]) == SLOTS, f"{tag}: missing surfaces")
            surfaces[route] = {}
            for slot, row in images[route].items():
                data = (files / f"gpu-{index}-{slot}.bin").read_bytes()
                output = sha(data)
                require(output == row["sha"] and len(data) == int(row["bytes"]) and row["equal"] == "1",
                        f"{tag}: {route} surface {slot} differs from recorded output")
                surfaces[route][slot] = output
        require(surfaces["msc"] == surfaces["direct"], f"{tag}: stock outputs differ")

        if shader not in results:
            results[shader] = dict(revision=REVISION, stock_library=digest(libraries["direct"]),
                                   msc_library=digest(libraries["msc"]), graph=layout["ssa"],
                                   buffer_mask=7, shapes=[])
        results[shader]["shapes"].append(dict(tag=tag, mask=mask, sampler=sampler))

    require(set(results) == set(shape), "stock execution missing for a Gather shader")
    for shader, result in results.items():
        expected = {0, 1} if shape[shader]["extra"] == "1" else {0}
        require({panel["mask"] for panel in result["shapes"]} == expected, f"{shader}: incomplete mask coverage")
    return results


def replay_cpu(research, out, evidence):
    """Rebuild the exact pinned host model in a private directory and replay a prefix."""
    model = research / "rt/artifacts/family/model"
    raw = research / "rt/raw/family/model"
    out.mkdir(parents=True, exist_ok=False)
    exe = out / "walk"
    compiled = False
    for shader, record in evidence.items():
        for panel in record["shapes"]:
            mask = panel["mask"]
            tag = f"wide-{shader[:4]}-short-{mask:x}-1024"
            expected = raw / tag
            meta = json.loads((expected / "meta.json").read_text())
            env = dict(STUDY_COMPARE=str(panel["sampler"]), STUDY_MASK=str(mask))
            require(meta["env"] == env and meta["code"] == 0, f"{tag}: CPU evidence rejected")
            for name in (*SOURCE_FILES, f"{shader}.ops", f"{shader}.slots"):
                data = (model / name).read_bytes()
                require(sha(data) == meta["sha"][name], f"{tag}: CPU input differs: {name}")
                (out / name).write_bytes(data)
            if not compiled:
                subprocess.run(["xcrun", "clang++", "-ffp-contract=off", "-std=c++17", "-O2",
                                out / "full.cpp", "-o", exe], check=True)
                compiled = True
            args = meta["cmd"]
            require(args[1].endswith(f"/{shader}.ops") and args[2].endswith(f"/{shader}.slots")
                    and args[4] == "1024" and args[6] == "0", f"{tag}: unexpected CPU arguments")
            groups = 32
            cmd = [exe, out / f"{shader}.ops", out / f"{shader}.slots", args[3], str(groups), "-", *args[6:]]
            run = subprocess.run(cmd, env={**os.environ, **env}, capture_output=True, text=True, timeout=60)
            (out / f"{tag}.log").write_text(run.stderr)
            summary = {key: int(value) for key, value in re.findall(r"(\w+)=(\d+)", run.stderr.splitlines()[-1])}
            event_lines = (expected / "events.csv").read_text().splitlines()
            # Research emits events in group order. Check the exact prefix of the complete grid.
            reference = [event_lines[0], *(line for line in event_lines[1:] if int(line.split(",", 1)[0]) < groups)]
            require(run.returncode == 0 and summary["groups"] == groups
                    and summary["bad"] == summary["nonuniform"] == 0 and summary["layer74"] <= 197
                    and (not mask or 0 < summary["extra"] and summary["end116"] <= 176)
                    and run.stdout.splitlines() == reference, f"{tag}: CPU prefix replay differs")
    shader = "87df99711607dd60"
    negative = raw / "wide-87df-short-3f800000-2"
    meta = json.loads((negative / "meta.json").read_text())
    for name in (*SOURCE_FILES, f"{shader}.ops", f"{shader}.slots"):
        require(digest(out / name) == meta["sha"][name], f"CPU negative input differs: {name}")
    args = meta["cmd"]
    require(meta["code"] == 2 and args[4:7] == ["2", "-", "0"], "unexpected recorded CPU negative")
    run = subprocess.run([exe, out / f"{shader}.ops", out / f"{shader}.slots", *args[3:]],
                         env={**os.environ, **meta["env"]}, capture_output=True, text=True, timeout=60)
    (out / "negative-high-mask.log").write_text(run.stderr)
    require(run.returncode == 2 and "texture-bounds (0 0 215)" in run.stderr
            and "raw-range (116 109328 1)" in run.stderr, "CPU negative did not reject the recorded invalid bindings")
    print("CPU replay: all 10 fixture prefixes matched; high-mask negative rejected")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("--cpu-out", type=Path, help="fresh private CPU build and output directory")
    args = parser.parse_args()
    evidence = stock_evidence(args.research)
    print(f"Audited {len(evidence)} stock Gather pairs across {sum(len(x['shapes']) for x in evidence.values())} fixtures")
    if args.cpu_out:
        replay_cpu(args.research, args.cpu_out, evidence)


if __name__ == "__main__":
    main()
