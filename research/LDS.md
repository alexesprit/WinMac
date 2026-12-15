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
