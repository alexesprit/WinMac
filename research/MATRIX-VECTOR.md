# Vector–matrix workload coverage and numerical references

[Main matrix results](MATRIX.md) · [Grid join](replay/scripts/matrix_vector_grid.py) · [Replay driver](replay/scripts/matrix_vectors.py) · [Reproduction](#reproduce)

## How much can be grouped?

**Verified.** Across three resolutions and frames 42–45 of each, the [dockside grid histogram](replay/raw/matrix-hardware/vector-profile.csv) remains fixed. Every threadgroup addresses at most 16 outputs for **one** vector. The earlier stationary outdoor sample contains 35, 14 and 1 calls per interval respectively. The RT split profile attributes [63.8, 46.2 and 15.2 ms](replay/raw/matrix-hardware/coverage.csv) over the full trace. These are different samples.

| Program | Dockside calls/frame | Groups/frame | Group size | Slots for vector, matrix, output |
|---|---:|---:|---|---|
| 7de0 VecMatMulAligned | 74 | 1,086 | 4 × 64 | 2, 0, 1 |
| b22a TransposeVecMatMulAligned | 14 | 1,029 | 256 × 1 | 1, 0, 2 |
| 3d65 VecMatMul | 1 | 122 | 4 × 64 | 1, 2, 0 |

**Verified under a specific batching rule.** Count complete panels of eight consecutive recorded compute dispatches with the same program, grid and command kind. A single 33-call run of two groups per call admits four full panels. This covers 32 of 89 calls but only **64 of 2,237 groups (2.86%)**. The other large run has seven 121-group calls. Padding it to eight is a better lead if bindings ever demonstrate reuse. Every transpose dispatch is separated from its peers. Four-row full panels reach 25.03% of groups. [All 462 runs](replay/raw/matrix-hardware/vector-runs.csv) · [Other panel sizes](replay/raw/matrix-hardware/vector-bounds.csv).

**Limits.** Group counts do not give runtime or MAC shares. Grid order alone cannot establish shared weights, K, segment index, destination overlap or dependencies. The previous texture-fence inventory confirms the descriptor permutations but provides no vector input tensors. The repeated calls could be independent products, different weights, or slices accumulating into the same output. A fast path needs a proof. No batching is credited as a measured opportunity here.

## The reference matters

**Source.** The three rooted programs load a 32-byte parameter block at descriptor 3. Its first three words are output, vector and matrix offsets in units of eight halves. Words 4–7 are M, K, N and segment. The test fixes M to 1. The matrix is K × N row-major for 7de0 and 3d65, N × K for b22a. The vector always uses four-component views. The 3d65 matrix and b22a output use scalar views. All other typed views have four components. The output is overwritten on segment zero and added on subsequent segments. The [fixture](replay/src/matrix_vector_host.inc) allocates separate buffers with checked padding. The three rooted versions of each program share the [same root signature](replay/raw/matrix-hardware/vcap1/layout.csv).

**Verified on M5 Pro.** In [10,240 output words](replay/raw/matrix-hardware/vec3/diff.csv) spanning earlier rooted dumps, current and optimized FP16 libraries, the three translations agreed bitwise. Both typed float and unsigned views were exercised. The two 4 × 64 shaders use six workgroup barriers. Their full-segment reduction takes 64 rounded quartets per output, then combines at distances 32, 16, 8, 4, 2 and 1, rounding to half each time. [Earlier segmented and exceptional tests](replay/raw/matrix-hardware/vec2/diff.csv) also matched between the current and optimized libraries. A CPU model can differ in NaN bits.

**Verified transpose behavior.** In b22a, single unit pulses at 127 survive while 128 and 255 disappear in the 256-term segment. The [pilot](replay/raw/matrix-hardware/vec1/timing.csv) reproduces this on both WinMac versions. A 32-lane SIMD sum reaches the writer in the first half of each 64-lane wave. Each lane represents four terms. The retained DXIL follows each wave sum with `legacyF32ToF16`. MSC emits an FP32 SIMD sum, finite clamp, low-13-bit mask and half conversion. The mask agrees with truncation for ordinary in-range normal results. It is unsafe to assume a general half round-toward-zero conversion.

**Negative result.** [1,920 reduction schedules](replay/raw/matrix-hardware/vecorder1/models.csv) left at least 187 of 416 finite fractional results different. [Emulating the converted AIR boundary](replay/scripts/matrix_vector_trunc.py) resolved all 187. The expanded host model matched all 7,680 finite b22a outputs tested, including 129 nonzero sums below the smallest normal half.

**Source and bounded experiment.** [An isolated WinMac build](replay/scripts/matrix_wave_tree.py) records lane masks in the original [wave simulator](../crates/winmac-shader/src/emit/wave.rs). The active and inactive transpose variants each have four `Half(AddH)` results. [Checking all stages](replay/raw/matrix-hardware/vsource1/tree.csv) gives distances 1, 2, 4, 8, 16 and 32. The selected low result joins both 32-lane halves. The duplicate high values in the last step do not feed that result. [Host lowering](../crates/winmac-shader/src/emit/lower.rs) and its [half-local option](../crates/winmac-shader/src/emit/lower/halves.rs) accept a host-wave reduction.

[Software comparison](replay/raw/matrix-hardware/vsource1/vec3.csv) with nearest-even rounding at the six source additions differs from the GPU in 2,985 of 7,680 outputs. Even when the active segment fits in 128 terms, **498 of 896 fractional outputs** differ, peak absolute error 0.0078125. Above 128 terms, 619 of 640 differ, including 97 sign changes. This is a source model using the recovered quartet inputs, without console measurements. No gameplay K histogram is available for this family. A compiler pass that matches WinMac should not be described as restoring console behavior.

## Reproduce

From `research/` after [the FP32 and converter fixtures](MATRIX-MATCH.md#other-arithmetic-and-reproduction), run `bash replay/scripts/matrix_vectors.sh audit`. For fresh generation on the same machine substitute `run`. This builds one private offline example in a temporary crate copy. [Commands](replay/scripts/matrix_vectors.sh) · [Audit output](replay/raw/matrix-hardware/vectors-audit.log) · [Saved local inputs, outputs, libraries and native archives](replay/artifacts/matrix-hardware/).
