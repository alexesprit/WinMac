# A one-step exponential difference can change a projected coordinate

[Full Gather setup](WHOLE-GATHER.md) · [Stress arrays](rt/raw/whole/stress.csv) · [Loop observations](rt/raw/whole/weights-values.csv) · [Independent exponential data](rt/raw/whole/exp/exp.csv) · [Commands](REPRODUCE.md#gather-stress-and-exponentials)

**Verified outcome.** A discrepancy between a CPU model and all three device implementations was largely reproducible by changing just three host exp2 sites to use an independently measured Apple result. This matters for compiler differential testing. Matching a host expression to within a small error at one step can still leave large differences in final outputs. There is no evidence here for replacing Apple exp2 or claiming better RDNA2 fidelity.

## The control

**Verified.** [CPU-only search](rt/scripts/whole_search.py) used raw table toggles and dyadic test values. The first 147 profiles had 79 rejected cases. Some incorrectly used float bits for integer texture extents. Others reached nonfinite sampled coordinates. Correcting these fields and changing a signed origin produced 76 passing one-group tests. Five of six initial larger tests still failed, including one issue first seen at group 193. The final [four profiles](rt/src/whole_data.hpp) were each checked across all 1,024 tiles before device execution. Their host instruction counts matched the original input search exactly.

**Verified.** All 240 saved stress surfaces across two hashes, four profiles, three builds and ten targets agree bit-for-bit across the GPU builds, including a full-grid rerun after timing. The host model reached 162/232 blocks over the six cases including [the initial fixtures](WHOLE-GATHER.md). These are synthetic inputs. Data differences between the real classification lists are unavailable. The two retained programs have different multipliers in the list index expression. This fixture fixes the base at zero. Matching device outputs here does not establish that real-world launches of these hashes are interchangeable.

**Preliminary.** All 300 intervals in [ten further panels](rt/raw/whole/stress-serial.csv) were ordered. For mode 3, per-dispatch median times in microseconds in the two run orders were 310.6 / 332.2 original and 331.1 / 320.2 direct on 776d, 317.6 / 334.8 and 333.0 / 309.0 on 8bbc. The original and early-CSE shaders shared the same archived body. Their paired timing deltas across the ten panels span −8.2% to +3.5%. No clear win.

## What caused the CPU disagreement

**Verified.** Larger CPU errors were confined to output 287 on modes 2–4. For each mode, [a probe](rt/scripts/whole_trace.py) replays the single classification entry for the worst lane and writes 140 selected intermediates to an unused test descriptor. A second [loop probe](rt/scripts/whole_weights.py) saves 19 values per iteration. Both preserve all 32 lanes of the observed texture tile relative to the original direct GPU run. The instrumentation is for numerical diagnosis only.

For the largest mode 4 disagreement, the denominator of a final division is 0.0010474 host vs 0.0016478 GPU. The output y component is 14.734 vs −13.235. The weight accumulator was 3.4935 × 10⁻⁷ vs 3.5643 × 10⁻⁷. [Selected values](rt/raw/whole/trace1-trace.csv) show the amplification. All 774 pairs of exp2 inputs in the recorded loop observations agree exactly. Of the outputs, 353 differ by one binary32 step. Their very next use subtracts them from one.

**Verified intervention.** There were 54 distinct inputs on the four observed tiles and 5,496 across four full grids. [The shadow interpreter](rt/scripts/whole_exp.py) substitutes by exact argument only at the three observed unary operations, using the full measured table or the initial partial map. All host block visit counts stayed unchanged. The error threshold is |GPU − host| / max(1, |host|) > 10⁻⁴. It is a diagnostic threshold.

| Table | Output 287 words above threshold, 776d modes 2–5 combined |
|---|---:|
| Host exp2f | 30,679 |
| [54 observed arguments](rt/raw/whole/traced.csv) | 18,953 |
| [Independent 5,496-argument table](rt/raw/whole/observed.csv) | 1 |

The complete table changed 360,344 of 670,848 calls. One mode 3 value at (131,121), component x, remains above threshold. It changed from 27.72222 to 29.84986 on the host vs 29.85484 on the GPU. **Unresolved.** There may be further sensitivity to arithmetic contraction or reciprocal precision. The independent table explains the dominant effect but does not make the entire CPU model exact.

## Standalone cross-stage measurement

**Verified.** The [GFX10 fixture](rt/scripts/whole_exp_gfx.py) uses the existing WinMac encoder and real decoder. Four v_exp_f32 operations lower to four calls of DXIL unary 21, then four air.fast_exp2.f32 calls in MSC. The standalone early direct selector also accepts this synthetic program. Two AIR edits switch to air.exp2.f32 with and without the fast call flags. [Handwritten MSL](rt/src/whole_exp.metal) uses the vector fast and precise forms. The test uses the same seven-record heap, a root CBV at index 2, bases 1 and 4, 64 threads per group and four words per thread on every path. The MSL maximum thread count reported by the PSO was 1,024 vs 64 on the other paths.

All six implementations and both orders produced identical output for 1,048,576 values, with all 5,496 observed arguments repeated in all four positions and additional synthetic inputs near zero and down to about −2. All 54 recorded argument/results from the retained shader matched the standalone result. The [70-decimal-digit check](rt/scripts/whole_exp_check.py) selected the closest binary32 value for each of the 5,496 arguments. 3,384 were nearest, 1,974 one step below, 136 one above and two were two steps below. Do not extrapolate this distribution to unrelated inputs.

**Verified negative.** The fast and regular AIR calls and the direct version yield the same 122-byte archive main as MSC. Both MSL kernels yield the same 70-byte main. [Times](rt/raw/whole/exp/device.csv) were 48–52 µs per dispatch for all six in this streaming test. No benefit from changing the intrinsic alone. A smaller archive did not predict a useful saving.
