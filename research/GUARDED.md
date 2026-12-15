# What remains after the MatMul compiler passes?

**Preliminary.** On a 64 × 1536 × 128 fixture the [PR 59](https://github.com/sahib453/WinMac/pull/59) guard and kernel beat the improved WinMac source path by about 12–14 µs. Under stronger resource and compiler assumptions, the AIR path was 9–11 µs faster than guarded execution. The fallback choice dominates both gaps. No extrapolation to a real hit rate or frame time.

## Same-run comparison

**Verified.** [Adapter](replay/scripts/guarded.py) over the local [PR 71](https://github.com/sahib453/WinMac/pull/71) descendant 8d32b8d, with the PR 59 header checked against 9d483d5. The eight arms rotate each sample. All use the existing three warm-ups and **concurrent** encoder in the PR 58 mixed trial. Every segment is 16×16 threads with the same grid and input values. The guard pays for its own extra launch, barriers and indirect fallback. Device time excludes CPU-side selection, bindings and compilation. The Web and GitHub review found no newer change to these kernel or fixture sources. The additional [main change](https://github.com/sahib453/WinMac/commit/4c2f38dcba2d2f31da26ec110ddc143a1e0e80f1) is for shadow blur. [PR 158](https://github.com/sahib453/WinMac/pull/158) concerns encoder fences on single indirect dispatches, a separate feature.

**Preliminary.** Medians in µs for all segments. [Forward](replay/raw/guarded/forward/results.csv) / [reversed arms and cases](replay/raw/guarded/back/results.csv), 48 samples per cell. K128 here has 64 rows and 128 columns. Last column has a 2×2 grid, outside the mixed path. The [archive sizes](replay/raw/guarded/forward/native.json) are for the extracted main alone.

| Path | Main bytes | K128 | K1536 | 80 × 264 × 72 |
|---|---:|---:|---:|---:|
| A. Stock WinMac and MSC | 78,554 | 346 / 346 | 3,797 / 3,968 | 846 / 852 |
| A with [source passes](LDS.md) | 9,920 | 19.3 / 19.9 | 145.9 / 148.3 | 35.9 / 36.8 |
| B. [Specialized MSC AIR](AIR-MATMUL.md) | 8,524 | 17.0 / 17.0 | 123.3 / 124.8 | 31.0 / 31.7 |
| C. [WinMac graph to AIR](SSA-AIR.md) | 9,926 | 19.6 / 19.8 | 146.4 / 148.0 | 35.5 / 36.5 |
| C. Hand-tiled AIR | 1,412 | 12.4 / 12.2 | 120.1 / 120.1 | 22.1 / 22.0 |
| D. Handwritten Metal | 1,368 | 12.5 / 12.4 | 121.3 / 121.5 | 22.1 / 22.2 |
| Guarded Metal + A | 1,870 + A | 15.2 / 15.0 | 134.5 / 134.3 | 846 / 851 |
| Guarded Metal + improved A | 1,870 + improved A | 15.2 / 15.2 | 134.2 / 142.0 | 36.3 / 36.1 |

**Source.** A and C graph use the same heap and root ABI. The source improvements include observable half bits, threadgroup range checks and input-only views. B also specializes RGBA16Float reads, fence scope and loop lowering. The restricted variants require the [offline binding contract](replay/src/disjoint.h). D and tiled C bind raw operands and constants separately. PR 59 checks the heap, binds raw buffers alongside it and runs the same mixed arithmetic as D. It uses `vectors<false>`, distinct from the less accurate `half4` comparator in the earlier reports. The two guarded arms have the same fast path. Their timing spread is a noise control.

**Verified.** 128 full output arrays matched the existing CPU reference byte for byte, including guards. The two guarded arms recorded 2,496 specialized and 576 CPU-fallback segments. In [forced misses](replay/raw/guarded/miss/results.csv), flipping one bit in the comparison copy only kept the actual descriptors valid. All 832 timed routed segments reported reason 1 and ran fallback. All 48 arrays matched CPU. **Preliminary.** At K1536 this took 4,002 and 170 µs respectively, versus 3,969 and 150 with the same pipelines selected directly. A CPU miss on the 2×2 case avoided the GPU routing cost.

**Verified.** The [exceptional panel](replay/scripts/guarded_edge.py) covers every initial output half bit pattern, signed zeros, subnormals, infinities, NaNs, random finite and unrestricted values. [120 arrays](replay/raw/guarded/edge/deltas.csv) were stable and bit-exact against A including guards. The placeholder CPU slot is intentionally ignored for this panel. Earlier raw half FMA failures are in a different kernel. No general reassociation rule follows.

**Limit.** The [recorded distribution](SHAPES.md) includes 50 and 200 rows and 8×8 groups that this aligned runner does not reproduce. The original rooted DXIL fingerprint differs as documented in [the report](REPORT.md#experimental-design). This experiment exercises routing in standalone replay. It establishes neither eligibility under the bridge fingerprint check nor real-world selection frequency. [Commands](REPRODUCE.md#guarded-matmul).
