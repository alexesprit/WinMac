# Full shader-pack Direct AIR census

See [Astra follow-up findings](direct-air-astra-findings.md) for candidate
backend changes and shared compiler optimizations.

The inventory reads the installed title's `shaders.rpf` and its executable,
the same two inputs used by the existing offline shader and pipeline-pack
tools. It uses WinMac's SGD5, packed-pipeline and shader-container parsers.
The main denominator is 25,904 distinct original containers by full BLAKE3,
from 26,518 records. It includes 2,682 compute containers. The pipeline pack
also supplies 2,684 distinct reconstructed FSPX compute variants from 2,693
compute records. Those are a separate denominator. A packed native variant
can refer to the same logical shader as an original container while exposing
different metadata and producing different rooted DXIL. Six packed graphics
programs have no matching source container in these inputs. They include
three pixel programs, two vertex programs and one auxiliary fetch program.
The per-shader ledger
keeps all original names, native stage associations, pack roles and aliases.

The run used the most common effective stock compiler options from the
five-minute hardware-RT capture. This is one reproducible configuration
per original container or packed variant. Live replacements and other
specializations are accounted for separately with the captured rooted DXIL.
The prior 471-entry manifest supplied 469 exact reusable artifacts. Two
Gather specializations use different `shader_clean`, `fast_math` and
`fast_flush` settings in the capture. Their stock pack results remain
separate from the earlier runtime and execution evidence.
Direct AIR currently exports and lowers compute. Graphics rows preserve their
stage and family with a stage-specific refusal at each phase.

## Results

| Phase | Original compute containers | Reconstructed pack compute variants |
|---|---:|---:|
| Unique inputs | 2,682 | 2,684 |
| SSA exported | 2,669 | 512 |
| AIR IR generated | 1,168 | 53 |
| LLVM verified and metallib written | 1,099 | 7 |
| Metal pipeline created | 1,099 | 7 |
| Strict bridge and root-argument checks passed | 1,099 | 7 |

The 1,099 successful original compute identities represent 40.98% of the
original compute pack. Of these, 630 were checked with fresh offline
pipelines and 469 reused the earlier strict checks on the exact artifacts.
The census also reused 1,084 SSA graphs. The resume check reproduced the
same JSONL digest from the saved checkpoints.

All 23,222 original graphics-stage containers fall outside the compute
backend, as do the six graphics programs with only pack records. Of the
original compute inputs, 13 fail upstream of SSA with an untracked lane-mask
join. All 69 original inputs that emit AIR but fail LLVM verification fail
on the Lighting emitter's undefined `%lane` operand. The emitter needs to lower the local
thread coordinate into its actual argument ABI. The census leaves it as is.

The packed variant cohort is dominated by a separate upstream parser
restriction. 1,469 of the 2,172 export failures report an unknown FSPX root
type. In all 1,469 cases, the refused metadata contains tag 0, which the
shared `RootType` enum names `Constants` and the FSPX parser declines.
Supporting the tag would remove that first rejection. The later stages on
those variants and the corresponding live workload benefit remain unknown.

## Coverage priorities

| Only observed blocker on at least one selector | Original compute | Packed variants | Exact-match gameplay GPU ms |
|---|---:|---:|---:|
| Workgroup geometry | 592 | 284 | 29,259.5 |
| Resource or binding form | 116 | 45 | 4,616.8 |
| Lighting local thread ID emission | 69 | 46 | 1,418.8 |
| RT root signature | 36 | 20 | 337.6 |
| Adding `textureGather.f32` to a selector for the required shapes | 35 | 15 | 1,704.6 |
| 32-byte inline root requirement | 23 | 1 | 640.2 |
| RT shared memory | 13 | 5 | 3,917.5 |

These rows count a shader once per capability. One shader may have alternate
paths through different selectors, so rows can overlap. For example, 253
original shaders have an RT root signature plus geometry among their smallest
observed blocker sets, and 68 have geometry plus raw atomics. The 592
geometry-only opportunities include 138 original `64×1×1` shaders and 114
`16×16×1` shaders. The limitation is selector-specific. A shape supported by
the matrix selector can still be blocked on a selector that supports the
shader's instructions. Workgroup-ID mapping, cross-SIMD participation and
shared memory semantics still need validation for expanded shapes.

The uniform pack profile reproduces 1,085 of the 1,114 captured compute
identities byte for byte. Its 469 exact ABI passes account for 133,138 direct
dispatches, 3,532,994 indirect slots and 58,941.8 ms of attributed compute time.
The other 29 capture rows match only at the source level, so their pack
results do not establish compatibility with those live variants. The earlier
471-entry experiment used each capture's effective options and stays in place.

| Active gap | Capture GPU ms | Evidence and next constraint |
|---|---:|---|
| IrradianceCache Shade | 5,429.2 | Exact SSA. `64×1×1`, shared memory, barriers and a raw LDS add need a multi-SIMD correctness study. |
| Primary Shade | 2,848.4 | Exact SSA. The RT selector's first gate is a 128-word shared allocation. Relaxing it will expose the full shader's sampling, ballot and lane-read constraints. |
| Primary GatherVBuffer WithFar | 2,123.9 | Source-only match. The live replacement needs its own exact symbolic graph and view ABI. The pack original also has 512 LDS words and raw exchanges. |
| IrradianceCache IntegrateIrradianceSH | 1,715.4 | Exact SSA. The pack ledger records the per-selector geometry, resource and operation refusals. |

The capture also recorded 6,743,550 direct draws and 22,247,166 indirect
draw slots across 1,691 graphics pipelines. The profile does not attribute
those samples to individual graphics stages. All timing figures above are
attribution from the previous gameplay capture.

## Method

Each compute result distinguishes SSA export, AIR IR generation, LLVM
verification, metallib packaging, Metal compute pipeline creation, and
strict bridge compatibility. The latter compares the reflected buffer set,
threadgroup geometry, SIMD width and static threadgroup memory against the
stock MSC reference. It checks whether the bridge can select a library for
that exact identity in a temporary single-entry probe. The report also
checks the SSA's used root constant, SRV and static sampler offsets against
the packed host root layout. The game manifests
are untouched. A passed ABI check describes bridge compatibility and leaves
execution and semantic equivalence unverified. Earlier execution evidence
is carried only for exact identities that were already admitted.

Successful graphics and compute inventory locations, exact graph and DXIL
identities, errors, backend source checks and per-selector results are
recorded in the private machine-readable ledger. First failures stop a
selector. Independent inspection of the entire exported graph also counts
known geometry and root constraints, unsupported DXIL intrinsic variants
and raw atomics. Resource properties are recorded separately. The report
keeps a blocker set per selector, then removes supersets for each shader.
An estimated single-capability opportunity counts an identity once if a
selector has just that one observed blocker. Category-level estimates can
include several related operation forms. These are optimistic estimates
within the observed blockers. Unreached validation and operand constraints
can add work. Incidence and overlapping combinations are separate from the
single-capability estimates and should not be summed.

## Reproduce and resume

Use the same directory and inputs to resume an interrupted census. Complete
compute checkpoints are per identity and written atomically. The input
fingerprint prevents mixing different builds, compiler options and ledgers.
The working report can be rebuilt from the finished JSONL without a new
Metal probe. The probe creates a pipeline in a separate process and
submits no dispatches.

```sh
cd /Users/alexey/orca/workspaces/WinMac/direct-air-poc
work=$(mktemp -d /private/tmp/winmac-air-pack.XXXXXX)
game="$HOME/Downloads/GTA.6.Recomp-InsaneRamZes/Game"
expanded=/private/tmp/winmac-air-coverage.n7vVL1/validation
profile=/private/tmp/winmac-direct-air.ilAAv8/capture.JgNTWB/workload.json
admitted=/private/tmp/winmac-air-471.aAJtLQ/admission/results.json
converter="$HOME/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib"
export PYTHONPATH="$PWD/target/direct-air-offline/py"

sh tools/metal/direct-air/build-pack-inventory.sh "$work/build"
"$work/build/target/release/pack_inventory" "$work/inventory" \
  "$game/shaders.rpf" "$game/game_scarlett_master.exe"
jq -r '[.results[].options[0] // empty] | group_by(.) | max_by(length) | .[0]' \
  "$expanded/results.json" > "$work/stock.options"

/usr/bin/python3 -B tools/metal/direct-air/pack_census.py \
  "$work/inventory" "$work/stock.options" "$expanded/results.json" "$admitted" \
  target/direct-air-coverage-exporter/target/release/examples/direct_air_export \
  /private/tmp/winmac-air-coverage.n7vVL1/probe/smoke \
  target/metal-direct-air-471/x86_64-unix/winmac_metal.so "$converter" "$work/census"

/usr/bin/python3 -B tools/metal/direct-air/pack_report.py \
  "$work/census/results.jsonl" "$work/inventory" "$expanded/results.json" "$profile" "$work/summary.json"
```

Read `target/direct-air-pack-census/coverage.jsonl` for per-identity results
including reasons and stages, `flat.csv` in the same directory for filtering,
and `summary.json` for counts, overlap, family coverage and the gameplay join.
The retained raw run is `/private/tmp/winmac-air-pack.aSKIgX`.
Source, intermediate and Metal diagnostics
for each identity are under `census/cases` or referenced by reused graph
and library paths. Game-derived files stay outside Git.
