# Proving the bounds of threadgroup memory accesses

**Preliminary.** On the measured M5 Pro, after FP16 repair elimination, the next material independently reproducible improvement is removing **all 48** provably true LDS (threadgroup memory) comparisons in the three [captured matrix layouts](SHAPES.md). The earlier ten-site study left most checks intact. This experiment keeps the group barriers, masks and texture accesses intact. No change to the runtime.

## Separating the causes

**Source and verified.** The [WinMac trace](msc/scripts/phase_build.py) leaves DXIL byte-identical. In the two 8 × 8 compute kernels a single Wave64 uses two physical SIMD groups. The normal split-wave barrier plan emits nine implicit sites. One precedes the first write pair. Seven end blocks before divergent paths. The ninth is inside the repeated read loop. In the 16 × 16 case there are zero such sites and two explicit barriers. See [trace](msc/raw/phase1.txt).

**Verified for these two programs.** [Path and address enumeration](air/scripts/phase_ir.py) explores both successors of intervening conditionals except the proved store guards. Each path visits 16 store sites in order and all paths reach the read phase. All 64 local IDs together write each of 1,024 words once. In four trips the reads cover each word eight times. Assuming contiguous 32-lane halves, 2,048 reads cross halves. Keep the rendezvous before the first read and before overwriting the tile. [Addresses](air/raw/phase-1-addresses.csv) and [second layout](air/raw/phase-2-addresses.csv).

**Preliminary.** Removing the seven intermediate sites and moving the ninth to the loop preheader changed M53 K32 R16 from 10.04 to 10.11 µs, small RGBA from 7.18 to 6.99. The [multi-tile sweep](replay/raw/shapes/phase-k/medians.csv) showed 32.76→31.52 and 30.05→28.40 µs for M35 K256. Two-way unrolling after that change gave 32.56 and 28.84. Four-way gave 60.17 and 61.52. [Native barrier candidates](air/raw/phase-native.csv) fall from nine to two. **Verified** 2,724 validation buffers matched, including chained dispatches, exceptional values and second/third or skipped slices. No case for a broad barrier pass from these numbers.

**Preliminary.** After the barrier ablation [cleanup alone](replay/raw/shapes/bounds/medians.csv) took 10.08 µs on R16 M53. Proving 16 store and 32 read checks gave 7.84 µs. Removing only format tests or only input clamps gave 8.97 and 8.71. Together with the checks they gave 7.37 µs, contingent on the floating-point input contract. 352 validation buffers matched in both orders. The improved source of performance can be isolated without those extra assumptions.

## Finite unsigned value sets

**Verified.** [The AIR prototype](air/scripts/lds.py) accepts a single typed kernel with an exact local-coordinate argument from the metadata and the expected maximum group size. The caller supplies the physical shape and pins it on the descriptor. Model each coordinate independently, propagate sets of possible 32-bit values through supported integer operations and refuse poison, unknown inputs or large domains. A positive constant-step phi in an exact self loop with a false backedge can be enumerated if the exit test fires within 64 steps. Either operand of a disjunctive exit suffices for its own upper bound. The Cartesian product can overestimate reachable values. Fold only universally true comparisons. The LDS allocation size filters the comparisons. Address equivalence is unnecessary because the predicate itself is true.

This [proof log](air/raw/lds-proof.csv) contains 48 accepted sites for each of nine original, tagged and SRV cases. The transformation is idempotent. [675 synthetic traces](air/scripts/lds_test.py) matched independent enumeration, including 420 refusals. The [device predicate recorder](air/src/lds.m) agrees with all 4,096 CPU words over the 8 × 8 and 16 × 4 layouts before and after the pass. **Negative control** — reusing the 8 × 8 specialization on 16 × 4 yields [512 wrong words out of 1,024](air/raw/lds-check.json). Both descriptors allow 64 threads. All predicates are recorded without indirect memory access. Require the exact geometry in the cache key and PSO.

**Preliminary.** GPU µs, first of two [rotated](replay/raw/shapes/lds/medians.csv) [orders](replay/raw/shapes/lds-rev/medians.csv). Each arrow changes the range proof and cleanup only. SRV requires the [typed-reader contract](READERS.md). 592 buffers matched across the two sets of paired trials including [unroll](replay/raw/shapes/lds-wide/medians.csv).

| M × K × N | Current | Tagged | SRV | MSL |
|---|---:|---:|---:|---:|
| 200 × 128 × 128 | 336.84→327.16 | 15.99→13.08 | 14.90→12.07 | 10.23 |
| 53 × 32 × 3 | 90.11→86.41 | 14.83→13.43 | 10.07→8.21 | 6.43 |
| 53 × 32 × 32 | 83.32→81.20 | 7.76→7.06 | 7.32→6.55 | 5.16 |

**Verified.** [Archive comparisons](air/raw/lds-native.csv) show the large tagged main at 11,962→10,012 bytes and its [inner backward displacement](BRANCHES.md) at 3,232→1,842. R16 SRV goes from 19,412 to 17,486 and its inner displacement from 3,224 to 1,826. Barrier and texture fence calls are unchanged. Displacements are not executed instruction counts.

**Preliminary.** [PR58 paired medians](replay/raw/summary.csv), 64 × 1536 × 128, six segments, 64 or 80 samples. The tagged path alone went from 188.67 to 154.44 µs with the proof. SRV alone went from 175.38 to 142.58. A separate two-way hint on the latter gave 142.13→140.10. With [bounded pointer loads](AIR-MATMUL.md), narrower barriers and the proof, the hint gave 124.42→121.83 vs direct AIR 119.63 and handwritten MSL 120.29. The latter path is a laboratory reference with extra binding and format assumptions. Initial paired runs showed clock drift, including references of 169 and 137 µs, so use within-run comparisons. All 54 ordinary runs matched CPU and GPU. Twenty additional exceptional-value runs matched by GPU bytes, with the existing CPU nonfinite exceptions preserved.

See [commands](REPRODUCE.md#threadgroup-addresses) and [directions](INDEX.md).

## Transfer to the WinMac emitter

**Source.** [The private installation](msc/scripts/lds_build.py) marks only the original unsigned dword guard in `emit/lower.rs` during DS lowering. [The analysis](msc/src/lds.rs) runs in compute `Shader::finish` before clean-up. Seed the domains from DXIL threadIdInGroup, immediate words and small exact self-loop counters. Refuse unknown operations and unsupported recurrences. Use wrapping 32-bit arithmetic and conservative products with a work cap. If a guard is always true, replace its uses including terminators by true. Existing emission folds the branches. MSC then sees 80 constant selects on these matrix inputs. This can coexist with the FP16 pass and optionally the typed reader selection. The experiment is off unless `STUDY_LDS=fixed` on the private compiler. Exact NumThreads enforcement is an external precondition. Production would need a matching PSO, cache version and fallback.

**Verified.** Disabled mode reproduced all six original tagged/reader profiles. All 288 range summaries had identical cardinality and endpoints to the post-MSC pass, in the same order, after normalizing bytes to words. In [four of six comparisons](msc/raw/lds-main.csv) complete archived mains were identical. In both R16 cases only [two pairs of 16-bit fields](msc/raw/lds-r16.csv) exchanged places, eight individual bytes per main. No assigned operand meaning. All 1,584 [paired](replay/raw/shapes/ldssrc/) and [stress](replay/raw/shapes/ldsstress/) buffers and another 1,224 in the distribution runs matched current results, including guard checks.

**Verified.** [Synthetic GFX10 controls](msc/src/lds_controls.rs) through the real decoder, DXIL and MSC initialize all 128 shared words, try an out-of-range write, synchronize and read fixed offsets, opposite halves, wrapping addresses and runtime input. Of 11 checks in 64 threads, five remain. Of ten checks in 128 threads, six remain. [40 device runs](msc/raw/lds-mixed.csv) matched 30,720 CPU words exactly. The dynamic read is always checked. A valid address formed by subtracting and adding four across a 32-bit wrap is proved. These are correctness controls only.

**Preliminary.** Sums of per-shape medians weighted by 2,592 **synthetic** dispatches for [68 shapes](SHAPES.md), in ms. Seven rotated samples of 32 dispatches each in [forward](replay/raw/shapes/ldspanel/weighted.csv) and [reverse](replay/raw/shapes/ldspanel-rev/weighted.csv) order. Split input allocations. The two equivalent source and AIR paths have similar performance. No in-game timing inference.

| Profile | Forward | Reverse |
|---|---:|---:|
| Current translation | 348.965 | 344.216 |
| Tagged FP16 | 32.152 | 31.929 |
| Tagged + Rust proof | 28.285 | 28.095 |
| Tagged + AIR proof | 28.340 | 28.044 |
| Tagged + SRV | 25.813 | 25.422 |
| Tagged + SRV + Rust proof | 21.909 | 21.723 |
| Tagged + SRV + AIR proof | 21.867 | 21.454 |
| Handwritten Metal | 17.721 | 17.489 |
| Direct heap texture AIR | 14.875 | 14.723 |

## Attribution across the retained corpus

**Verified.** [120 of 770](msc/raw/lds-census.csv) inputs reached the marked path, 81 changed output. Disabling the proof reproduced the earlier profile hashes for every changed module. No hit on Resolve or Gather. Some shaders have multiple lowering attempts. The last-attempt proof count matched the actual reduction in unsigned DXIL comparisons against the LDS size in each changed pair. Total 3,302 comparisons and 2,220 conditional branches. The helper uses DXC disassembly, with no independent DXIL validator result. All 162 changed/control libraries passed MSC and strict Metal archive lookup. Threadgroup memory and AIR workgroup barrier counts were unchanged. No dispatch without a valid binding fixture.

| First observed equivalence in the comparison | Pairs | Proved guards |
|---|---:|---:|
| Typed MSC output already identical | 18 | 96 |
| Identical after applying Apple simplifycfg to both copies | 12 | 1,644 |
| Still different after tested cleanup but native mains identical | 10 | 30 |
| Archived native mains different | 41 | 1,532 |

**Verified.** [Stage audit](msc/raw/lds-stage.csv) and [native comparisons](msc/raw/lds-impact.csv). The two largest DXIL reductions alone account for 1,625 proofs. The corresponding original AIR still had 800 constant branches each. Both variants reached identical native bodies. Of the 41 changed mains, 35 were smaller, three larger and three changed at equal size. Applying a pass independently demonstrates redundancy under that pass. It does not identify Apple's internal sequence. Screen candidate workloads for whole-main equivalence before timing. Retain full differential testing wherever bindings are available.
