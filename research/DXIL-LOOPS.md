# Carry loop controls from WinMac through Metal Shader Converter

[Reproduction](REPRODUCE.md#dxil-loop-controls) · [Control mechanism in AIR](VOLUME-LOOP.md) · [MatMul heuristics](SYNC.md) · [LDS proof](LDS.md) · [Shape weighting](SHAPES.md)

**Verified.** The installed converter preserves `llvm.loop.unroll.disable` and `llvm.loop.unroll.count` on the tested conditional backedges. The WinMac emitter can express the same tuning decision as the AIR pass. No resource, entry-point, threadgroup or runtime change is required. This result concerns those two metadata forms on this toolchain.

## Where the hint belongs

**Source.** WinMac [serializes unabbreviated records](../crates/winmac-shader/src/emit/bitcode.rs). The [private writer](msc/scripts/loop_dxil.py) adds an MD string, a property node and a distinct self-referencing loop ID for each marked branch. It defines kind 14 after the fourteen existing metadata kinds. It attaches each loop ID via record 11 in function subblock 16. Count metadata also needs an i32 value. The [matrix variant](msc/scripts/loop_tile.py) reuses a live module constant. The node operands have a one-based offset to allow null. The attachment index counts every emitted instruction, including void calls and terminators. See the [DXC record definitions](https://github.com/microsoft/DirectXShaderCompiler/blob/main/include/llvm/Bitcode/LLVMBitCodes.h) and [writer](https://github.com/microsoft/DirectXShaderCompiler/blob/main/lib/Bitcode/Writer/BitcodeWriter.cpp).

**Verified.** [Full-container checks](msc/src/loop_validate.cpp) use the bundled x86_64 implementation of [IDxcValidator](https://github.com/microsoft/DirectXShaderCompiler/blob/main/include/dxc/dxcapi.h). All [28 Gather](msc/raw/loop/validator.csv) and [24 matrix](msc/raw/loop-matrix/validator.csv) containers passed default validation without diagnostics. [A separate invalid compute declaration](msc/scripts/loop_validator.py) preserved the function and declared 4,096 threads. The validator returned `80aa0009` with the 1,024-thread limit. No device test used that control.

**Verified intervention.** Gather uses a diagnostic selected from prior listings. [Both backedges](msc/raw/loop/dis.csv) were tested independently and together on all seven programs. The untouched writer reproduced the DXIL byte for byte. Removing the extra definitions, attachments and shader hash restores the original DXC listing in the 21 changed cases. Removing just the definitions and attachments restores the [original AIR listing](msc/raw/loop/msc.csv). The changed metallibs differ from the independent AIR repacks. All [28 archive mains](msc/raw/loop/bodies.csv) match their counterparts byte for byte. All [280 surface comparisons](msc/raw/loop/play.csv) matched the existing GPU results. Use this for [attribution](VOLUME-LOOP.md). Blanket disabling regressed several workloads.

## Positive case without IDs

**Source.** [The generic selector](msc/src/study_tile.rs) walks the live serialization plan for compute. Require exactly one self-loop with a fixed count of 4, 8, 16 or 32 from a positive integer increment starting at zero, accounting for both sides of an OR exit. Require LDS loads, at least eight DXIL FMads, and at most 8,192 live body operations. Reject effects, non-LDS reads, barriers, ambiguous candidates and calls outside a small arithmetic list. The thresholds are exploratory. The rule requests a count of two and never changes the trip test or safety bound. Attachment positions come directly from the live plan without a DXC text pass.

**Verified.** Four of twelve matrix profiles changed. They all use 16 × 16 threads, eight trips, 32 shared loads and 64 FMads. The two 8 × 8 layouts retain a barrier in the inner loop and did not match. The pick moved from instruction 5,987 to 5,939 after the LDS proof. All four [normalized AIR modules](msc/raw/loop-matrix/converted.csv) matched the output of the earlier AIR selector. Each main matched the corresponding AIR edit, and grew by either 1,842 bytes or 1,668 bytes.

**Verified reach.** [One final output changed in 770](msc/raw/loop-matrix/census.csv), the included MatMul anchor. [Module-level recording](msc/raw/loop-matrix/modules.csv) caught a second provisional match, fd46, on a discarded four-trip body. Both of its returned containers contained the same three-barrier 24,936-byte module. The sample includes the anchor intentionally. Its inclusion gives no frequency estimate.

## Device effect

**Verified output, preliminary timing.** Reuse the [scoped PR71 runner](msc/scripts/loop_replay.py), six layouts, 48 samples each. In one direction use a DXIL count, in the other use its independently emitted AIR counterpart and reverse the arms. [192 full arrays](msc/raw/loop-matrix/replay.csv) including the direct AIR and MSL controls match byte for byte. All four inputs are on the tagged half-use path. Table values are median GPU µs on the 64 × 1536 × 128 synthetic input, six segments.

| Profile | Without hint → DXIL hint | Without hint → AIR hint, reversed | Native main bytes |
|---|---:|---:|---:|
| Original views | 189.90 → 173.63 | 188.40 → 172.29 | 11,962 → 13,804 |
| Disjoint read-only views | 176.04 → 160.06 | 176.29 → 160.63 | 11,878 → 13,720 |
| LDS proof | 154.63 → 152.48 | 155.25 → 153.63 | 10,012 → 11,680 |
| LDS proof plus read-only views | 143.13 → 141.10 | 142.75 → 140.67 | 9,920 → 11,588 |

**Preliminary.** The two reference kernels using the independent raw-buffer ABI took 119–120 µs. The benefit of the hint drops from about 9% to about 1–1.5% with proven shared-memory ranges. A beneficial native change here increased code size.

**Verified.** For the four actual h0 shapes at K128, [the shape driver](msc/scripts/loop_shapes.py) handles M=50/200 and N=32/128 with disjoint A and C. Fifteen rotated trials of 32 repetitions per timing comparison, two orders. Separate correctness runs cover three input modes and one or three chained dispatches. [Both](msc/raw/loop-matrix/shape/first/checked.json) [orders](msc/raw/loop-matrix/shape/back/checked.json) matched all 528 GPU output buffers against the current route, including exceptional inputs and 5,280,000 half positions in total. All 1,375,000 differences versus the CPU reference were NaN vs NaN. No payload equivalence to the CPU is assumed.

**Preliminary weighted sums.** Apply the recorded multiplicities to the median GPU time of each synthetic shape. Across the 480 dispatches over 24 recorded samples the result was [7.640 → 6.960 ms](msc/raw/loop-matrix/shape/first/weighted.csv) and [7.639 → 6.967 ms](msc/raw/loop-matrix/shape/back/weighted.csv) with tagged widening. After both LDS and disjoint-view changes, 5.757 → 5.663 and 5.754 → 5.651 ms. The residual saving is small. Prioritize the proven-use, bounds and binding opportunities. Keep loop metadata available for diagnostics or when those proofs cannot apply. The workloads use synthetic data and these totals exclude runtime overhead.
