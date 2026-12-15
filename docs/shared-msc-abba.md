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

## Hardware RT run

The benchmark stopped at the O warm-up. Hardware ray tracing was active
and the diagnostic route recorded 40,152 bottom-level and 15,565 top-level
acceleration-structure builds with zero reported GPU errors. The compiled
variant attached to the live pipeline, but every observed attempt fell back.
A and C occupied slots 2 and 1 and named the same 24 MiB GPU and CPU
backing range. The two warm-ups with integer views recorded 4,090 and 110
parent MatMul dispatches across their logged work intervals, and zero
guarded completions. Those runs did not yield an all-nine FPS measurement.

The descriptor ranges establish shared backing, while the dispatch's
actual read and write elements depend on its live parameter buffer. A
range proof for those individual accesses, including parameter stability
through execution, is needed to admit that binding.

Logs and integer-view replay outputs are under
`/private/tmp/winmac-nine-guard.K8Euz8`. The final route's decision trace
is `alias-diagnostic/warm-O/game.log`.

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
sh tools/macos/metal-bridge.sh target/metal-nine-guard "$(command -v x86_64-w64-mingw32-gcc)"
```

Set `WINMAC_SHARED_OPTS_DXIL` to the private variant path and use
`compiler-profile.sh direct-air` with `WINMAC_DIRECT_AIR=0`. The benchmark
runner calls this combination O, requires the scored window to show
successful guarded MSC work, and reports the difference between sampled
completion counters. Each sample after the first covers 128 dispatches.
`RAYS=1` is set by the runner. Use the same game build, benchmark seed,
route and separate stock and optimized caches for every run.

```sh
work=/private/tmp/winmac-nine-guard.K8Euz8
python3 -B tools/macos/ai-drive/bench-adda.py \
  --out "$work/abba-retry" --prior /private/tmp/winmac-dockside-abba \
  --mods /private/tmp/winmac-seat.QCw18S --legacy-route \
  --winmac target/direct-air-optimized/x86_64-pc-windows-gnullvm/release/winmac.exe \
  --bridge target/metal-nine-guard \
  --game "$HOME/Downloads/GTA.6.Recomp-InsaneRamZes/Game/game_scarlett_master.exe" \
  --stock-cache "$work/stock" --opt-cache "$work/opt" \
  --shared-opts-dxil "$work/variant.dxil" --runs warm-O warm-A A1 O1 O2 A2
```
