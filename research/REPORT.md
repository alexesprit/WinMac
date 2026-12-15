# WinMac shader translation on Apple M5 Pro

**Recommendation.** The strongest new result is a [use analysis in the WinMac emitter](#moving-the-proof-to-winmac). On M5 Pro the translated half-to-float operation loses NaN payloads. The prototype retains repairs for raw uses and removes 192 of 208 on MatMul. The resulting archived main is identical to the successful AIR experiment. At 64 × 1536 × 128 the tagged compiler measured **189 µs**, signed selection **1,033 µs** and unmodified WinMac about **3,783 µs** in paired offline comparisons. These are workload numbers. Keep the existing path for unsupported contexts. The [Wave64 work](#2-wave64-vote-scratch) is independent.

[Commands and input provenance](REPRODUCE.md) · [Local recovery](STORAGE.md) · [Wave64 controls](WAVE64.md) · [Stock AIR and MatMul](AIR-MATMUL.md) · [Backend architecture](ARCHITECTURE.md) · [Native evidence](agx/README.md) · [Raw replay index](replay/raw/summary.csv) · [Chronology](PROGRESS.md)

**Evidence labels.** Verified means an executed test or artifact check. Source identifies a code path by inspection. Preliminary means short paired measurements on this device. Hypothesis means a mechanism, generalization or proposal that still needs a test. All times below are **median GPU microseconds**. No game execution or FPS estimate. The post-link bytes of arbitrary game pipelines remain unknown.

**Matrix hardware.** [Eight historical capture tables](MATRIX.md) show three active tiled FP16 products and three vector–matrix operations. The largest shape was 200 × 128 × 128. Ordinary MPP at 4.56 µs beat optimized FP16 at 16.26 µs but changed 17,295/25,600 words. Preserving the intermediate roundings raised MPP to 168.64 µs. For 33 three-column calls, exact SIMD-group products cut 557 µs to 218 µs and a matched direct vector control reached 115 µs. See the [per-size comparisons](replay/raw/matrix-hardware/timing/rates.csv).

**The remaining 16 repairs.** [Checking the producer](RESIDUAL.md) found exact raw agreement for every ordered half pair under plain FP32 add, subtract and multiply on this target. Negating a sum broke the rule. Removing the final 16 corrections after plain additions in AIR saved a further 2.0–4.1% on the tagged path over 68 recorded matrix sizes with 32 serial dispatches per command. Single-dispatch savings were 3.8–5.5%. All 4,450 replay arrays in the study agreed with stock. This is a separate comparison from the 189 µs figure above.

**Specialization cost.** [A single AIR library served four guarded layouts and a dynamic fallback](SPECIALIZATION.md) in offline Gather replays. All 3,200 Metal 4 surface checks matched, including 16 eligible keys deliberately omitted from sparse packs. First exposure to previously unused constants cost a median 103 ms even on archive hits. This is host setup time. Separately, [paired GPU timing](SPECIALIZATION.md#does-specialization-pay-for-itself-on-the-gpu) showed a 2.2% MSC and 2.1% direct median slowdown for late keys against stock, within the observed duplicate drift. A two-byte writer change invalidated all 25 previously matching lookups while preserving all 20 translated native bodies.

**Loop optimization.** A [20-program Apple loop reduction test](LOOP-PANEL.md) found under 0.5% median gain across the tested paths, with mixed signs. The guarded WinMac prefix alone saved 5.75% on the active-row input and won both orders on all 20. A separate internal-value observer checks 2,640 row events. A [native mapping study](ROW-MAP.md) localized the first four words to a grouped read and the fifth to a separate scalar in 8c99. The [disabled expansion control](ROW-MAP.md#transfer-to-20-resolve-programs) saved 1.10% stock and 0.35% with the prefix on active rows. Single-pass timings can change even when the altered loop never runs in the CPU reference.

**Gather replay.** In [a controlled test of descriptor address spaces](PLACEMENT.md), binding the existing immutable heap as device saved 8.7% across eight-dispatch commands using WinMac’s pooled root helper. One-grid results varied. Applying the same change after separating volume writes increased end-to-end time by 21.8% through MSC. Keep this as an experimental variant. On [fresh indirect lists](INDIRECT-PLACEMENT.md), MSC times changed by +0.80% for full and +3.23% for sparse grids. Four active classes in one command cost 10–21% more. The apparent one-class gain also occurred in an identical-program control. Keep the constant binding by default.

**Uniform placement.** In [controlled tests](BANK.md), changing one flat read-only input from constant to device saved 7% at 250 words. On the same indirect argument table the scalar layout improved by 6% and the packed layout regressed. Test the actual bindings before drawing conclusions.

**Bindings and native equivalence.** [Uniform input controls](UNIFORM.md) show that identical archived text can return different results. A single metadata byte selects a different bound buffer. All 25 binding edits passed on two inputs. The [indexed-read study](DEVICE-READS.md) verified 190 index-selector substitutions and 60 group-offset substitutions. A simple scalar grouping rule passed 258 held-out probes. The pinned G17g decoder overruns the next selector in 20 of 32 dependent vector examples. We found the corresponding root pointer descriptor on 84 of 262 archived RT paths. Every AIR path retains the pointer read. Keep the descriptor data with each archive.

**New native evidence.** [Private access and last-use tests](PRESSURE.md) verify a slot field and one-bit difference on the M5 Pro. Device archives show a nonzero private frame in 87/124 Resolve and 7/7 Gather on each frontend. The stress test gives a large cost for excess live values. Changing load order stopped helping on ordinary immutable reads. Narrowing proven 16-bit values is a stronger lead. No blanket rewrite is warranted.

**Resolve and Gather.** [Direct AIR selection](RT-SSA.md) reached strict pipeline reload on all 131 retained programs without writing DXIL. Four-path probes caught and corrected a 2D quad ordering error. [All seven complete Gather programs](FAMILY.md) and [22 complete Resolve programs](RESOLVE-PANEL.md) now run on CPU-checked synthetic bindings. No full scene capture is available. On Resolve, a [guarded WinMac transform](SSA-MASK.md) reproduces all 53 AIR-edited native bodies. In the most expensive retained Resolve program it saved about 12% on disjoint triples and little on shared inputs.

**Classification.** [Intact atomic classifier and indirect Gather](CLASSIFICATION.md) share an R32Uint list with real class offsets. The two routes pass 1,680 final surface checks across fixed and fresh GPU permutations. On four synthetic full grids, sorting by column saved 44–56% and splitting the writes saved 51–69% including GPU classification. Small classes usually regressed. The address relation holds across all 32 registered class variants. The identity of a live resource is unverified.

**Shared writer.** [Seven consumers and one counter set](CLASSIFICATION.md#one-classifier-and-seven-consumers) also execute together. On interleaved lists of 146–148 tiles each, one shared range buffer and one final writer saved 37–45% in a queued run. With the same counts in contiguous rows, the split won only 7 of 12 trials per compiler. Sorting those interleaved lists alone had little effect. No representative class counts or distributions were captured.

**Gather.** The [volume experiments](VOLUME.md) isolate a cost that persists on both backends. The original producer visits a long run of Z positions per sparse XY owner. [Deferring paired stores](INTERVALS.md) and processing adjacent X coordinates in a second encoder changed the result. On a full synthetic short-depth grid, [ten panels across seven intact programs](FAMILY.md) matched MSC on all 400 surface checks and saved a preliminary 11.5–47.8% within each compiler route, including the clear and both dispatches. An early range-by-range consumer often regressed. This needs unique ownership, disjoint bindings, an extra buffer argument, host scheduling and a sparse-work fallback. [Independent probes](FAMILY.md#numerical-model) explain most of the CPU reference error on the separate projection output.

**Verified archive effect, mixed timing.** [Gather loop metadata](VOLUME-LOOP.md) isolates four copies of the same pair of stores after both MSC and direct AIR. Disabling unrolling on the late loop improved eight paired medians on one synthetic fixture by 20–45%. At fixed total writes the result reversed with a different depth distribution. Prefer testing the two-pass writer over applying a general unroll hint.

**Transfer across Resolve.** [The paired experiment](RESOLVE-PANEL.md) exercises 37 selected loops in 22 programs with CPU-checked synthetic inputs. At 32 texture choices and disjoint triples on the later path, combined median reductions were 16.90–17.04% MSC and 16.09–16.27% direct. The local-mask contribution fell below 1 µs in the median when all lanes shared the same triple or bypassed the selected loop. The width contribution persisted. These profiles isolate when each change helps. Actual scene distributions are missing.

**Nested broadcasts.** [Seven earlier Resolve paths](NESTED.md) expose a concrete wrong-output counterexample. Local traversal alone can make the first active lane supply a different light’s values to its neighbors. A separate guard checks every broadcast dependency and rewrites all of them together. On 8,192 lanes, the naive edit changed 5,120 words on the lit-plus fixture. All paired compiler edits agreed exactly. Preliminary median savings of about 10–11% on two varied inputs through both compiler routes fell to within 1% on a shared input.

**Multiple words.** [The ownership experiment](WORDS.md) keeps 64 records and the total work constant. The sum of the longest per-lane traversals in each word predicted changes from 45 to 0 µs when aggregate lane counts did not change. All 412 new timed and unclocked GPU comparisons across both studies matched the corresponding host outputs. Timing was unstable in a third order, with independently calibrated command-buffer durations more than tripling on one input. Treat absolute estimates as preliminary.

**Per-lane width.** A separate [WinMac descriptor analysis](WIDTH.md) eliminates a repeated scalar selection in all 124 retained Resolve programs. One fewer backward distance appears in every pair on both routes. At 32 distinct texture indices, intact Resolve on synthetic bindings measured 131→123 µs for width alone and 131→109 µs with local traversal. At one index width alone saved less than 1 µs. A six-path test reproduces this dependence and a malformed retry control motivated a stronger guard. Index diversity in actual scenes is unknown.

**Lighting extension.** [Direct selection on the retained lighting programs](LIGHT-AIR.md) passed 45 paired replay comparisons. HairOnly full coverage with two-slot voting measured about 568 vs 581–584 µs via MSC. Cleanup alone slowed MSC in this test. The magnitude and mechanism are less compelling than the Wave64 optimization.

**LLVM target.** A [private LLVM 23 build](LLVM-WRITER.md) resolves opaque resource types and creates strict pipelines from 262 retained RT libraries. Five new WinMac graph exports also compile from text and run without MSC. The extra workgroup synchronization inserted by the fork costs about 10% on the large matrix case. Trusting explicit synchronization on admitted inputs recovered 8.6% and 6.5% over the two frequency-weighted runs. This is a recovery within the experimental backend. Source-optimized MSC and the older direct path remain competitive.

**Pass choice.** [A 275-library isolation study](ATTRIBUTES.md) separated loop preparation, late integer folding, pointer types, block names and AIR attributes. Across two Resolve programs the Apple loop reduction pass saved about 1.3% on MSC. In the two-slot lighting replay it cost 4–5% at full coverage despite a smaller body. Matched compiler tests should preserve the block labels or normalize them consistently.

**Direct backend.** [Three complete retained MatMul programs](SSA-AIR.md) now run from symbolic WinMac lowering directly to AIR. With identical source passes the aggregate timing difference from MSC changes sign across run orders. Concrete view and single-owner information is more useful. A guarded specialization reached 16.42 ms vs 21.58 for cleaned direct and 17.58 for Metal on the weighted synthetic profile. See the separate report for guard costs omitted, fallback tests and limits of this finite proof.

**Follow-up.** [The LDS range proof](LDS.md) removes another 48 predicates without changing barriers or resource access. Preliminary 188.67→154.44 µs on the tagged large case. A separate [typed reader variant](READERS.md) with the proof takes about 142 µs. The most specialized bounded pointer, barrier and unroll experiment reached 121.83 µs vs 119.63 direct and 120.29 MSL in one run. See [the shape distribution](SHAPES.md) for the more representative workloads and contracts. A wrong-geometry device control failed as predicted.

**Verified coverage and preliminary timing.** [A source-level implementation](LDS.md#transfer-to-the-winmac-emitter) changes 81 of 770 DXIL outputs, of which 41 have different native bodies. On 68 matrix shapes the proof alone reduced the weighted tagged total from 32.15 to 28.29 ms. Adding the disjoint SRV profile gave 21.91 ms, versus 17.72 for handwritten Metal and 14.88 for the restricted direct heap texture path. These are synthetic sums weighted by 2,592 historical dispatches.

**Guarded replacement.** [A same-run comparison](GUARDED.md) adds the PR 59 guard and kernel. At K1536 via MSC, the source passes measured 146–148 µs and additional AIR specialization 123–125. Guarded Metal with the stock fallback measured 134–135. A forced guard miss took 4,002 with stock and 170 with the improved fallback. Both the 176 numerical and 120 exceptional output arrays passed their respective checks. The translated compiler path remains important outside the specialized grid.

**Runtime format choices.** On the [20-program Resolve panel](VIEW-FORMAT.md), guarded integer formats allowed 856 choices to be removed per backend. All 4,536 tested output planes matched under synthetic bindings. Preliminary median changes vs unedited libraries were −1.52% MSC and −1.78% direct. Just 34/60 and 41/60 program/case pairs improved in both orders. In a [controlled repeat together with the pre-DXIL prefix optimization](VIEW-FORMAT.md#combining-with-the-winmac-prefix-change), the format edit added −1.65% and −2.18% over prefix alone. The two-site cases saved 10.85% and 11.14% together against untouched libraries. There is no live evidence of tag stability or site frequency.

**Early format choice.** A [private compiler prototype](SIGN-KEY.md) matches both arms and checks the view key before choosing the edge. With a fixed synthetic layout, format selection alone measured −1.85% MSC and −2.39% direct in 80 ordered comparisons per backend. The [early vs late comparison](SIGN-KEY.md#where-to-specialize) found no consistent performance advantage for placement. The main obstacle is proving the key against the final table, including late fixups.

**Dispatch-time test.** The [mixed-format host](MIXED.md) used the same Rust key check at encode time. On two intact programs, 32 hits and 96 automatic fallbacks on four live layouts matched the original. All 1,600 texture checks passed. Static main differences failed to predict some of the observed reads. Stability is specific to these isolated fixtures.

**Gather transfer.** [All seven intact programs](GATHER-KEY.md) retained exact outputs in 2,400 surface checks including the partial-key tests. No broadly useful speedup. On 87df direct AIR, selecting both integer views lost time in eight of eight orders, even though its main shrank by 402 bytes. The [root-pointer record](GATHER-KEY.md#resource-attribution) disappears in fully specialized direct programs.

**Word reads.** Replacing bounded R32Uint reads via [the same backing buffer](WORD-READS.md) gave a misleadingly positive pilot. Across 20 programs and two inputs it cost 1.33% MSC and saved 0.53% direct against format-only controls. Retain the typed accesses.

## Experimental design

**Source.** The disposable replay build uses babyjiang7's [PR 56](https://github.com/sahib453/WinMac/pull/56) and [PR 58](https://github.com/sahib453/WinMac/pull/58) lineage, [lighting PR 68](https://github.com/sahib453/WinMac/pull/68) and [multi-light PR 71](https://github.com/sahib453/WinMac/pull/71) through local 8d32b8d. It includes 13609fb and 5164453 and later alternate-input work. [Local instrumentation](replay/scripts/build.py) adds dual library inputs, per-trial samples and serialized archive reloads with fail-on-miss. No bridge, runtime or original replay source was changed. The old VSH2 with the exact PR58 fingerprint was unavailable. The reconstructed baseline from the local MatMul container is 90,564 bytes of rooted DXIL, FNV 428010019af0ee3a. The original fixture expected e78e489732c0cf68. The runner labels this difference.

**Source.** [Ambient SIMD averaging](https://github.com/sahib453/WinMac/pull/194), [BVH scratch reuse](https://github.com/sahib453/WinMac/pull/221), [packed geometry copies](https://github.com/sahib453/WinMac/pull/226) and [aligned buffer clears](https://github.com/sahib453/WinMac/pull/227) cover separate helper kernels and CPU work. [A later check](replay/raw/pr-refresh-2240.tsv) found the merged [PR 193](https://github.com/sahib453/WinMac/pull/193) adds a [frame-generation macro](replay/raw/2240-pr193.patch) to replay. MatMul, ballot and exchange sources match the local revision by blob ID. The main tree still lacked its mask-lighting header. [PR 45](https://github.com/sahib453/WinMac/pull/45) at eaf228a targets nearest-even narrowing. [PR 228](https://github.com/sahib453/WinMac/pull/228) targets encoder boundaries, separate from shader barriers.

**Source.** Earlier [exchange](https://github.com/sahib453/WinMac/pull/62), [ballot reuse](https://github.com/sahib453/WinMac/pull/66), [light-list](https://github.com/sahib453/WinMac/pull/69), sampler and [mixed-precision](https://github.com/sahib453/WinMac/pull/59) experiments address different operations or specialized kernels. [PR 75](https://github.com/sahib453/WinMac/pull/75) handles FP classification, normalization and med3. [PR 95](https://github.com/sahib453/WinMac/pull/95) measures bridge latency and [PR 119](https://github.com/sahib453/WinMac/pull/119) separates mixed encoders. [Strand reuse](https://github.com/sahib453/WinMac/pull/114) and [ambient dispatch](https://github.com/sahib453/WinMac/pull/109) have separate guards. We reused the replay machinery, the prior native RNE implementation from 5ba47ffb, the RT mask study from 174dd03 and the [AGX feasibility bundle](agx/artifacts/study/Report.md). There is no dependency on PR31.

**Verified.** All matrix paths start with the same product bytes, use the same shapes, threadgroups and segment order, and are compared over the complete output including guards. The upstream MatMul runner rotates trial order, warms three times and times one command buffer containing all K segments. The comparison uses CPU-reference fixtures plus a separate differential-only stress set. HairOnly uses the existing resolved-mask comparisons. [The audit](scripts/verify.py) recomputes medians from the raw samples and verifies output equality, reported guards and expected exceptions. Initial runs overlapped LLVM compilation. Later reverse-order checks reduce that confound. Only timestamp counters were exposed through the queried Metal counter sets. The [pressure study](PRESSURE.md) found a static allocation proxy. Dynamic occupancy and cache stalls are unmeasured.

## 1. MatMul isolates a translation cost

**Verified and preliminary.** All six [four-way cases](replay/raw/four/) match CPU bits and each other. Selected medians, 72 samples per path. Input format is M × K × N.

| Shape | A WinMac / MSC | B edited AIR | C hand-authored AIR | D Metal reference |
|---|---:|---:|---:|---:|
| 64 × 128 × 128 | 683.96 | 190.19 | 22.46 | 22.98 |
| 64 × 520 × 128 | 1,444.83 | 392.23 | 43.00 | 43.13 |
| 64 × 1536 × 128 | 3,791.19 | 1,018.58 | 119.62 | 120.00 |
| 128 × 256 × 64 | 656.06 | 177.98 | 23.25 | 23.62 |
| 8 × 32 × 8 | 188.96 | 55.19 | 5.08 | 5.38 |
| 80 × 264 × 72 | 840.90 | 223.27 | 22.12 | 21.88 |
| Archived main bytes | 78,554 | 26,838 | 1,412 | 1,368 |

**Source.** A/B keep WinMac's wave and memory semantics. They bind a descriptor heap at 0, sampler buffer at 1 and root bytes at 2. Root dword 4 indexes 24-byte descriptors after a shift by five. The segment order is right, product, left, params. C/D use left, right, product, params directly. C/D compute 4×4 outputs per lane with half4 vectors, an FP32 FMA and explicit rounding points. They reproduce the reference's odd product, paired sum and half accumulation sequence. Their 16×16 groups cover 64×64 tiles. The aligned replay splits K at 256 and preserves the barrier between segments. C assumes the replay's aligned shape contract and valid bounds. Its manual vector algorithm bypasses the cooperative LDS tile and the emulated register packing.

**Source and verified.** [Lower::narrow16](../crates/winmac-shader/src/emit/lower.rs#L3048) builds integer conversion logic before MSC. The MSC AIR retains 208 arithmetic narrowing chains here. The previous local 5ba47ffb guard uses native fptrunc for known nearest-even modes and reconstructs the sign from the FP32 bits on every result. [The AIR experiment](air/scripts/narrow.py) selects the native bits for every non-NaN, including negative zero and infinities. On NaN it returns the input sign, quiet bit and high payload bits. The original FP32 producer remains. The AIR text edit recognizes one observed form and is a diagnostic. [The isolated Rust variant](msc/scripts/lowering.py) makes the decision at the semantic site with the earlier mode test and fallback, before emitting DXIL.

| Paired K1536 comparison | Guard | Signed NaN selection | Median reduction |
|---|---:|---:|---:|
| [Post-MSC AIR, reversed](replay/raw/reverse/) | 1160.21 | 1018.35 | 12.2% |
| [WinMac DXIL, 72 samples](replay/raw/dxsign/) | 1171.02 | 1026.88 | 12.3% |
| [WinMac DXIL, reversed, 84 samples](replay/raw/dxsignBack/) | 1165.88 | 1034.69 | 11.3% |

**Preliminary.** The stock-to-B change includes the much larger gain from earlier native narrowing work. The incremental result is the comparison against the guard. At K520 the DXIL variant took 398.44 vs 449.62. In a [paired run](replay/raw/dxsignAIR/) at K1536 the DXIL selection took 1034.60 vs 1015.75 for the AIR selection. Their archived bodies differ. DXIL is the maintainable place to try this change because rounding mode is known there and the second container rewrite disappears.

**Verified negatives.** Ten targeted Rust tests passed. Five matrices with exceptional half encodings match the baseline with both paths, but even a knowingly incomplete conversion passes this matrix check. In [1,048,576 direct conversion tests](air/raw/edge.csv), bare fptrunc produced **11,176 wrong words**. For 0x7fc02000 the expected 0x7e01 became 0x7e00. Guard, signed selection and an unordered FP compare produced zero errors here. The unordered compare did not give a consistent timing gain. The optional upstream half4 shortcut has a separate one-element error at K1536 (0.001953125) and differences on random exceptional inputs. D above is the reference kernel. Edge cases use an initial-value sentinel in the expected slot. Their aggregate failure is intentional. Check full buffers and guards.

**Limit.** The eligibility proof is local to this compiler and target assumption. Require nearest-even conversion with signed zero, half subnormal, overflow and NaN tests on each target. Keep existing behavior for unknown and non-nearest modes. FP contraction, different optimizer flags and other producer contexts still need differential coverage. The manually written vector kernel is an upper-bound experiment for this matrix layout only.

### Controlling for heap and texture overhead

**Verified and preliminary.** Each pair uses the same vector algorithm and all five ordinary shapes matched. The K1536 numbers come from separate paired runs, so compare across each row.

| Change | Control | Variant | Result |
|---|---:|---:|---|
| [Direct buffers → addresses in PR58 heap](replay/raw/abi/) | 119.96 | 122.00 | Small cost here |
| [Heap addresses → RGBA16Float texture views](replay/raw/view/) | 121.50 | 135.25 | Includes the view conversion |
| [Fence every vector texture read](replay/raw/viewf/) | 135.65 | 842.96 | Large penalty |
| [Fence eight inputs in loop](replay/raw/view-inputs/) | 136.21 | 836.13 | Reproduces most of it |
| [Fence four product reads](replay/raw/view-product/) | 136.77 | 145.38 | Much smaller |
| [Two input fences before loop](replay/raw/view-before/) | 137.25 | 135.85 | Within noise |
| [B with eight input fences → removed](replay/raw/fenceread/) | 1017.98 | 992.71 | Small improvement |
| [B with 12 fences → removed](replay/raw/fenceall/) | 1018.27 | 988.29 | Still far from C |

**Source.** B processes 64 K values per cooperative outer loop using threadgroup memory. C processes four. That multiplies the dynamic exposure to a per-read fence by 16 for a full segment. Both use eight static reads in the input loop. In B there are bounds, format checks and LDS exchanges. In C all lanes use the aligned vector layout. Heap indexing alone cannot explain the large gap in these controls.

**Hypothesis.** Read-only, non-aliasing texture views with a known layout may be eligible for an earlier resource classification change. The disjoint allocations in this experiment satisfy a much stronger contract than an arbitrary bound UAV. Never strip texture fences based only on a syntactic absence of writes through one handle. Test aliases, inter-dispatch writes and ordering first.

## 2. Wave64 vote scratch

**Follow-up.** [Reuse both halves of an identical ballot in the same block](VOTES.md). This earlier emitter change saved roughly another 4% on two-slot HairOnly and passed independent CPU checks on changing masks. In the paired archive screen it changed 30 native mains. It keeps all AIR barriers. The existing fast-first switch removed more barriers but regressed this workload.

**Source.** The HairOnly baseline already has 463 barrier and 197 ballot calls in DXIL. The same counts survive in AIR. [lockstep_stay](../crates/winmac-shader/src/emit/lower/exchange.rs#L685) exchanges conditions between host SIMD-groups through threadgroup scratch. [The prototype](air/scripts/scratch.py) identifies a private store, rendezvous, two reads and a trailing rendezvous. It walks control flow from each read to the next possible scratch write before another retained barrier. Sites connected by such an edge receive different storage. A loop that can reach itself keeps its trailing barrier. It recognizes one emitted shape and requires the original convergence guarantees.

**Verified.** 145 sites and 175 possible next-write edges used four scratch slots and retained one trailing self-edge barrier. AIR barriers fell from 463 to 319. A narrow native signature fell from 459 to 316 candidates. The archived main changed from 151,514 to 150,382 bytes. Static counts do not measure executed barriers. In the six reversed cases the resolved images matched the original bytes.

| Synthetic input | Stock | Colored | Change |
|---|---:|---:|---:|
| Full | 635.88 | 601.54 | −5.4% |
| Center | 93.90 | 91.90 | −2.1% |
| Scattered | 79.25 | 75.00 | −5.4% |
| Two lights, four planes | 138.60 | 132.27 | −4.6% |
| Corner | 43.85 | 42.29 | −3.6% |
| Edge | 47.00 | 45.50 | −3.2% |

**Preliminary.** The [160-sample forward](replay/raw/scratch-color/) and [320-sample reverse](replay/raw/scratch-back/) runs agree in direction. [Storage alone](replay/raw/scratch-storage/), [one slot](replay/raw/scratch-single/) and [one allocation per site](replay/raw/scratch-unique/) do not reliably reproduce the gain. The [storage control](replay/raw/scratch-control/) also isolates barrier removal. **Hypothesis.** A small interference graph in WinMac could reuse the allocation across proven exchange regions. It must prove that the trailing rendezvous has no other memory-order or execution obligation, preserve convergent entry and handle every loop backedge. Image equality alone cannot exclude a race.

### Moving the proof into WinMac

**Verified.** [The isolated emitter](msc/scripts/vote.py) records private vote sites in lockstep_stay. [The pass](msc/src/vote.rs) checks the store, two group barriers and intervening reads, tracks first possible conflicts through branches and backedges, and partitions slots within the remaining LDS budget. Any conflict that still uses the same slot retains its trailing barrier. All 65,536 directed graphs of four sites were checked at budgets 1–4 for this assignment invariant. It says nothing about unmodeled memory effects. With the pass disabled the regenerated HairOnly and NoHair DXIL match the originals. NoHair does not change when enabled.

| Slot cap | Trailing barriers removed | Static threadgroup bytes | Archived main bytes | Full stock → candidate | Two-light stock → candidate |
|---|---:|---:|---:|---:|---:|
| 1 | 31 | 1520 | 151618 | 634.02 → 639.52 | 137.42 → 139.69 |
| 2 | 114 | 1520 | 151438 | 632.42 → 583.13 | 138.50 → 127.79 |
| 3 | 143 | 1536 | 150334 | 631.42 → 599.88 | 138.06 → 131.33 |
| 4 | 144 | 1536 | 150354 | 633.35 → 598.23 | 137.00 → 129.81 |

**Preliminary.** Two slots lead the [144-trial comparison](replay/raw/dx-votes.log). A scattered loss in that run reversed on [280 trials](replay/raw/vote-back/) to 79.08 → 74.75. Full and two-light checks reproduced at 630.88 → 583.02 and 137.54 → 127.38. In [direct competition](replay/raw/vote-cap/) two slots beat four on full (582.44 vs 595.63) and multi (127.38 vs 130.25), with little difference on center and scattered. All corresponding output files match. A one-slot result removes barriers yet loses time. The four-slot AIR control used 1,536 bytes vs 2,672 for unique arrays. [HairOnly allocations](replay/raw/threadgroup.csv) and [DXIL cap allocations](replay/raw/dx-tg.csv) are strict pipeline queries. The [matrix states](replay/raw/matrix-tg.csv) separately confirm 16 KiB for translated code and zero static threadgroup bytes in the direct controls.

**Verified and preliminary.** The exact PR71 HairOnly VSH2 was recovered by SHA-256. [The upstream example](replay/scripts/pr71.py) reproduced the retained original DXIL byte for byte. Applying the same four-slot AIR procedure to uniform, ballot, lighting and multi yielded identical images in all 16 initial pairs, also matching the saved stock images. On top of the lighting variant the reversed two-light test was 124.56 → 116.23. On top of PR71 sampler reuse the same change was marginal at 119.75 → 119.00, while full coverage went from 552.88 → 524.00. The [combined comparison](replay/raw/combo-stack/) came to 632.81 → 523.52 full and 137.65 → 116.81 two-light. Much of that aggregate benefit belongs to the upstream changes.

**Verified and preliminary.** [Further Wave64 tests](WAVE64.md) exercise the interference proof in loops, branches and partial waves. Two slots still save about 6% on full HairOnly with one elected writer per SIMD group. Loading only the partner word regresses that workload. Synthetic programs also exposed incorrect VCC decisions in the ordinary lane-local branch form. The existing one-wave plan resolves those tests. The captured sites inspected do not establish a corresponding title defect.

## 3. AIR round trip, converter and backend

**Verified.** Extract the wrapped bitcode from one MSC-produced compute entry. Preserve unrelated metadata and the resource ABI. Reassemble typed LLVM with llvmlite 0.43 or Apple's metal-opt, restore the 20-byte wrapper and 16-byte padding, update section sizes, MDSZ, HASH over the wrapped section, UUID and trailing reflection offset when present. Load through Metal, save the descriptor to an archive and reopen it with strict lookup. A controlled high-word scale edit changed UINT_MAX output from 0x4f800000 to the predicted 0x4f000080. The archived main changed at four zero-based byte offsets, 151, 157, 163 and 169. Identity reserialization produced identical archived mains on all seven controls below.

**Limits.** This writer assumes a single wrapped entry, leaves existing reflection and entry signatures intact and checks the original hash. No general reflection regeneration or arbitrary multi-function editing. The Homebrew LLVM 23.1.7 opaque rewrite caused an XPC interruption during archive creation. Its root cause remains unresolved. Apple's typed cleanup passes were accepted but their size changes did not translate to a consistent speedup. HairOnly's library shrank from 228,232 to 185,384 bytes, its main from 151,514 to 151,378, and paired times stayed within roughly 2% in that experiment. MatMul's main grew slightly. See [stage table](msc/raw/stages.csv).

| Entry | Rooted DXIL bytes | MTLB bytes | Main bytes | Main after cleanup | Text relocations |
|---|---:|---:|---:|---:|---:|
| Unsigned probe | 2,588 | 4,772 | 186 | — | 0 |
| MatMul | 90,564 | 67,028 | 78,554 | 78,658 | 0 |
| HairOnly | 281,460 | 228,232 | 151,514 | 151,378 | 13 |
| Gather 776d | 71,864 | 77,840 | 48,042 | 48,290 | 3 |
| Gather 87df | 108,024 | 96,836 | 54,922 | 55,282 | 3 |
| Gather 8bbc | 71,856 | 77,840 | 48,030 | 48,278 | 3 |
| Resolve 9a6e | 519,228 | 415,888 | 288,446 | 289,016 | 1 |

**Verified and source.** For unsigned-to-float, [WinMac](../crates/winmac-shader/src/emit/lower.rs#L7509) decomposes the input into two exact 16-bit pieces for WARP. MSC preserves the arithmetic. [Folded AIR](air/scripts/fold.py), a [WinMac SSA to AIR probe](direct/src/main.rs) and handwritten MSL all matched the independent CPU reference. The four archived mains were 186 / 122 / 84 / 166 bytes. The reversed streaming medians were 17.69 / 17.83 / 17.58 / 19.59 µs, with 16 dispatches per measurement. This is a useful control for semantic equivalence. There is no demonstrated speedup from that fold.

**Verified.** The [experimental LLVM AIR backend](https://github.com/imperatormk/llvm-project/tree/metal-target-poc) emitted loadable libraries for the conversion and the independent vector algorithm. The latter matched the three tested CPU shapes. Its main was 1,378 bytes vs 1,412 via the separate typed writer. Nested heap and texture recovery exposed failures. [Architecture and limitations](ARCHITECTURE.md) explains the distinction between the small translated slice and the manually generated AIR control.

### Reach of the two changes

**Verified.** [The scan](msc/scripts/census.py) uses the earlier local activity trace's 744 distinct active compute inputs, all 131 historical RT entries and the MatMul anchor, 770 distinct total. The same translation options as the replay emitter were used throughout. Live casts are counted after liveness analysis. Vote sites and trailing barriers removed are counted before dead-code elimination. WinMac can emit several candidate forms. [Exact bitcode matching](msc/scripts/recover.py) identified the selected module for 340 ambiguous rows and [one timeout retry](msc/scripts/retry.py) completed the set. These are conditional opportunities under these options. No per-frame gain is inferred from a static count. [Joined data](msc/raw/joined.csv).

| Set | Number | With eligible RNE casts | Live casts | With vote sites | Sites | Trailing barriers removed at cap 2 |
|---|---:|---:|---:|---:|---:|---:|
| Earlier active compute | 744 | 199 | 2,345 | 34 | 2,643 | 1,872 |
| Resolve | 124 | 89 | 463 | 0 | 0 | 0 |
| Gather | 7 | 0 | 0 | 0 | 0 | 0 |
| Distinct union with MatMul | 770 | 217 | 2,606 | 34 | 2,643 | 1,872 |

**Verified, compilation only.** The [11-input panel](msc/raw/panel.csv) rebuilt 34 rooted variants. For two negative controls, all four forms returned byte-identical DXIL. There were 28 strict pipeline hits after deduplicating those controls. Every DXIL barrier count equaled the corresponding AIR count. Four active inputs had both changes. On 0a5d the combined form kept all 196 new FP16 casts, reduced barriers from 158 to 141 and changed main size from 114,792 to 66,050 bytes. On 4653 Resolve the baseline already had 18 AIR fptrunc operations and no such DXIL casts. The RNE variant added 45 at both stages. Its main changed from 272,448 to 256,468 bytes. The highest-profile 9a6e control was unchanged. These are promising targets for a future resource capture. Correctness and timings for these additional shaders remain unverified.

## 4. Native evidence and its limits

**Verified.** The [native report](agx/README.md) lists the 115 controlled programs, 66 execution-tested substitutions and selected byte positions for floating point, integer, SIMD, memory, predicates and barriers. The [template scanner](agx/scripts/regions.py) deliberately leaves unresolved regions alone. For shader 5567 it finds 1,044 candidate threadgroup rendezvous signatures against 1,016 AIR barrier calls. An exact mapping cannot be assumed even where a signature is predictive on the controls. There is no validated general branch, register-allocation or issue-slot decoder here.

**Verified.** Beyond the first 123 offline target pairs, the [expanded native comparison](OFFLINE-ARCHIVES.md) covers both frontends on 131 programs plus three controls, reusing four earlier results. All 265 G17g/G17S text pairs matched. The local device archive matched offline for 74/131 MSC originals and 130/131 direct builds. The difference in agreement has no established performance implication. Every one of 1,556 paired sampler relocations agreed on symbol, type and eight bytes at the site. The 9a6e difference persisted after restoring the required shape omitted in exported scripts.

**Verified limitation.** Multiple strict hits on one retained function can still execute the first loaded synthetic body. A separate process per archive restored all intended outputs. Seven unmodified Resolve archives and five synthetic inputs passed all 35 fresh-process checks. Avoid timing attribution for these same-key variants. **Unverified.** No exact driver-linked image was read back. Archived main lengths include padding and say little about execution frequency.

## 5. Ray-tracing-related workloads

**Source.** The retained stock profile under the primary checkout's bench-logs/rt-profile-stock-20261214-125816 spans approximately 531 frames. Its isolated encoders inflate dispatch costs and can change overlap. The family table ranks 124 Resolve hashes at 11.7073 ms per frame and seven Gather hashes at 4.9072. These historical measurements select workloads only. They cannot be added to predict a new frame time.

**Verified.** The three Gather anchors retain 39–40 sample calls and 22–27 first-lane operations from DXIL into AIR. Resolve 9a6e retains 144 samples, 17 first-lane operations, 14 wave ORs and three ballots. Apple cleanup grew each archived main slightly. No complete scene bindings were available. Subsequent tests use validated synthetic bindings. The local temporal resolve34 experiment covers a different shader.

**Verified and preliminary.** The [extended mask study](rt/scripts/adaptive.py) uses 32,768 lanes, eight masks each, nine distributions, two lookup layouts and 12 rotated samples with three dispatches each. All outputs matched the wave-union loop. One tested rule stays wave-uniform and selects lane-local traversal when the union population exceeds twice the largest per-lane population. [All medians](rt/raw/medians.csv).

| Scattered table case | Union | Per lane | Ratio rule |
|---|---:|---:|---:|
| Up to two random bits | 138.17 | 38.21 | 38.19 |
| Shared dense | 142.61 | 134.07 | 136.24 |
| Independent dense | 217.83 | 211.11 | 207.83 |
| Sparse and dense groups | 190.66 | 106.31 | 132.88 |

**Hypothesis.** Lane-local traversal deserves investigation only if the loop body is independent across lanes, preserves per-lane ordering and has no derivative, collective, uniform-index or shared side-effect dependency. The adaptive heuristic often loses to always-lane traversal and has no universal advantage. For Gather, seek representative classification inputs and texture locality evidence. The two current generic changes do not hit its seven programs.

**Follow-up, verified.** [A 400-instruction section of Gather](GATHER.md) now runs on the M5 Pro with five actual 3D sample operations and synthetic inputs. Ordered floating comparison with zero preserved device bits but provided little benefit. Removing exponent checks gave a shorter, incorrect native program. An independent [all-binary32 sweep](GATHER.md#binary32-coverage) verified the predicate and five FP32→half→FP32 implementations on this toolchain. The earlier lack of full capture bindings still applies.

## Full native-program controls

**Verified.** The [straight-line prototype](ARCHITECTURE.md#end-to-end-compute-slice) now accepts ten complete synthetic compute programs, including group indexing, descriptor loads, x4 buffer addressing and storage. Against actual WinMac DXIL → MSC, all ten matched bit for bit across 1,048,576 words each. See [controls](direct/raw/gfx/), [rounding](direct/raw/exceptional/) and [commands](REPRODUCE.md#full-synthetic-gfx10-programs). The packed and round-toward-zero programs used the fallback. Under the same valid descriptors, both rooted and CBV variants of the unsigned fixture yielded a 186-byte archived main. Dynamic direct AIR matched the 122-byte earlier folded main. These streaming tests do not establish a throughput gain.

**Verified, local toolchain only.** DXIL legacy widening and direct fpext canonicalized all 2,046 half NaNs to positive 0x7fc00000. The other 63,490 encodings matched exact IEEE expansion. The host cast differed on 32,720 output words including repeats. Removing all NaN fixups before an immediate widen matched stock on the full rounding corpus. Storing raw components broke 5,609 words in both the shared-value and independent-value controls, all on raw components. This motivates a use-by-use check before skipping a fixup. It gives no general permission to replace narrowings.

## Observable FP16 payloads

**Verified.** [AIR use analysis](air/scripts/demand.py) matches the complete signed NaN repair and native conversion of the same f32 value. The simple condition requires that every path through truncation and bitcast end in the measured widening intrinsic. The expanded rule follows whole 16-bit slices through disjoint packing, mask kills, selects, aligned shifts and loop phis. Partial overlap and unknown consumers retain the repair. It handles NaNs by distinguishing the places their bits can escape. It leaves the FP32 operations, rounding points and final raw half stores intact.

| M64 N128 | K520 µs | K1536 µs | Repairs kept | Archived main bytes |
|---|---:|---:|---:|---:|
| Signed WinMac | 397.00 | 1031.73 | 208 | 26826 |
| Widening only | 91.81 | 224.88 | 38 | 13814 |
| Packed flow | 77.63 | 188.88 | 16 | 11962 |

**Preliminary GPU timing.** The [first pair](replay/raw/immediate.log) used 64 samples, [the second](replay/raw/packed2.log) 72 with the middle case retimed at 92.38 and 225.46. The [reverse comparison](replay/raw/packedCurrent.log) measured 188.77 vs 3783.13 µs for packed vs reconstructed stock at K1536. Direct vector AIR was 119.5 µs there. Generalization beyond these data and device is open.

**Verified.** All six shapes matched CPU bits, five exceptional inputs matched stock bits with guards, three GFX10 controls matched stock and the CPU model. The 16 remaining repairs protect values reaching raw output. See [reproduction](REPRODUCE.md#eliminate-corrections-with-no-observable-raw-bits). **Unverified.** Other Apple devices, target families, compilation contexts and versions may preserve payloads or fold away conversions. This is an opt-in research result on the local toolchain.

## Moving the proof to WinMac

**Verified.** [The isolated pass](msc/src/demand.rs) tags native nearest-even repairs at construction. It examines all live users before serialization, with inactive modes, unknown operations and raw effects left on the prior path. Whole-half NaN alternatives may traverse a mask that preserves them, a disjoint OR/XOR, selects and phis or disappear on a complete overwrite. It accepts the measured `dx.op.legacyF16ToF32` opcode 131 as the terminal consumer. The tag only applies in known RNE mode on the local signed branch. With the option off the generated MatMul DXIL matched dselect exactly.

| Stage | Signed compiler | Tagged compiler |
|---|---:|---:|
| Rooted DXIL bytes | 55144 | 45876 |
| MSC library bytes | 35364 | 25812 |
| Signed corrections | 208 | 16 |
| Archived main bytes | 26826 | 11962 |
| K520 µs | 397.27 | 77.63 |
| K1536 µs | 1032.92 | 189.13 |

**Verified and preliminary.** The [archived main](msc/raw/demand-agx.log) matches the AIR rewrite from signed narrowing (packed2) byte for byte. The stock-exact path from original MSC differs after the loop. [Numerical](replay/raw/demand.log) and [exceptional](replay/raw/demandEdge.log) cases matched stock under the same rules as above. [Reverse](replay/raw/demandRev.log) gave 190.33 µs for edited AIR and 190.17 for the emitter at K1536. This provides a practical upstream location without patching a shader or modifying the working compiler.

**Verified.** For one complete GFX10 narrow-then-widen shader, every one of the 2³² FP32 patterns matched a CPU RNE conversion with explicit canonical NaN, on stock, the tagged compiler and unguarded direct AIR. [512 chunks per variant](msc/raw/float-scan.csv) include the 16,777,214 FP32 NaN patterns and all signed zeros, infinities and halfway values. This test says nothing about keeping a raw NaN unchanged. Additional [synthetic compositions](msc/raw/composed-gpu.log) exercised eight independent arithmetic, packing and payload-bit programs, 1,048,576 output words each, all exact versus translated stock. **Preliminary.** A 12-step serial packed FMA chain measured 364 → 75 → 30 µs for stock → signed → tagged. A 31-step mixed chain measured 515 → 119 → 36. Short programs were noisy even when code hashes were identical.

**Verified static evidence.** The [coverage scan](msc/raw/demand-summary.txt) checked the actual bitcode returned after translation retries. Of 770 compute inputs, 217 had a live native conversion. The rule removed 1,261 of 2,606 repairs on 155 inputs. Of 744 active inputs, 143 were affected. Of 124 Resolve variants, 67 were affected with 383 removable sites. Gather had none among seven inputs. [Ten pairs](msc/raw/demand-panel.csv) reached strict archive hits. Five Resolve and three active examples had different native bodies at unchanged threadgroup memory. Two controls had identical bodies. These numbers establish reach only.

**Limitations.** No title-wide speedup, cross-device widening contract or exact console behavior follows. Keep the feature gated and run the [same probes](REPRODUCE.md#tagged-winmac-pass-and-cross-program-checks) on each compiler/device combination. The proof is relative to the translated reference and a measured widening boundary. Native conversions can move or combine. Preserve the original lowering as the fallback.

## Wave32 participation

**Verified.** [Wave32 study](WAVE32.md). All 29 upstream DPP and swizzle probes passed. Ten added first-lane programs failed on all 62 active values despite ten passing EXEC controls. Three of five dynamic programs failed. Explicit definition-site participation and indexed reads repaired the synthetic cases, with no demonstrated speedup. The 126 guarded reads remaining across 14 active shaders after static screening all occur in nested image/sampler selection loops rejected by the existing single-block proof. The panel includes four Resolve variants. The [operand experiments](agx/README.md#follow-up-on-operands-and-arithmetic-framing) also show the limits of inferring active lanes from source-level control flow.

## Nested texture selection

**Verified.** [Guard the sample and remove the proven inner image loop](TEXTURES.md). The isolated WinMac pass and independent AIR edits converge on identical archived main bodies on three buffer-fed GFX10 programs. An independent audit recomputes the expected texels. **Preliminary.** Paired medians for fully random image and sampler selection were 0.58 and 0.59 of baseline in two run orders. Uniform keys show little gain. Removing just the loop regressed the random case. The control-dependent fetch matters. The compiler found 114 provable sites in 14 captured programs, including four Resolve variants. Twelve sites failed the use check. Captured performance and output equivalence remain unverified.

## Next decisions

1. Exercise the known-RNE DXIL path on additional raw stores and producers, with signed zero, exceptional data and mode changes. Keep it opt-in while the full arithmetic and device contract is unresolved.
2. Validate two-slot vote interference on another independently replayable shader and divergent loop shapes. Preserve trailing barriers on collisions and arbitrary unsupported forms. Measure each application against any existing upstream reuse.
3. Acquire offline resource-complete Resolve and Gather fixtures through a separately authorized capture effort. For texture selection prioritize 3a65 or d013. For conversion use 4653. Keep the current DXIL/MSC path as reference.
4. Use the AIR and AGX tools for diagnosis. A full backend remains lower priority until a matched lowering and ABI show a reproducible advantage.

### Follow-up on loop and memory cost

**Verified.** [WinMac can pass loop controls through MSC](DXIL-LOOPS.md). All 28 Gather outputs match the archived mains from corresponding AIR edits. The matrix selector works in the live emission plan, without disassembly. It changed one of 770 returned programs. **Preliminary.** The two-way hint saved around 9% before the LDS proof, falling to about 1–2% after it. On four recorded sizes with separate resources and the proof it saved roughly 0.1 ms summed across 480 synthetic dispatches.

**Verified outputs, preliminary timings.** [Barrier and loop study](SYNC.md) isolates two additional costs on the same MatMul. A two-way inner unroll hint after the generic half pass reduced the K1536 comparison from 188.60 to 172.04 µs. On disjoint views, narrowing both broad barriers plus that hint reached 166.50 µs. The conditional combination reached 140.38 µs, compared with 119.23 direct AIR and 119.42 Metal. See [native displacement tests](agx/README.md#threadgroup-constant-addressing) for 146 more verified edits in synthetic archives.

### Follow-up on mask traversal

**Verified.** [Profile-wide traversal](TRAVERSAL.md) identifies 85 structurally eligible loops in 53 of 124 Resolve hashes, zero in seven Gather hashes. All 106 edited PSOs passed strict archive lookup. A control without a per-lane ownership predicate silently corrupts 901,120 words. **Preliminary.** Traversing lane-local masks on synthetic inputs can save over 75% on sparse, scattered bits and lose on dense inputs. The profile lacks the input data and reconvergence evidence to enable a generic pass.

**Verified.** [Extracted Resolve arithmetic](SLICE.md) ran with bounded synthetic inputs. The 21-block loop passed 1,632 bit-exact GPU comparisons, with independent host traversal within 6.55 × 10⁻⁶ scaled absolute error. The same capped AIR rule passed strict lookup on all 53 eligible full shaders, without dispatch. **Preliminary.** Two scattered bits took 546 / 539 µs before and 136 / 135 µs after on the long-count fixture. Under the less conservative rule the same 14-bit masks improved by 34% on short inner work and regressed by 32–35% on long inner work. Measure distributions of both masks and body costs before gating a runtime experiment.

**Verified.** [Whole-program traversal](WHOLE-MASK.md) and its [pre-serialization implementation](SSA-MASK.md) compare 9a6e with actual output changes driven by synthetic mask records. The original, local and compact versions pass both ordinary and instrumented tests with partial ownership. The gain correlates with the union size minus the busiest lane’s count. **Preliminary.** Two submission orders on the complete program gave 118.70 / 118.00 → 103.16 / 104.38 µs via MSC and 120.90 / 120.01 → 105.28 / 106.52 via direct AIR on disjoint triples. With a 24-bit outlier the saving fell to about 2 µs. The ownership predicate and stable-input assumptions remain essential.

### Follow-up on native attribution

**Verified.** [Destination and mip fields](IMAGE.md) were checked by 194 full-text donor substitutions. A further 41 tests, including a repeat control, verified a packed seven-bit selector for argument-buffer stores. In 90 cases changing only the constant program changed where the texture write landed. The [stronger audit](agx/raw/image/text-pairs.csv) still finds matching text and relocations in all 411 equal-main pairs from the LDS and widening panels.

**Verified.** [Full MatMul FMA attribution](NATIVE-FMA.md) maps all 64 narrowed FP32 FMAs to distinct addend-sign bits in the optimized archive main. Six sign subsets recover the K pair and repeating 4 × 4 output coordinate for each. All 125 whole replay checks matched predictions, including intentionally changed controls and the second K segment. In a normal-input counterexample, shortening the arithmetic to a half FMA changes 3076 to 3074. [Additional synthetic conversion controls](agx/README.md#conversions-and-packed-arithmetic) isolate sign, component, high/low and rounding fields.

**Verified.** Extending the markers to decoded RDNA2 sign fields preserved exact correspondence through DXIL, MSC and AIR on 73 variants and another 60 replays. [A new displacement decoder](BRANCHES.md) found all 100 loop targets on 41 bounded test kernels. It resolves the size changes in the 128-copy MatMul after unrolling. The innermost backward span shrank from 65,894 to 18,226 to 3,232 bytes across stock, signed and use-optimized builds. The narrower barrier edits only changed the surrounding loop span. This localizes the changes without attributing a cycle count to the bytes.

### Follow-up on actual matrix dimensions

**Verified.** [All 68 recorded shapes](SHAPES.md) ran across three different group and resource contracts, including R16 with N=3. Direct AIR can consume the same indirect heap and perform actual texture reads and writes. The complete dimension sweeps checked 1,958,500 half outputs against CPU and translated stock. **Preliminary.** Weighting by 2,592 recorded dispatch counts across 24 samples gives serial totals of 345–353 ms for current WinMac, 107–110 for earlier signed narrowing, 32–33 for the use analysis in either compiler stage, 14.6–14.7 for specialized direct AIR using the original texture handles and 17.6–17.9 for the earlier handwritten Metal. These are synthetic totals. No game timing or forecast follows.

### Follow-up on typed resource reads

**Verified.** An [experimental WinMac reader proof](READERS.md) preserves C as a UAV while requesting SRVs for the two read-only descriptors. On the three-column shader MSC drops 56 of 72 input/output texture fences. Its archive exactly matches the controlled AIR deletion. [Binding tests](replay/raw/shapes/guard/decisions.csv) covered positive decisions, fallback, true overlaps and 297 invalid CPU records. **Preliminary.** On top of the half-use result the R16 M53 median falls from 14.92/14.80 to 10.04/10.01 µs. Prioritize trusted resource qualification over unconditional removal of memory dependencies. The initial proof reaches 13 of 770 inputs in the compute panel, no Resolve or Gather.

**Verified negative.** [Resolve widening](WIDEN.md) removes 4,314 repeated conversions without changing any of the 124 M5 archive mains. A separate isolated Resolve loop agrees across all five builds.

**Verified on synthetic inputs.** [Complete Gather programs](WHOLE-GATHER.md) 776d and 8bbc now run with generated resources. Original, early-CSE and direct builds agree across ten textures on the first two fixtures. No full-capture inputs or consistent speed advantage.

**Verified numerical result.** [Four further Gather profiles](EXP.md) match exactly among the three GPU builds on both programs. The host diverges in one texture. An independently measured exp2 table at three sites reduces significant host discrepancies from 30,679 to one. Neither dropping fast flags nor changing to the precise MSL intrinsic changed the standalone device outputs.

**Verified.** A [second unary detector and sign study](MODIFIERS.md) recognized 1,681 of 1,691 differential sites in 39 separately held hashes. Independent changes to one AIR call can affect up to six selector positions. Identical call operands can also share one. In 372 synthetic archive executions, signed operands and absolute values reproduced whole donor outputs. No dynamic benefit is established by this mapping.

### Follow-up on live ranges and loop structure

**Verified.** [SSA liveness and Resolve selector probes](SELECTORS.md) found a repeated four-column lookup. Apple generated identical main bytes for a bounded selection loop plus fallback and for explicit seven-step peeling. A third-step early exit with other prefix steps predicated reproduced the original GPU outputs in new held-out cases, including the default tail. **Preliminary.** On a synthetic 21-block region, median reductions for new uneven counts were 16.6% on union masks and 24.8% on per-lane traversal. Fixed count five showed regressions up to 3.7% on the primary masks. These are local effects with unknown real count distributions.

**Verified.** [Full-program controls](COEFFICIENTS.md) traced the lookup to WinMac SSA. Moving just the count load gives identical MSC native bytes. Two exercised sites have different default rows and exit predicates. A retained completion bit fixed the equality failure in five boundary cases for the middle split. All 624 pipeline comparisons on the simultaneous fixture matched the CPU. **Preliminary.** With the earlier ownership optimization in place, specializing both loops reduced the uneven full-program time from 179.02 to 171.58 µs MSC and 174.02 to 167.21 µs direct. The marginal benefit was small for the single-site spread case.

**Verified.** The [conditional WinMac pass](PREFIX.md) now recognizes all 187 coefficient loops in 58 Resolve programs. All 116 modified pipelines reload through their strict archives. All 73 untouched programs reproduce both SSA and DXIL. The median main grows by about 1 KB on each path. **Preliminary.** The intact uneven-count case often improves by 7–9% on stock and about 4–5% after ownership. A separate timing interval reversed the stock MSC result. A duplicate-library control reproduced the improvement. The results favor testing the compiler change on additional measured inputs. They do not establish which counts occur in play.

**Verified on additional programs.** The [20-program transfer](PREFIX-PANEL.md) passed 1,760 GPU comparisons. A separate interpreter trace verified 16,608 actual outgoing values from 26 reached loops. **Preliminary.** With two exercised sites across ten other Resolve programs, the paired median changes were −9.22% MSC and −8.94% direct on uneven counts. After normalizing against each program's own disabled run they were −8.32% and −7.23%. On the one-iteration case the corresponding changes were under half a percent. This warrants a count-sensitive policy experiment once representative distributions are available.

**Verified internal results.** [Separate device observers](EXIT-VALUES.md) address a blind spot in final surface checks. Some coefficient results are later overwritten or multiplied by zero. All four variants returned the expected 12,000 exact internal words at 71 sites, including 45 newly reached loops. Another 480 intact comparisons passed on the new fixtures. The observed builds have extra live values and were never timed. The inputs are synthetic and cover only selected paths.

**Verified width effect.** [Narrow spill controls](SUBWORD.md) explain all 14 prior missed ushort probes. The high and low halves of a volatile 32-bit load both fit in 16 bits, yet 248 live values use 512 and zero private bytes respectively. Upper-half shifts are present before the barrier in AIR. On both representations, exchanging native slots changes all 64 lane hashes as predicted. Single narrow matches include false positives in zero-frame WinMac objects. No paired narrow context transfers to the 1,905 distinct retained bodies.

**Verified replay, preliminary timing.** [Upper-half AIR controls](UPPER.md) showed that extracting the second i16 lane of an existing i32 load can produce the same native main as a narrow read. On large immutable synthetic cases the change saved about 2.7–4.9%, with no spill reduction. A paired control repeated modest gains of about 0.8–0.9% on the sole-use edits in two intact MSC Resolve programs. The effect was absent on direct AIR. Gather direct regressed in every order. The 265-function census and the mixed workload results argue against an automatic policy.
**Verified controls, preliminary timing.** [169 substitutions](RESOURCE-BASE.md) distinguish the resource binding in metadata from the position selected by native code. The simple formula fails on nested Resolve reads. On an [immutable table](INVARIANT.md), enriching AIR alone recovers a lost reuse across barriers. Saving seven of eight pointer reads measured 23% in a synthetic test at 4,096 groups. Two reads at that size were close to flat. Never assume a mutable descriptor or its pointee is invariant.

**Verified negative transfer.** A [770-input MSC census](CORPUS.md) recovered 63,490 pointer-field reads, all from constant address space. Across 44 controlled programs adding the table annotation changed zero archived mains. Enabling MemorySSA in EarlyCSE removed 5,405 AIR loads across 20 stock Resolve programs, increasing every main's size. All 720 stock and prefix checks passed. **Preliminary.** At the active fixture, median changes of +0.11% and +0.14% argue against adopting the pass. The comparison controls for the input form and the Apple pass budget.

**Verified native selection and runtime assignment.** The [same archive](LIBRARY.md) gave sum when opened only as a library and min or max as an explicit archive. In 770 MSC inputs [4,016 relocations](SAMPLERS.md) all name one implicit read sampler. A runtime sampler plus a texture read, buffer texture read or texture atomic explains presence retrospectively. The original rule missed 22. Controlled kernels distinguish these cases, including direct sampler slots. A [32-bit field map](POSTLINK.md) predicted 36/36 complete held-out mains. Separate typed sampler outputs establish that assignment depends on the live state set at PSO creation. All 96 crossed ID and pixel comparisons pass. All 24 distinct predicted words work as ordinary integer stores. Four dispatch captures yielded no matching 16-byte body fragment. Physical post-link bytes remain unverified.

**Verified output, preliminary negative timing.** In [64 lighting pairs](SLOTS.md), both direct and constant sampler states removed the external references. Direct slot bindings were about 1–2% slower on full masks. Keep the existing path. Reversing only AIR sampler metadata order made the static programs match the three slot-argument main bodies exactly, with distinct loader metadata.

**Verified diagnostic.** [Direct texture and sampler ranks](SELECTOR.md) are separable in G17S compute programs. A sampler's metadata position explains why the same controlled operation appears with byte 04, 08 or 0c. Execution establishes the rank fields at 528 synthetic sites. Static counts transfer poorly to original argument-table programs. Do not infer time from the scan.
