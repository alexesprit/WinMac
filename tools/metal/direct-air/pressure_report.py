"""Join exact A/B/C/D archive diagnostics to the retained gameplay workload."""
import argparse
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from gather_evidence import digest
from native_pressure import inspect
from validate_optimized import invoke


def prepare(args, config, case, row, parent, stock, prefix):
    folder = case / config
    folder.mkdir()
    log = folder / "pipeline.log"
    if config in ("A", "C", "C+prefix"):
        reference, expects = {
            "A": (row["captured_dxil"], row["rooted_dxil"]),
            "C": (parent.get("optimized_reference"), parent.get("optimized_dxil")),
            "C+prefix": (prefix.get("candidate_dxil"), prefix.get("candidate_sha256")),
        }[config]
        reference = Path(reference)
        if digest(reference) != expects:
            raise ValueError("rooted DXIL differs from the paired identity")
        env = {k:v for k,v in os.environ.items() if not k.startswith(("WINMAC_", "MTL_"))}
        env.update(WINMAC_DIRECT_AIR="0", WINMAC_MSC_LIB=str(args.converter),
                   WINMAC_METAL_CACHE=str(folder/"cache"))
        threads, metadata, _ = invoke(args.probe, args.bridge, reference, row["original_blake3"], env, log)
        if tuple(row["threads"]) != threads:
            raise ValueError("MSC threadgroup differs from capture")
        [archive] = (folder/"cache").rglob("pipelines-*.metallib")
        inputs = dict(rooted_dxil=expects, pso_static_shared=metadata[1])
    else:
        if config == "D+prefix":
            artifact = Path(prefix["direct_air"])
            expected = artifact.stem
        else:
            artifact = args.stock / f"{stock['metallib']}.metallib" if config == "B" else Path(parent["artifact"])
            expected = stock["metallib"] if config == "B" else parent["row"]["metallib"]
        if digest(artifact) != expected:
            raise ValueError("Direct AIR library differs from its manifest identity")
        archive = folder / "direct.archive"
        with log.open("wb") as stream:
            subprocess.run([args.archive_writer, artifact, archive], stdout=stream, stderr=subprocess.STDOUT,
                           check=True, timeout=120)
        inputs = dict(metallib=expected)
    obj = folder/"compute.obj"
    subprocess.run([args.extractor, "--extract-compute", obj, archive], check=True, timeout=60)
    subprocess.run([args.extractor, "--extract-main-shader", obj.with_suffix(".bin"), obj], check=True, timeout=60)
    return dict(inputs, archive_sha256=digest(archive), object_sha256=digest(obj), **inspect(obj))


def measure(args, row, parent, stock, prefix):
    case = args.out / row["shader"]
    case.mkdir()
    configurations = {}
    variants = ["A", "B", "C", "D"] if parent and stock else ["A"]
    if prefix:
        variants.extend(["C+prefix", "D+prefix"])
    for config in variants:
        try:
            configurations[config] = prepare(args, config, case, row, parent or {}, stock, prefix or {})
        except (KeyError, OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            configurations[config] = dict(refusal=str(error))
    contrasts = {}
    for before, after in (("A", "B"), ("A", "C"), ("C", "D"), ("B", "D"),
                          ("C", "C+prefix"), ("D", "D+prefix")):
        old, new = (configurations.get(k, {}) for k in (before, after))
        contrasts[after+"-"+before] = {k:new[k]-v for k,v in old.items()
                                        if isinstance(v, int) and isinstance(new.get(k), int)}
    return dict(shader=row["shader"], name=row["name"], gpu_ms=row["gpu_ms"],
                dispatch=row["dispatch"], indirect_slots=row["indirect_slots"],
                configurations=configurations, deltas=contrasts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("census", "optimized", "stock", "probe", "bridge", "converter", "archive_writer", "extractor", "out"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    parser.add_argument("--top", type=int, default=20, help="highest attributed GPU ms among exact pairs")
    parser.add_argument("--shader", action="append", default=[], help="additional captured IDs, repeatable")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--prefix-results", type=Path, help="also analyze isolated prefix replay candidates")
    args = parser.parse_args()
    rows = json.loads(args.census.read_text())["results"]
    parent = {r["shader"]:r for r in json.loads(args.optimized.read_text())["results"] if "artifact" in r}
    stock = json.loads((args.stock/"manifest-v1.json").read_text())["pipelines"]
    prefix = ({r["shader"]:r for r in json.loads(args.prefix_results.read_text()) if "direct_air" in r}
              if args.prefix_results else {})
    eligible = [r for r in rows if r["shader"] in parent]
    picked = {r["shader"] for r in sorted(eligible, key=lambda r: r["gpu_ms"], reverse=True)[:args.top]} | set(args.shader)
    args.out.mkdir(parents=True, exist_ok=False)
    def one(r):
        key = f"{r['original_blake3']}:{r['rooted_dxil']}"
        return measure(args, r, parent.get(r["shader"]), stock.get(key), prefix.get(r["shader"]))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(one, [r for r in rows if r["shader"] in picked]))
    results.sort(key=lambda r: r["gpu_ms"], reverse=True)
    (args.out/"pressure.json").write_text(json.dumps(results, indent=2)+"\n")
    checks = [a for r in results for a in r["configurations"].values()]
    print(f"{len(results)} shaders, {sum('refusal' not in a for a in checks)}/{len(checks)} objects decoded")
    return int(any("refusal" in a for a in checks))


if __name__ == "__main__":
    raise SystemExit(main())
