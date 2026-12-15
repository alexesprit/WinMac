"""Import completed research artifacts and join them to the retained RT profile."""
import argparse
import csv
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from gather_evidence import stock_evidence

REVISION = "878f0632d656996e4d432a016ab340e01a2c3754"
LIGHTING = {
    "0a5ecfee6b79e13b": ("A-hair", "light-hair-0", 1520),
    "5cf00dc39042edaf": ("A-nohair", "light-nohair-0", 16),
}


def table(file):
    with file.open() as stream:
        return {r["hash"]: r for r in csv.DictReader(stream)}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_part(dxil, name):
    if dxil[:4] != b"DXBC":
        raise ValueError("not a DXBC container")
    count = int.from_bytes(dxil[28:32], "little")
    for i in range(count):
        start = int.from_bytes(dxil[32 + 4*i:36 + 4*i], "little")
        if dxil[start:start+4] == name:
            size = int.from_bytes(dxil[start+4:start+8], "little")
            return dxil[start+8:start+8+size]
    raise ValueError(f"missing {name!r}")


def import_candidates(research, out, exporter, containers):
    direct = research / "direct"
    rt = research / "rt"
    evidence = direct / "raw/rt"
    graphs, builds, pipelines = (table(evidence / f"{name}.csv") for name in ("graphs", "build", "archive"))
    series = table(rt / "raw/series.csv")
    gather = stock_evidence(research)
    if set(gather) != {shader for shader, row in series.items() if row["family"] == "Gather"}:
        raise ValueError("Gather evidence does not cover the retained stock set")
    siblings = rt / "raw/siblings"
    with (siblings / "complete-effects.csv").open() as stream:
        tested_resolve = {row["hash"] for row in csv.DictReader(stream)
                          if row["route"] == "direct" and row["profile"] == "late"}
    assert len(tested_resolve) == 22
    shader_ids = [*series, *LIGHTING]
    originals = [containers / f"{shader}.cdxil" for shader in shader_ids]
    full_hashes = subprocess.check_output([exporter, "--hash", *originals], text=True).splitlines()
    original_ids = dict(zip(shader_ids, full_hashes, strict=True))
    for shader, full in original_ids.items():
        if not full.startswith(shader):
            raise ValueError(f"{shader}: original container identity differs")
    manifest = {}
    inventory = {}
    references = out / "references"
    references.mkdir(exist_ok=True)

    def add(shader, family, lib, dxil, threads, width, shared, validated, expected_root=None, *, buffer_mask=None):
        artifact = lib.read_bytes()
        reference = dxil.read_bytes()
        root = source_part(reference, b"RTS0")
        if expected_root is not None and root != expected_root:
            raise ValueError(f"{shader}: reference root differs from the exported graph")
        digest = sha(artifact)
        key = sha(reference)
        record = dict(shader=shader, family=family, metallib=digest, threads=threads,
                      width=width, shared=shared, validated=validated)
        if buffer_mask is not None:
            record["buffer_mask"] = buffer_mask
        manifest[f"{original_ids[shader]}:{key}"] = record
        (out / f"{digest}.metallib").write_bytes(artifact)
        (references / f"{shader}.dxil").write_bytes(reference)
        inventory[shader].update(rooted_dxil=key, root_sha256=sha(root), artifact=digest)

    for shader, row in series.items():
        graph, build, pipeline = graphs[shader], builds[shader], pipelines[shader]
        lib = direct / "artifacts/rt" / f"{shader}-rt.metallib"
        base = rt / "artifacts"
        dxil = base / f"{shader}.dxil"
        if not dxil.exists():
            dxil = base / "series" / dxil.name
        root = lib.with_name(f"{shader}.root").read_bytes()
        exported = lib.with_name(f"{shader}.ssa")
        if (graph["root_match"] != "True" or graph["dxops_match"] != "True" or
                sha(exported.read_bytes()) != graph["ssa"] or sha(root) != graph["roothash"] or
                sha(dxil.read_bytes()) != row["dxhash"] or sha(lib.read_bytes()) != build["lib"] or
                build["lib"] != pipeline["lib"]):
            raise ValueError(f"{shader}: retained milestone digests or graph checks differ")
        inventory[shader] = dict(graph=True, air_verified=True, metallib=True, pipeline=True,
                                 reference_abi=True, family=row["family"], mode=int(row["mode"]),
                                 graph_sha256=graph["ssa"])
        validated = shader in gather
        if validated:
            proof = gather[shader]
            if (proof["stock_library"] != build["lib"] or proof["graph"] != graph["ssa"]):
                raise ValueError(f"{shader}: stock Gather evidence is for a different build")
            inventory[shader]["stock_gather_evidence"] = proof
        if shader in tested_resolve:
            trials = siblings.glob(f"clock-{shader[:4]}-*-256-*/direct-stock.metallib")
            validated = any(sha(trial.read_bytes()) == pipeline["lib"] for trial in trials)
            if not validated:
                raise ValueError(f"{shader}: differential panel library not found")
        inventory[shader]["validated_fixture"] = validated
        add(shader, row["family"], lib, dxil, list(map(int, row["geometry"].split("x"))),
            int(pipeline["width"]), int(pipeline["tg"]), validated, root,
            buffer_mask=gather.get(shader, {}).get("buffer_mask"))

    for shader, (ref, label, shared) in LIGHTING.items():
        graph = direct / "artifacts/module" / f"{label}.ssa"
        files = research / "replay/artifacts"
        lib = files / f"{label}.metallib"
        ref = files / f"{ref}.dxil"
        threads = list(map(int, graph.read_text().splitlines()[0].split()[1:4]))
        inventory[shader] = dict(graph=True, air_verified=True, metallib=True, pipeline=True,
                                 reference_abi=True, validated_fixture=True, family="Lighting", graph_sha256=sha(graph.read_bytes()))
        add(shader, "Lighting", lib, ref, threads, 32, shared, True)

    (out / "manifest-v1.json").write_text(json.dumps(dict(version=1, pipelines=manifest), indent=2) + "\n")
    return inventory


def historical(profile):
    lines = (profile / "cost.txt").read_text().splitlines()
    observed = {}
    for line in lines:
        match = re.match(r"\s*([\d.]+)\s+[\d.]+\s+[\d.]+\s+([\d.]+)\s+(\d+)\s+\d+\s+([0-9a-f]{16})\s+(.*)", line)
        if match:
            frame_ms, total_ms, calls, shader, name = match.groups()
            observed[shader] = dict(calls=int(calls), gpu_ms=float(total_ms), ms_frame=float(frame_ms), name=name)

    handles = defaultdict(set)
    by_handle = defaultdict(set)
    with (profile / "game.log").open(errors="replace") as stream:
        for line in stream:
            if m := re.search(r"compute pipeline made handle=(0x[0-9a-f]+) shaders=\[compute ([0-9a-f]{16})\]", line):
                handles[m[2]].add(m[1])
            if m := re.search(r"compute pipeline (0x[0-9a-f]+) dxil (\d+) bytes fnv ([0-9a-f]{16})", line):
                by_handle[m[1]].add((int(m[2]), int(m[3], 16)))
    return observed, handles, by_handle


def fnv(data):
    digest = 1469598103934665603
    for byte in data:
        digest = ((digest ^ byte) * 1099511628211) & ((1 << 64) - 1)
    return (len(data), digest)


def summarize(rows):
    return dict(shaders=len(rows), dispatch_slots=sum(row["calls"] for row in rows),
                attributed_gpu_ms=round(sum(row["gpu_ms"] for row in rows), 2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path, help="Astra's research subdirectory")
    parser.add_argument("profile", type=Path, help="historical directory with cost.txt and game.log")
    parser.add_argument("out", type=Path)
    parser.add_argument("exporter", type=Path)
    parser.add_argument("containers", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    inventory = import_candidates(args.research, args.out, args.exporter, args.containers)
    observed, handles, by_handle = historical(args.profile)
    for shader, row in inventory.items():
        reference = fnv((args.out / "references" / f"{shader}.dxil").read_bytes())
        row["historical_fnv_match"] = any(reference in by_handle[h] for h in handles[shader])
    totals = {"all_timed": summarize(list(observed.values()))}
    for stage in ("graph", "air_verified", "metallib", "pipeline", "reference_abi", "historical_fnv_match", "validated_fixture"):
        totals[stage] = summarize([v for h, v in observed.items() if inventory.get(h, {}).get(stage)])
    totals["validated_and_historical_match"] = summarize([
        v for h, v in observed.items()
        if inventory.get(h, {}).get("validated_fixture") and inventory[h]["historical_fnv_match"]
    ])
    output = dict(research_revision=REVISION, candidates=inventory, observed=observed, totals=totals)
    (args.out / "census.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
