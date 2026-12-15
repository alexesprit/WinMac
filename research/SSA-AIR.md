# Translating retained compute programs directly to AIR

**Verified.** A second experimental path bypasses DXIL serialization and Metal Shader Converter (MSC) for **three complete retained matrix programs** and four GFX10 controls. It uses the original WinMac front end and most of the existing lowering. The [earlier selector](ARCHITECTURE.md#end-to-end-compute-slice) splits before that lowering and supports a smaller instruction set. The [tiled AIR reference](SHAPES.md) is a separate handwritten algorithm.

**Preliminary.** Bypassing MSC at this point makes little difference to execution time. There is considerably more to gain from the binding information available to a compiler or a pipeline selector. These tests use synthetic inputs and saved dispatch frequencies, without a game launch. All files below are local.

## Where the graph comes from

**Source and verified.** The [installer](direct/scripts/module_build.py) copies the prior [range study](LDS.md) without touching the runtime. It uses the existing CDXIL containers as input to WinMac's native program extraction, decoding, SSA, structuring, resource and I/O passes. The [Rust adapter](direct/src/module.rs) uses the live plan, block order, folded edges and phi predecessor mapping of WinMac's symbolic module. It runs in Shader::finish after the half-use and optional LDS analyses and before writing bitcode. The private writer has a tripwire. The adapter returns a text graph through the existing byte vector slot and verifies the prefix after the final choice. The first design assumed just one lowering per input. WinMac tried three, so saving the last visited graph would have been fragile.

The [emitter](direct/scripts/ssa.py) lowers scalar arithmetic, casts, control flow, shared memory, typed and raw access, handles, system values, legacy conversions, FMA and barriers. It constructs new kernel metadata and packages llvmlite bitcode with the [independent library writer](direct/scripts/emit.py). No serialized DXIL, MSC library, MSL source or Apple-generated AIR is an input to emission. The vocabulary still includes dx.op, the WinMac FP16 repairs and the original synchronization choices. This experiment measures the cost of the last translation step with most earlier decisions held fixed. It does not remove DirectX semantics from the front end.

* Heap records in buffer 0 have a 24-byte physical stride, with address at byte 0, texture resource ID at 8 and metadata at 16. Buffer 1 remains bound. The entry needs no samplers.
* GFX10 controls use a pointer to constant data in a descriptor at buffer 2. Matrix inputs have eight inline words there and a separate pointer to t255, space 1, at byte 32. The abstract descriptor offset from word 4 advances in steps of 32. Matrix PSOs and dispatches use exactly 16 × 16 or 8 × 8. The existing runner binds resources and declares residency.
* Marker names in [the runs](direct/scripts/ssa_runs.py) denote the same profiles on both sides. Tagged and ssa use the half-use proof. srctag and ssaB add LDS bounds. srv and ssaR add the disjoint reader contract. srcsrv and ssaBR do both. A final C adds ordinary LLVM combining, CFG simplification, GVN and DCE.
* This covers valid, immutable bindings on this host. No null views, partial raw backing, unsupported resource operations, dynamic layouts or general CPU/Metal consistency claims. Mode 11 emits atomic.fence(7,4,3) followed by wg.barrier(0,1). Mode 9 emits wg.barrier(2,1). Legacy narrowing follows the observed MSC clamp, mask and exceptional-value expansion, with no claim of general RTZ equivalence.

## Cross-stage checks

**Verified.** [40 control runs](direct/raw/module-controls.csv) matched both CPU and saved MSC, including all 30,720 output words and every guard. Each profile used the same native instruction fixture as MSC. The 12 [symbolic inventories](direct/raw/module-pack.log) match the corresponding DXIL call multisets. The 36 [archive measurements](direct/raw/module-region.csv) preserve six selected AIR call counts in each matched triple. All 36 extracted mains have different hashes. At 16 × 16 with both proofs, MSC, direct and cleaned direct have 9,920, 9,926 and 9,864 main bytes. Each has 64 FMA calls, 12 typed reads, four writes, four texture fences, two group barriers and two native 0751 windows. The [shorter measured backward displacements](BRANCHES.md) are 1,842, 1,844 and 1,740 bytes. At R16 the corresponding group markers are nine 2751 windows. These are anchor and displacement comparisons only.

[Diagnostic replay](replay/raw/shapes/ssaPilot/checked.json) passed 270 arrays across normal, integer and exceptional data with one and three chained dispatches. Both 68-shape orders passed a further 1,088 arrays against CPU and unmodified GPU outputs. Exceptional CPU differences were exclusively NaN bits. The PR58 adapter matched all four GPU payloads on [six sizes](direct/raw/ssaLong.csv) and [five edge cases](direct/raw/ssaEdge.csv). The latter have intentionally incorrect placeholder CPU expectations. Six-segment K1536 measured 143.23 µs via MSC and 143.63 via direct SSA, versus 119.75 handwritten Metal and 119.71 tiled AIR.

**Preliminary.** Weighted sums in milliseconds of seven rotated GPU medians per layout, 32 serial repetitions. Weights total 2,592 recorded dispatches over 24 samples. No guard CPU cost, compilation time, concurrent game work or frame timing is included.

| Route | [Forward](replay/raw/shapes/ssaFull/weighted.csv) | [Reverse](replay/raw/shapes/ssaReverse/weighted.csv) |
|---|---:|---:|
| Current WinMac | 347.286 | 344.974 |
| Tagged MSC | 32.472 | 31.996 |
| Tagged direct | 32.552 | 32.108 |
| Both proofs MSC | 22.003 | 21.501 |
| Both proofs direct | 21.743 | 21.603 |
| Both proofs direct and clean | 22.093 | 21.521 |
| Handwritten Metal | 17.785 | 17.503 |
| Handwritten tiled AIR on the heap | 14.827 | 14.652 |

## Binding experiments and exclusive ownership

**Verified.** The [factorial variants](direct/scripts/ssa_views.py) start from the cleaned graph with both proofs. The first controls require immutable, independent half-float views. The t variant folds only top-bit tests of format words indexed by an actual typed heap slot. The h variant narrows a widened half texel directly, preserving the conversion boundary for NaNs. The r variant only needs the first output component on R16. The p variant reads nonempty SRVs by buffer address with a checked length, a safe fallback address and explicit widening. It assumes contiguous buffer-backed views below 4 GiB. The f ablation removes only the remaining texture fences immediately before product reads. [Five shapes](replay/raw/shapes/viewDiag/medians.csv) and [reverse](replay/raw/shapes/viewRev/medians.csv) passed 720 arrays. [All layouts](replay/raw/shapes/viewFull/checked.json) passed another 612. [PR58](direct/raw/viewLong.csv) and [stress](direct/raw/viewStress.csv) tested thrp with product fences intact.

**Preliminary.** [Weighted ms](replay/raw/shapes/viewFull/weighted.csv) went from 21.583 cleaned direct to 20.403 thr, 19.390 thrp, 17.607 thrf and 16.420 thrpf. Metal was 17.583 and tiled AIR 14.708. On R16 at 115 × 32 × 3 the thrp → thrpf change was 7.36 → 5.46 µs. A reduced binary size alone would not establish either gain. K1536 with thrp gave 129.04 vs 142.13 µs.

**Verified within a finite domain.** The [checker](direct/scripts/owners.py) finds all read-write views, requires adjacent read/store pairs in the typed effect sequence of each block with identical handles and coordinates, finds their deepest common dominator and rejects a cycle below it. Assume every invocation enters this suffix. Earlier input branches may be data-dependent. Every demanded phi value must agree across all its incoming edges. Unknown sources are refused. For the concrete parameter words and group counts, enumerate every possible lane and group. Reject any reused or out-of-range output coordinate, including a second pair on the same thread. The [68 dispatches](direct/raw/module-owners.csv) covered 28,205 texel occurrences over their separate address sets. A second check requires the full contiguous output interval in each case.

[51 negative controls](direct/raw/owner-negatives.csv) include colliding coordinates, an extra grid dimension, an address from shared memory, cycles, wrong descriptors and unsupported operations. The [private selector](direct/scripts/owners_test.py) uses exact dispatch keys, root constants, immutable resources and [the prior independent-view check](replay/src/shape_guard.h). It checks the actual pipeline and input file hashes before starting the harness. The [test](direct/scripts/owner_dispatch.py) retained the existing barriers **between** dispatches. [77 selections and 66 fallbacks](direct/raw/owner-dispatch.csv) passed 429 output arrays. It refused 1,573 CPU-side corruptions. Unrecognized keys or layouts go to tagged MSC. Neither these results nor the finite analysis establish any general Metal fence rule. The table is a research instrument. A runtime solution needs a cheaper proof or cached key, immutable descriptor lifetime and a separate cache identity.

**Negative and corrected.** Re-emitting a library alone changed its hash. llvmlite's shared LLVM context numbered duplicate opaque texture types. [Isolated contexts](direct/raw/owner-compile.log) give repeatable pairs, normalized text identical to the initial variants, and identical whole archived mains for all three.

[Reproduction commands](REPRODUCE.md#direct-translation-of-retained-compute-graphs)
