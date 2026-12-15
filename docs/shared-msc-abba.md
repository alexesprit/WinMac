# Guarded MSC optimization experiment

A is stock MSC. O keeps MSC and enables the six switches from the existing
optimized profile. It also tries three Astra studies on the exact 16×16
MatMul pipeline `f8425d3c03df62a0`.

| Existing profile | Guarded MatMul study |
|---|---|
| Texture-width waterfall | Read-only typed input views |
| Guarded texture waterfall | Per-site barrier scope |
| Wave64 ballot reuse | Two-way loop unroll hint |
| Wave64 scratch coloring | |
| LDS bounds elision | |
| FP16 NaN repair elision | |

The combined compilation selected eight typed-read sites, two of two
source barriers, and one loop hint at SSA block 5939 before graph
serialization. The two rooted DXIL inputs have identical root bytes,
layout, required groups and runtime pipeline attributes. The bridge matches
both DXIL digests before substituting the combined MSC variant. The variant
uses its own MSC IR cache identity and is created outside the pipeline
archive lookup path. Existing A/B/C/D selection stays independent.

At submission the guard samples the four descriptor entries and per-slot
stride and format words. It requires compatible texture-buffer views, an
in-bounds raw constant range and disjoint backing. It checks buffer GPU and
CPU ranges as well as backed virtual-memory object ranges. Unknown
backings, resource layouts, indirect dispatches and concurrently encoded
dispatches use the six-switch parent pipeline. For an admitted dispatch
the bridge binds private copies of the descriptor and stride words that it
validated. Shader data still comes from the live resources.

The dockside route used unsigned RGBA16 texture buffers with integer
stride flags. The first diagnostic warm-up fell back on those bindings.
The integer-view replay used the exact rooted pair converted by the game
bridge, separate A, B and C storage, and the title's format words. All eight
synthetic cases matched between the MSC pipelines, including a
special-value case. Out-of-output guard bytes and both inputs matched.
The CPU reference can produce different NaN payloads in the special-value
case. These checks cover this binding and shader pair.

The same eight cases also passed through the live bridge guard with
separate buffers. A second panel sharing the A and C views selected the
parent pipeline for all eight cases. Both panels matched their respective
parent output bit for bit.

## Initial hardware RT run

The benchmark stopped at the O warm-up. Hardware ray tracing was active
and the diagnostic route recorded 40,152 bottom-level and 15,565 top-level
acceleration-structure builds with zero reported GPU errors. The compiled
variant attached to the live pipeline, but every observed attempt fell back.
A and C occupied slots 2 and 1 and named the same 24 MiB GPU and CPU
backing range. The two warm-ups with integer views recorded 4,090 and 110
parent MatMul dispatches across their logged work intervals, and zero
guarded completions. Those runs did not yield an all-nine FPS measurement.

Logs and integer-view replay outputs are under
`/private/tmp/winmac-nine-guard.K8Euz8`. The final route's decision trace
for that attempt is `alias-diagnostic/warm-O/game.log`.

## Shared A and C backing

The GPU guard is restricted to the exact rooted MSC pair described above
and the audited shapes M=50 or 200, K=128, N=32 or 128, segment 0. The
bridge requires slots 1 and 2 to identify the same unsigned RGBA16
buffer view with equal backing start and length. The full extents of slot
0 (B) and the constant buffer must be disjoint from A/C and from each
other. The guard receives the original GPU-visible parameters and checks
the submitted grid against the 64×64 output tiling.

The proof uses half-open byte ranges. A and B are read, while C is read
and written. The indices below are in half elements relative to a view.
Every memory operand accesses four adjacent halves. Row, K and column
predicates suppress the loads and stores outside these dimensions.
K and N are multiples of four and the column and K lanes start at
multiples of four, so a valid vector has all four elements in range.

| Slot | Index before dividing by four for the texture | Byte interval |
|---|---|---|
| A | `8*a + row*K + k` | `[16*a, 16*a + 2*M*K)` |
| B | `8*b + k*N + column` | `[16*b, 16*b + 2*K*N)` |
| C | `8*c + row*N + column` | `[16*c, 16*c + 2*M*N)` |

The guard checks every interval against its descriptor length and
requires `A.end <= C.begin` or `C.end <= A.begin`. This accepts adjacent
slices, which the dockside trace samples contain. For example, the
sample with `a=6058`, `c=6858`, and M×K×N of 50×128×128 has
A at [96,928, 109,728) and C at [109,728, 122,528). These CPU
observations locate cases for analysis. All 64 sampled tuples passed the
interval calculation and 52 had adjacent endpoints. The in-game decision
comes from GPU loads inside the guarded shader.

The builder pins both input MSC Metal libraries. It follows all ten
parameter loads in the optimized body back to their byte offsets and
replaces those loads with the exact values used by the proof. Thus the
optimized body uses the values it checked. Legal dispatches already
require the constant buffer to remain stable across lanes and workgroups.
The parent body is kept in the same kernel for failed proofs. Both branches
execute inside the original dispatch at its existing queue position.
One lane records a completion marker after returning from the optimized
body. The CPU counts that marker only after the Metal command buffer
completes. The builder retains the two-way loop hint and uses the MSC
bodies, adding only the branch, scalar parameter reuse and marker.

On the integer-view differential fixture, six qualifying shared-buffer
cases chose optimized MSC, including the 200×128×128 and special-value
cases. The unknown shape and true overlap controls chose parent MSC.
All eight GPU outputs matched the corresponding parent outputs bit for
bit. Apple Metal's LLVM verifier passed before pipeline creation.

## Hardware RT ABBA results

The stock MSC runs averaged **31.19 FPS** and **31.09 GPU ms/frame**.
The all-nine MSC profile averaged **33.65 FPS** and **28.70 GPU ms/frame**.
That is **+7.9% FPS** and **−7.7% GPU time per frame**, including the
runtime guard.

| Run | FPS | GPU ms/frame | Route s | Guarded completion counter delta | Shader cache misses | Pending-pipeline skips |
|---|---:|---:|---:|---:|---:|---:|
| A1 | 31.36 | 31.03 | 76.93 | 0 | 4 | 11 |
| O1 | 33.80 | 28.65 | 74.52 | 2,304 | 8 | 14 |
| O2 | 33.51 | 28.75 | 74.46 | 2,688 | 7 | 421 |
| A2 | 31.02 | 31.15 | 79.19 | 0 | 0 | 0 |

All four scored drives used hardware RT, verified by Metal
acceleration-structure builds. They had zero GPU errors and zero Direct AIR
completions. Each path stayed within 1.32 m of the reference corridor.
The game ran at 1920×1080 with balanced MetalFX temporal scaling, a 60 Hz
target and frame generation off. Both profiles ran one warm-up before
scoring. Each run contributes equally to the means.

Removing reporting intervals with pending-pipeline skips as a sensitivity
check gives **31.19 vs. 33.82 FPS** (**+8.4%**). The full-route result
remains the primary measurement. Live shader compilation and traffic
varied, so the result is directional. The three new passes ran together
on the guarded 16×16 MatMul shader. This run measures the combined profile.

The complete logs, route traces, and machine-readable sequence are in
`/private/tmp/winmac-nine-guard.K8Euz8/range-abba`.

## Reproduction

Generate the base and variant from the same options copied from the capture.
Run the exporter in a disposable compiler copy, with the retained container
in its original location.

```sh
cd /Users/alexey/orca/workspaces/WinMac/direct-air-poc
work=$(mktemp -d /private/tmp/winmac-shared-msc.XXXXXX)
tools="$PWD/tools/metal/direct-air"
sh "$tools/build-exporter.sh" "$work/compiler" --shared-study
exporter="$work/compiler/target/release/examples/direct_air_export"
input="$HOME/WinMac/reports/compiler-next/containers/f8425d3c03df62a0.cdxil"
capture=/private/tmp/winmac-air-coverage.n7vVL1/validation/results.json
PYTHONPATH="$PWD/target/direct-air-offline/py:$tools" /usr/bin/python3 -B - "$capture" "$work/options" <<'PY'
import json, sys
from pathlib import Path
from optimize_workload import options_for_capture
rows = json.loads(Path(sys.argv[1]).read_text())["results"]
row = next(r for r in rows if r["shader"] == "f8425d3c03df62a0")
switches = ("texture_width_waterfall", "guarded_texture_waterfall", "reuse_wave64_ballots",
            "color_wave64_scratch", "elide_lds_bounds", "elide_f16_nan_repair")
Path(sys.argv[2]).write_text(options_for_capture(row["options"][0], dict.fromkeys(switches, True)))
PY
STUDY_READERS=off STUDY_SCOPE=off STUDY_TILE=off STUDY_SSA="$work/base.ssa" \
  "$exporter" "$input" "$work/options"
STUDY_READERS=disjoint STUDY_SCOPE=disjoint STUDY_TILE=2 STUDY_SSA="$work/variant.ssa" \
  "$exporter" "$input" "$work/options"
cmp "$work/base.root" "$work/variant.root"
cmp "$work/base.layout" "$work/variant.layout"
shasum -a 256 "$work/base.dxil" "$work/variant.dxil"
sh tools/macos/metal-bridge.sh target/metal-range-guard "$(command -v x86_64-w64-mingw32-gcc)"
```

Set `WINMAC_SHARED_OPTS_DXIL` to the private variant path and
`WINMAC_SHARED_OPTS_RANGE_AIR` to the generated guard library. Use
`compiler-profile.sh direct-air` with `WINMAC_DIRECT_AIR=0`. The benchmark
runner calls this combination O, requires the scored window to show
successful guarded MSC work, and reports the difference between sampled
completion counters. Each sample after the first covers 128 dispatches.
`RAYS=1` is set by the runner. Use the same game build, benchmark seed,
route and separate stock and optimized caches for every run.

```sh
work=/private/tmp/winmac-nine-guard.K8Euz8
PYTHONPATH="$PWD/target/direct-air-offline/py" /usr/bin/python3 -B \
  tools/metal/direct-air/guard_matrix_msc.py "$work/h0-base.metallib" \
  "$work/h0-variant.metallib" "$work/range/rebuilt"
python3 -B tools/macos/ai-drive/bench-adda.py \
  --out "$work/abba-retry" --prior /private/tmp/winmac-dockside-abba \
  --mods /private/tmp/winmac-seat.QCw18S --legacy-route \
  --winmac target/direct-air-optimized/x86_64-pc-windows-gnullvm/release/winmac.exe \
  --bridge target/metal-range-guard \
  --game "$HOME/Downloads/GTA.6.Recomp-InsaneRamZes/Game/game_scarlett_master.exe" \
  --stock-cache "$work/stock" --opt-cache "$work/opt" \
  --shared-opts-dxil "$work/variant.dxil" \
  --shared-opts-range-air "$work/range/rebuilt/guard.metallib" \
  --runs warm-O warm-A A1 O1 O2 A2
```
