# Expanded Direct AIR coverage

For the subsequent 471-pipeline opt-in, see [Full census runtime admission](direct-air-full-census.md).

The separate stock expanded seed admits **159 compute pipelines**, up from 133.
The additions are the 25 remaining Gather variants and `CS_ClassifyRayTiles`.
Each addition reproduced the captured rooted DXIL byte for byte, emitted a
byte-identical copy of Astra's original Direct AIR library and passed the
live bridge's offline creation path with buffers 0, 1 and 2 reflected,
matching threadgroup dimensions, SIMD width and static threadgroup memory.

The original 133 manifest entries and metallibs compare byte for byte with
the stock seed. The A/B/C/D launchers, runtime and compiler optimization
profiles are unchanged. Expanded selection uses the original single-dispatch
shaders and existing MSC fallback.

## Fresh capture

The retained `capture.JgNTWB` covers 295.438 seconds. The census replays the
logged effective compiler options and requires the full original container
BLAKE3 and exact rooted DXIL digest from the specific captured compute
variant. An exported original graph for a replacement or another
specialization counts only in the source-graph row. Shader counts are
unique compute identities in this capture. Dispatch calls and indirect
slots are completion-associated counters. An indirect slot can contain no
work. GPU time is the attributed pure-compute encoder sample sum. Entries
with no attributed sample contribute zero to that sum.

| Stage | Unique shaders | Direct calls | Indirect slots | Attributed GPU ms |
|---|---:|---:|---:|---:|
| Captured compute workload | 1,114 | 5,532,336 | 5,640,700 | 162,494.2 |
| Original-source graph exported | 1,114 | 5,532,336 | 5,640,700 | 162,494.2 |
| Graph with exact captured rooted DXIL | 1,092 | 5,423,301 | 5,544,519 | 151,037.1 |
| AIR verified and metallib emitted | 471 | 133,138 | 3,543,386 | 69,151.2 |
| Standalone Metal PSO created | 471 | 133,138 | 3,543,386 | 69,151.2 |
| Prior stock runtime admission and completed in-game work | 133 | 4,744 | 1,683,559 | 53,184.4 |
| Expanded runtime ABI admission | 159 | 9,940 | 1,813,459 | 53,824.4 |
| Expanded entries with prior GPU differential evidence | 32 | 9,940 | 270,489 | 20,179.6 |

The expanded seed covers 14.27% of shaders, 16.32% of calls plus slots and
33.12% of attributed compute GPU time. The previous seed covered 15.11%
of calls plus slots and 32.73% of attributed compute GPU time. The 26
additions contribute 5,196 direct calls, 129,900 indirect slots and 640.0 ms.
The 312 other successful standalone PSOs stay outside the manifest because
they lack the runtime binding and execution evidence for this experiment.

| Family | Captured | Exact graph | AIR and PSO | Runtime admitted | Prior GPU differential | Admitted calls | Admitted indirect slots | Admitted GPU ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Gather | 32 | 32 | 32 | 32 | 7 | 0 | 166,272 | 14,503.0 |
| ClassifyRayTiles | 1 | 1 | 1 | 1 | 1 | 5,196 | 0 | 48.2 |
| Resolve | 124 | 124 | 124 | 124 | 22 | 0 | 1,647,187 | 39,154.5 |
| Lighting | 2 | 2 | 2 | 2 | 2 | 4,744 | 0 | 118.7 |
| IrradianceCache | 26 | 24 | 6 | 0 | 0 | 0 | 0 | 0 |
| Primary | 22 | 21 | 6 | 0 | 0 | 0 | 0 | 0 |
| ScreenProbes | 12 | 10 | 2 | 0 | 0 | 0 | 0 | 0 |
| Other | 895 | 878 | 298 | 0 | 0 | 0 | 0 | 0 |

The 25 additional Gather programs have compile, strict archive/reflection
and bridge ABI evidence. The classifier has those checks plus the exact
retained GPU-differential library. Previous differential evidence applies
to 31 original entries. Live completed-work evidence applies to the
original 133. The additions await in-game execution and visual validation.

## Exporter, fixtures and native evidence

The exporter now serializes RMW, compare exchange and anonymous result
structs. It records the exact graph selected by the emitter. In the exact
capture joins, 59 shaders contain 141 raw RMW operations and one shader
(`02384a60fda6f2d0`) contains CAS. The emitter's DXIL writer fixes raw atomic
ordering to sequential consistency and uses the cross-thread scope.
These records carry the operation and values, with those implicit
semantics supplied by the writer. The Direct AIR selector still refuses
raw RMW and CAS. The classifier uses two supported DXIL resource
`atomicBinOp` adds, independent of these raw instructions.

We rebuilt the retained classifier CPU interpreter and ran 15 fixtures over
13,840 groups. All retained host output hashes matched. We checked 150 saved
MSC and Direct AIR GPU dispatches against that local CPU rerun, including
184,630 records, class membership, full payloads, both counter arrays,
padding and unwritten entries. The classifier's emitted library SHA-256
matches the recorded Direct AIR library in every tested panel. Astra's
classifier-to-consumer experiments establish synthetic compatibility for
the original seven Gather programs under their checked resource contracts.
Those tests do not establish the title's live producer-consumer binding,
or execution correctness for the 25 holdouts.

`native_compare.py` checks the archived main, constant-program prefix,
complete GPU text, relocations with resolved external symbol records and
section metadata. Across the 26 retained MSC/Direct AIR pairs all mains and
complete text differed. The classifier had matching empty relocation
tables. A synthetic destination-permutation control had identical mains
and different 128-byte constant-program prefixes. The comparator detects
that difference. Native archive comparisons do not recover final linked
driver code. Astra's later archive study also found same-function cases
where strict archive lookup selected different archives but GPU work
followed the first loaded body. Future execution comparisons changing an
archive under the same function should isolate processes and use an
output-changing control.

## Remaining high-cost shaders

| Shader | Attributed capture GPU ms | Current blocker |
|---|---:|---|
| IrradianceCache Shade `a53a7977fe762268` | 5,429.2 | Exact graph. 64×1×1, multiple LDS globals, 805 shader barrier calls, 382 ballots and a raw LDS add. Needs multi-SIMD wave and synchronization semantics with schedule-independent tests. |
| Primary Shade `2fe078146e7045ff` | 2,848.4 | Exact graph. 8×4×1 with a 128-word shared allocation and four LDS stores. Mapping the simple allocation is a contained implementation task. Admission also needs evidence for participation in ballots and lane reads, the seven-static-sampler layout, comparison/gather sampling and atomic behavior together in the complete shader. |
| Primary GatherVBuffer WithFar `3592426e3e9142d8` | 2,123.9 | The native graph exports. The capture uses a bundled replacement with a different root, including extra space-1 views. The captured replacement requires its own supported graph input and verified view/ray ABI. The original graph's 512-word LDS and raw exchanges cannot stand in for that replacement. |

Of the 621 exact graphs the current selectors refused, first failures
were geometry/wave/specialization (460), layout/binding (113), unsupported
operations (47) and resource handling (1). These are first-failure counts.
Twenty-two more source graphs exported with different rooted DXIL. They
stay outside runtime admission. The latest loop hints, deferred writes,
classifier reordering, split dispatches and adaptive traversal are outside
the expanded seed. This keeps native and synthetic evidence for the intact
shader paths applicable.

## Run manually

Use the same installed WinMac configuration, Wine prefix and title as the
existing launcher. The launcher also loads `~/WinMac/defaults.sh` when
present. The installed defaults file lets settings supplied in the launch
environment take precedence. Set `WINMAC_USE_DEFAULTS=0` to bypass that file.
The benchmark runner uses its own settings. The new seed and cache are
outside the checkout. The following command uses stock compiler options
and the full expanded seed with hardware ray tracing.

```sh
cd /Users/alexey/orca/workspaces/WinMac/direct-air-poc
expanded=/private/tmp/winmac-air-coverage.n7vVL1
game="$HOME/Downloads/GTA.6.Recomp-InsaneRamZes/Game/game_scarlett_master.exe"
unset WINMAC_DIRECT_AIR_ALLOW WINMAC_DIRECT_AIR_DENY
RAYS=1 BRIDGE_DIR=metal-direct-air-refresh \
CARGO_TARGET_DIR="$PWD/target/direct-air-optimized" \
WINMAC_DIRECT_AIR_DIR="$expanded/validation/seed" \
  tools/macos/compiler-profile.sh baseline \
  tools/metal/direct-air/play.sh experimental "$expanded/runtime" "$game"
```

To limit the expanded test to the classifier and Gather families, set
`WINMAC_DIRECT_AIR_ALLOW=Classifier,Gather` on that command. Set
`WINMAC_DIRECT_AIR_DENY=<shader-hash-or-family>` to exclude a problem
without rebuilding. Use `validated` instead of `experimental` for the 32
differential-tested entries. The launcher prints the run log. Use
`direct-air selected`, `direct-air fallback` and `direct-air completed`
in that log to verify selection and actual work. The first run may compile
shaders into the separate cache.

## Reproduce the offline work

Research inputs were pinned to `research@ea63b85f558f37fae64e977f5a8a8e8b72283e96`
with the atomic export from `27ea7a2`, anonymous CAS serialization from
`d269b1a`, holdout PSOs from `1859896`, classifier evidence from `1ef3db3`
and native comparisons from `f70493f`. We also reviewed the later
`822cf79c1bb7625387c7c06bf4e2778f3ab3549a` archive identity milestone.
The optimized profile remains pinned to `research-testing@4e93c1d`.
The named inventory, compile and reflection ledgers and the classifier
fixtures are copied under the private expanded directory. Neither research
worktree was modified.

```sh
cd /Users/alexey/orca/workspaces/WinMac/direct-air-poc
expanded=/private/tmp/winmac-air-coverage.n7vVL1
capture=/private/tmp/winmac-direct-air.ilAAv8/capture.JgNTWB/workload.json
stock=/private/tmp/winmac-air-refresh.qv0kK8/seed
repeat=$(mktemp -d /private/tmp/winmac-air-coverage-repeat.XXXXXX)
bridge="$PWD/target/metal-direct-air-refresh/x86_64-unix/winmac_metal.so"
converter="$HOME/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib"
export PYTHONPATH="$PWD/target/direct-air-offline/py"
sh tools/metal/direct-air/build-exporter.sh target/direct-air-coverage-exporter
bash tools/metal/direct-air/smoke.sh "$repeat/probe"
/usr/bin/python3 -B tools/metal/direct-air/coverage.py \
  "$capture" "$stock" target/direct-air-coverage-exporter/target/release/examples/direct_air_export \
  "$expanded/research-inventory.csv" "$repeat/census"
/usr/bin/python3 -B tools/metal/direct-air/coverage_admit.py \
  "$repeat/census/coverage.json" "$stock" "$expanded/research-reflection.csv" \
  "$repeat/probe/smoke" "$bridge" "$converter" "$repeat/validation" \
  --classifier-evidence "$expanded/research-producer"
```

The existing private run contains `validation/results.json` with per-identity
records and logs, `coverage-summary.json` with full family-by-stage weights,
and `research-native/comparison.json` with native comparisons. The PSO probe
uses a separate process for each library check and encodes no dispatches.
No new GPU execution tests or gameplay were run.
