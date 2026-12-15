"""Screen historically active compute shaders using Astra's copied AIR selectors."""
import argparse
import csv
import json
import os
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rt_air import RT
from light_air import Light
from ssa import Backend, Unsupported
from emit import llvm, library

def failure_group(error):
    detail = str(error)
    for category, signals in {
        "threadgroup/wave/specialization": ("threads", "wave", "simd", "quad", "barrier", "lane"),
        "layout/binding": ("root", "layout", "binding", "sampler heap"),
        "resources": ("resource", "texture", "sampler", "stride", "descriptor", "atomic", "buffer"),
    }.items():
        if any(term in detail.lower() for term in signals):
            return category
    if isinstance(error, Unsupported) or "dx.op." in detail:
        return "unsupported operation"
    return "other structural limitation"


def screen(input_path, shader, profile, exporter, out):
    row = dict(shader=shader, profile=profile, source=str(input_path), graph=False,
               air_verified=False, metallib=False, pipeline=None, reference_abi=None)
    stem = out / f"{shader}.ssa"
    try:
        with (out / f"{shader}.export.log").open("wb") as log:
            subprocess.run([exporter, input_path, str(profile)], check=True, timeout=45, stdout=log,
                           stderr=subprocess.STDOUT, env={**os.environ, "STUDY_SSA": str(stem)})
        graph = stem.read_text()
        row["graph"] = True
        _, x, y, z, shared, root_size = graph.splitlines()[0].split()
        row.update(threads=list(map(int, (x, y, z))), shared_words=int(shared), root_size=int(root_size))
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        log = out / f"{shader}.export.log"
        details = log.read_text(errors="replace").strip()[-600:] if log.exists() else ""
        row.update(failure="graph export", detail=details or str(e))
        return row

    sig = stem.with_suffix(".layout").read_text()
    # These are the three existing selectors. Their root and geometry assumptions are checked
    # before calling them. A successful translation here is a compiler result, not an admission.
    errors = []
    if row["threads"] in ([8, 4, 1], [32, 1, 1]) and row["shared_words"] == 0 and row["root_size"] == 32:
        selectors = [("rt", lambda: RT(graph, sig))]
    elif row["threads"] in ([8, 8, 1], [16, 16, 1]) and row["root_size"] == 32:
        selectors = [("lighting", lambda: Light(graph, sig)), ("matrix", lambda: Backend(graph, "inline"))]
    else:
        row.update(failure="threadgroup/wave/specialization", detail="geometry or root size outside copied selector contracts")
        return row
    for name, selector in selectors:
        try:
            backend = selector()
            ir = backend.render()
            if "dx.op" in ir:
                raise Unsupported("unlowered dx.op")
            with llvm.create_context() as ctx, llvm.parse_assembly(ir, context=ctx) as module:
                module.verify()
                row["air_verified"] = True
                blob = library(module.as_bitcode(), b"main")
            (out / f"{shader}.metallib").write_bytes(blob)
            row.update(metallib=True, selector=name)
            return row
        except (AssertionError, RuntimeError, KeyError, ValueError, TypeError, IndexError) as e:
            errors.append((failure_group(e), f"{name}: {type(e).__name__} {e}"))
    row.update(failure=errors[0][0], detail=" | ".join(message for _, message in errors))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("retained", type=Path, help="census.json from seed.py")
    parser.add_argument("containers", type=Path)
    parser.add_argument("exporter", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--options", default="0", help="research hot-options mode or captured Options file")
    parser.add_argument("--jobs", default=2, type=int)
    parser.add_argument("--shader", action="append", help="limit to a shader hash, repeatable")
    parser.add_argument("--pso-probe", type=Path, help="native probe from smoke.sh, creates PSOs without dispatching")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    census = json.loads(args.retained.read_text())
    observed, retained = census["observed"], census["candidates"]
    shaders = args.shader or [shader for shader in observed if shader not in retained]

    def for_shader(shader):
        return screen(args.containers / f"{shader}.cdxil", shader, args.options,
                      args.exporter, args.out)

    with ThreadPoolExecutor(max_workers=args.jobs) as executor:
        results = list(executor.map(for_shader, shaders))
    if args.pso_probe:
        for row in results:
            if not row["metallib"]:
                continue
            pso = subprocess.run([args.pso_probe, "probe", args.out / f"{row['shader']}.metallib",
                                  *map(str, row["threads"])], capture_output=True, text=True, timeout=45)
            row["pipeline"] = pso.returncode == 0
            row["pso_detail"] = (pso.stdout + pso.stderr).strip()
    for row in results:
        row.update({k: observed.get(row["shader"], {}).get(k) for k in ("calls", "gpu_ms")})
    (args.out / "screen.json").write_text(json.dumps(results, indent=2) + "\n")
    columns = sorted(set().union(*(row.keys() for row in results)))
    with (args.out / "screen.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(results)
    for stage in ("graph", "air_verified", "metallib", "pipeline", "reference_abi"):
        yes = [row for row in results if row[stage]]
        print(stage, len(yes), "of", len(results), "dispatch slots", sum(r["calls"] or 0 for r in yes),
              "historically attributed ms", round(sum(r["gpu_ms"] or 0 for r in yes), 2))
    print("failures", Counter(row["failure"] for row in results if "failure" in row))


if __name__ == "__main__":
    main()
