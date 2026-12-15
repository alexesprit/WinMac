"""Run the local Metal probe and exercise bridge selection on Astra's synthetic uint fixture."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

from emit import library, llvm


def run_smoke(args):
    out = args.work / "synthetic"
    out.mkdir(parents=True, exist_ok=True)
    source = args.research / "direct/artifacts/full"
    dxil = (source / "uint.dxil").read_bytes()
    ir = (source / "uint.air.ll").read_text().replace("@direct(", "@main(").replace("@direct,", "@main,")
    with llvm.create_context() as ctx, llvm.parse_assembly(ir, context=ctx) as module:
        module.verify()
        blob = library(module.as_bitcode(), b"main")
    digest = hashlib.sha256(blob).hexdigest()
    original = hashlib.sha256(b"synthetic-uint").hexdigest()
    key = f"{original}:{hashlib.sha256(dxil).hexdigest()}"
    row = dict(shader="synthetic-uint", family="synthetic", metallib=digest, threads=[64, 1, 1],
               width=32, shared=0, validated=True)
    reference = out / "uint.dxil"
    reference.write_bytes(dxil)
    base = {k: v for k, v in os.environ.items() if not k.startswith("WINMAC_")}
    base.update(WINMAC_MSC_LIB=str(args.converter), WINMAC_METAL_NO_CACHE="1",
                WINMAC_METAL_COMPLETION_EARLY="0", WINMAC_SHADER_WORKLOAD="1")

    def check(label, expected, *, mode="validated", filters=None, patch=None, artifact=True, title=original):
        case = out / label
        case.mkdir(exist_ok=True)
        manifest = dict(version=1, pipelines={key: dict(row, **(patch or {}))})
        (case / "manifest-v1.json").write_text(json.dumps(manifest))
        if artifact:
            (case / f"{digest}.metallib").write_bytes(blob)
        env = dict(base, WINMAC_DIRECT_AIR=mode, WINMAC_DIRECT_AIR_DIR=str(case), **(filters or {}))
        cmd = [args.work / "smoke", args.bridge, reference, title, "synthetic-uint"]
        done = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=25)
        trace = done.stdout + done.stderr
        (case / "check.log").write_text(trace)
        assert done.returncode == 0, (label, trace)
        assert "synthetic uint output: 256 words matched CPU" in trace, (label, trace)
        assert "dispatch=1" in trace, (label, trace)
        if expected == "selected":
            assert "direct-air selected" in trace and "direct-air completed direct=1 indirect_slots=0" in trace, (label, trace)
        else:
            assert "direct-air selected" not in trace and "direct-air completed" not in trace, (label, trace)
            if expected:
                assert f"reason={expected}" in trace, (label, trace)
        print(f"{label}: passed", flush=True)

    check("off", None, mode="0")
    check("validated", "selected")
    check("deny-family", "filter", filters={"WINMAC_DIRECT_AIR_DENY": "synthetic"})
    check("deny-shader", "filter", filters={"WINMAC_DIRECT_AIR_DENY": "synthetic-uint"})
    check("allow-family", "selected", filters={"WINMAC_DIRECT_AIR_ALLOW": "synthetic"})
    check("allow-miss", "filter", filters={"WINMAC_DIRECT_AIR_ALLOW": "gather"})
    check("different-original", "unlisted", title="1" * 64)
    check("missing-file", "artifact", artifact=False)
    check("geometry-mismatch", "threadgroup", patch={"threads": [32, 1, 1]})
    check("pipeline-mismatch", "pipeline", patch={"width": 64})
    check("invalid-buffer-mask", "manifest entry", patch={"buffer_mask": 15})
    check("binding-mismatch", "binding reflection", patch={"buffer_mask": 7})
    check("validation-gate", "fixture validation", patch={"validated": False})
    check("experimental", "selected", mode="experimental", patch={"validated": False})

    # Create the retained pipelines through the real bridge without dispatching them.
    seed = args.work / "seed"
    if not (seed / "manifest-v1.json").exists():
        return
    checked = set()
    for key, row in json.loads((seed / "manifest-v1.json").read_text())["pipelines"].items():
        family = row["family"]
        if not row["validated"] or (family in checked and not (args.all_gather and family == "Gather")):
            continue
        checked.add(family)
        reference = seed / "references" / f"{row['shader']}.dxil"
        env = dict(base, WINMAC_DIRECT_AIR="validated", WINMAC_DIRECT_AIR_DIR=str(seed))
        cmd = [args.work / "smoke", args.bridge, reference, key.split(":")[0], "pso-only"]
        done = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=30)
        trace = done.stdout + done.stderr
        (out / f"retained-{family.lower()}-{row['shader']}.log").write_text(trace)
        assert done.returncode == 0 and "direct-air selected" in trace, (family, trace)
        assert "direct-air completed" not in trace, (family, trace)
        print(f"{family} {row['shader']}: selected and created retained PSO", flush=True)


def run_psos(args):
    screen = args.work / "screen/screen.json"
    rows = json.loads(screen.read_text())
    for row in rows:
        if not row["metallib"]:
            continue
        probe = [args.work / "smoke", "probe", screen.parent / f"{row['shader']}.metallib",
                 *map(str, row["threads"])]
        done = subprocess.run(probe, capture_output=True, text=True, timeout=30)
        if done.returncode == 3:
            raise RuntimeError(done.stderr.strip())
        row["pipeline"] = done.returncode == 0
        row["pso_detail"] = (done.stdout + done.stderr).strip()
    passed = [row for row in rows if row["pipeline"]]
    print(f"PSOs {len(passed)}/{sum(row['metallib'] for row in rows)}, "
          f"{sum(r['calls'] for r in passed)} historical slots, {sum(r['gpu_ms'] for r in passed):.1f} historical GPU ms")
    screen.with_name("pso-screen.json").write_text(json.dumps(rows, indent=2) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("research", type=Path)
    p.add_argument("bridge", type=Path)
    p.add_argument("converter", type=Path)
    p.add_argument("--psos", action="store_true")
    p.add_argument("--all-gather", action="store_true", help="create every validated Gather PSO")
    args = p.parse_args()
    run_smoke(args)
    if args.psos:
        run_psos(args)


if __name__ == "__main__":
    main()
