# Matched compiler optimization experiment

See [Astra follow-up findings](direct-air-astra-findings.md) for proposed
additions and the evidence for each.

The experiment has two independent switches. `compiler-profile.sh` selects the WinMac compiler passes. `play.sh` selects MSC or Direct AIR. All four configurations can use the same integrated WinMac executable and native Metal bridge with the installed title, prefix, and saves in place.

The [dockside ADDA benchmark](direct-air-dockside-adda.md) measures A and D on the same automated route. The [dockside ABBA benchmark](direct-air-dockside-abba.md) compares A and B with the stock compiler profile.

| Run | WinMac compiler profile | Compute backend | Candidate manifest |
|---|---|---|---|
| A | `baseline` | MSC | None |
| B | `baseline` | Direct AIR, with MSC fallback | Existing stock seed |
| C | `direct-air` | MSC | None |
| D | `direct-air` | Direct AIR, with optimized MSC fallback | Newly generated optimized seed |

Run one command at a time. Keep resolution, ray mode, scene, and the other existing WinMac settings the same. Populate each compiler profile's cache before comparing FPS. The compiler build fingerprint may cause a fresh translation cache warm-up even with the new passes disabled. The first compile can produce a black screen for about a minute and incomplete water, objects, or effects. Let the shader overlay reach zero, then restart before comparing gameplay.

```sh
cd /Users/alexey/orca/workspaces/WinMac/direct-air-poc
export CARGO_TARGET_DIR="$PWD/target/direct-air-optimized"
export BRIDGE_DIR=metal-direct-air-refresh RAYS=1
unset WINMAC_DIRECT_AIR_ALLOW WINMAC_DIRECT_AIR_DENY
game="$HOME/Downloads/GTA.6.Recomp-InsaneRamZes/Game/game_scarlett_master.exe"
stock=/private/tmp/winmac-direct-air.ilAAv8
stock_seed=/private/tmp/winmac-air-refresh.qv0kK8/seed
opt=/private/tmp/winmac-air-optimized.xtiTUE

# A
tools/macos/compiler-profile.sh baseline \
  tools/metal/direct-air/play.sh baseline "$stock" "$game"

# B
WINMAC_DIRECT_AIR_DIR="$stock_seed" tools/macos/compiler-profile.sh baseline \
  tools/metal/direct-air/play.sh experimental "$stock" "$game"

# C
tools/macos/compiler-profile.sh direct-air \
  tools/metal/direct-air/play.sh baseline "$opt/runtime" "$game"

# D
WINMAC_DIRECT_AIR_DIR="$opt/validation/seed" tools/macos/compiler-profile.sh direct-air \
  tools/metal/direct-air/play.sh experimental "$opt/runtime" "$game"
```

B uses the entire existing 133-entry stock cohort to match D. The earlier `validated` launcher mode and stock manifest are still available. A/B share the stock experiment caches, and C/D share the optimized experiment caches. The launcher prints a separate log path for each run. Use `direct-air selected` and `direct-air completed` to check which shaders actually run. A title dispatch outside the Direct AIR manifest uses the current compiler profile's MSC path.

## Shared compiler boundary

Imported the opt-in compiler changes from `research-testing` at `4e93c1d1d390fda71dbf08a315ebe6f17ce74538` onto the PoC. The compiler builds cached native resource information and a live symbolic module as before. The offline exporter records the graph at serialization, after native lowering and the symbolic DXIL optimizations. It keys each captured graph on the exact serializer output and retrieves the one returned by translation, including when an optimized lowering retries. MSC uses the resulting rooted DXIL. Direct AIR consumes the corresponding symbolic graph and applies its existing AIR cleanup sequence.

| Optimization | Status in C and D |
|---|---|
| Native FP16 RNE and selective NaN repair | Enabled through the repair-elision switch. Lowering emits explicit half truncation and packing plus retained repairs where bits are observable. The AIR selector already lowers those casts. In the captured cohort, 89 Resolve shaders gained native half truncations. |
| LDS bounds elision | Enabled. Shared range proofs remove bounds checks before emission. The isolated NoHair control changed. |
| Wave64 scratch coloring and private ballot reuse | Enabled. The shared graph carries the revised scratch and barrier sequence. Both individual controls changed HairOnly. |
| Wave32 texture width and guarded explicit sampling waterfalls | Enabled. The resource proofs and rewritten control flow are shared. Width changed both Resolve controls; guarded sampling did not change the sampled controls. Compilation alone cannot establish all descriptor or participation behavior on the device. |
| Ordinary local-mask and nested first-lane traversal | Disabled. The transformations sit before the boundary, but the port requires an explicit checked binding and convergence contract that general live dispatches do not supply. |
| Typed SRV specialization, barrier-scope narrowing, AIR loop hints, and AGX instruction edits | Outside the shared profile. The first two need stronger runtime binding and effect proofs. AIR loop hints and AGX edits require separate backend work. |
| Gather split, deferred writes, list ordering or a new classifier dispatch, and adaptive traversal | Outside the experiment. The newer Astra classification and Gather milestones through `8356ab056d9baa4ed5ba18b6b1ab1bdb182993f5` provide offline evidence for those designs. They change dispatch or storage contracts. |

The latest research also extends symbolic export to more atomic programs. Those exporter and AIR operation changes are outside this matched cohort. The offline exporter accepts the added native half type and still fails closed on unsupported graph operations.

## Offline preparation and checks

The fresh capture contributed 133 exact matches to the existing stock seed. With the new passes disabled, the integrated compiler reproduced all 133 captured rooted DXIL containers byte for byte. Under the optimized profile it compiled 133 pairs. All seven Gather pairs were unchanged, both Lighting pairs changed, and all 124 Resolve pairs changed. Root bytes, stage layout, and threadgroup geometry matched the captured stock layouts. Every optimized graph was lowered and verified with LLVM before generating its own Direct AIR library. The optimized seed lives separately. Its key combines the original full shader hash with the actual optimized rooted DXIL digest.

The compiler suite passed 395 tests, with 11 ignored and three filtered out. The Windows release build passed. All 133 optimized references created an MSC PSO and selected a Direct AIR PSO with matching threadgroup dimensions, SIMD width, and static threadgroup memory. The optimized seed therefore covers 1,688,303 dispatch calls and slots (15.11%) and 53,184.4 ms of attributed compute time (32.73%) in the 295-second stock capture. These are workload weights for the eligible set. Live optimized execution and performance still need the manual run.

Each of two one-group Resolve fixtures ran once through A, B, C, and D with CPU-admitted synthetic bindings. The width-only change in `8c99` and the width plus FP16 change in `2302` matched 393,216 CPU-reference bytes per configuration, including guards. The replay used the actual C-side MSC metallibs emitted by WinMac's bridge from the optimized rooted inputs. No performance measurements were taken.

```sh
research="$PWD/../research/research"
exporter="$PWD/target/direct-air-optimized-exporter/target/release/examples/direct_air_export"
converter="$HOME/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib"
bridge="$PWD/target/metal-direct-air-refresh/x86_64-unix/winmac_metal.so"
fresh=/private/tmp/winmac-air-refresh.qv0kK8/fresh-eligibility/eligibility.json
opt=$(mktemp -d /private/tmp/winmac-air-optimized.XXXXXX)

sh tools/metal/direct-air/build-exporter.sh target/direct-air-optimized-exporter
export PYTHONPATH="$PWD/target/direct-air-offline/py"
tools/macos/compiler-profile.sh direct-air /usr/bin/python3 -B tools/metal/direct-air/optimize_workload.py \
  "$fresh" /private/tmp/winmac-air-refresh.qv0kK8/seed/manifest-v1.json "$exporter" "$opt/pairs"
sh tools/metal/direct-air/smoke.sh "$opt"
/usr/bin/python3 -B tools/metal/direct-air/validate_optimized.py \
  "$opt/pairs/optimized.json" "$opt/smoke" "$bridge" "$converter" "$opt/validation" \
  --save-msc 8c9910d177e922b6 --save-msc 230256e20bfd61ab
/usr/bin/python3 -B tools/metal/direct-air/check_optimized_resolve.py \
  "$research" "$opt/pairs/optimized.json" "$opt/validation" "$opt/resolve-width"
/usr/bin/python3 -B tools/metal/direct-air/check_optimized_resolve.py \
  "$research" "$opt/pairs/optimized.json" "$opt/validation" "$opt/resolve-fp16" --fixture fp16-width
```
