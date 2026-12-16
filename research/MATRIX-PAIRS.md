# Preserving the original half operations

[What runs](MATRIX.md) · [Native evidence](MATRIX-NATIVE.md) · [Implementation](replay/src/matrix_reversed.metal) · [Reproduce](replay/scripts/matrix_reversed.sh)

**Decision.** The original grid penalizes reversed pairs on both wide shapes. [The expanded grid](MATRIX-GRID.md) removes that penalty. A short dot can reproduce a model of the source packed operation on the tested data. That choice intentionally changes WinMac at double-rounding points. Keep the original path for bitwise compatibility.

## Two references

**Source.** Each packed FMA combines a just-rounded odd product with its even neighbor. A half result rounded once can differ from the FP32 FMad and narrow sequence used by [WinMac](../crates/winmac-shader/src/emit/lower.rs#L8596). The product 1.5 × (683/1024) is exactly halfway between two halves. Add 2⁻²⁴. The exact sum narrows to 0x3c01. Rounding through FP32 puts it back on the midpoint and gives 0x3c00. [Original packed instruction and controlled examples](MATRIX-NATIVE.md#rounding-matters).

**Verified.** The [replay sidecar](replay/scripts/matrix_fused.py) reuses the fixture generator, regenerates the original CPU output bit for bit, then runs a [second oracle](replay/src/matrix_fused.inc). For finite halves, scale operands by 2²⁴, evaluate the FMA in signed 128-bit integers and round once to nearest even including subnormals. Assert agreement with Arm scalar FP16 FMA at every such triple. Preserve horizontal, accumulator and external C rounding. This tests a mathematical model of the source. Neither original console mode state nor NaN payload policy has been certified.

The earlier [stress replay](replay/raw/matrix-hardware/fused1/stressReuse-sum.csv) supplied 21,279,648 finite FMA triples. There were 135,922 double-rounding differences before subsequent additions. On 456,240 outputs, 4,824 non-NaN words differentiated the models. This is a directed test, not a frequency estimate. Another 108,909 positions were NaNs on both sides with differing CPU and GPU payloads. We retain these as raw mismatches. The ordinary 68-size fixture with 1/4096 input spacing and the small integers did not distinguish the models.

## Reversed pairs and costs

Use one native 8×8 SG half multiply per pair. Read A in adjacent pairs and swap the two components, read B with the low bit of the row index inverted. Clear other coordinates on both sides. An alternate version exchanges B values with another lane. A third masks only A when B is finite, with a SIMD vote and full masking fallback. Each quartet still needs two sparse dots, one rounded horizontal sum and one rounded update. In all three versions, only two of the eight inner terms are useful. There is no packing dispatch, materialized transpose, extra buffer or extra barrier. These kernels reuse the raw-address and layout conditions of [the hardware pack](MATRIX.md). The matched arithmetic variants compute a register tile, one row for N=3 or up to 4×4 otherwise.

**Verified.** [68 sizes](replay/raw/matrix-hardware/fused1/allOrder-sum.csv), [split allocation](replay/raw/matrix-hardware/fused1/splitOrder-sum.csv) and [stress](replay/raw/matrix-hardware/fused1/stressOrder-sum.csv). All three reversed variants and ordinary half FMA agree on the 750,015 outputs with the fused model except the pairs of NaNs. Versus the actual translated GPU outputs only the 4,824 midpoint cases differ. The direct FP32-intermediate version, SG float steps and MPP steps agree with WinMac exactly. Forward order changes 45,823 words even on the ordinary fixtures. Two-term MPP loses the odd product rounding on [isolated pairs](agx/raw/matrix/pair1/summary.csv).

**Preliminary.** GPU µs on the same M5 Pro. [12 rotated trials by shape](replay/raw/matrix-hardware/timingOrder/rates.csv), [24 balanced trials with integer views](replay/raw/matrix-hardware/dockOrder/medians.csv) and [complemented order, float views](replay/raw/matrix-hardware/complementOrder/medians.csv). One sequence column per program. The last three columns use generated, independent data with a barrier every third call. Trials restore C and verify every sequence readback. Raw comparisons use the ordinary fractional grid where the two models agree.

| Program version | 200 × 128 × 128 | f842 ×15 | e457 ×33 | 0709 ×33 |
|---|---:|---:|---:|---:|
| Optimized FP16 | 16.27 | 273.1 | 554.6 | 313.1 |
| SG reversed, modeled source | 22.84 | 351.7 | 125.9 | 250.6 |
| SG lane exchange | 22.78 | 356.0 | 127.3 | 258.5 |
| SG finite vote | 24.02 | 372.4 | 128.3 | 261.2 |
| SG FP32 steps, WinMac | 36.96 | 525.7 | 143.1 | 312.1 |
| MPP steps, WinMac | 175.91 | 2,649.6 | 790.6 | 1,457.5 |
| MPP full dot, incorrect | 4.55 | 84.5 | 93.4 | 126.5 |
| Direct, modeled source | 14.48 | 228.0 | 130.1 | 241.8 |
| Direct, WinMac | 14.54 | 230.3 | 129.8 | 243.3 |

**Preliminary.** Reversal by addressing and by lane exchange are close in this trial. Larger costs come from repeatedly restarting a dot at a rounding boundary. In a separate control the simpler [direct four-column N=3](MATRIX.md#reuse-and-rounding) took 115.1 µs. There is little evidence for a unique benefit from using the matrix operation there.

## Gameplay weighting

**Verified historical measurements.** [Opening profiles](replay/raw/matrix-hardware/matrix-opening.csv) from native-abc pool only unmixed compute spans starting at or after present 1,350. The three tiled shaders account for 15.10%, 5.98% and 1.07% of the recorded compute duration on the old baseline, earlier F16_RNE build and ordinary MSL replacement runs, respectively. The earlier F16_RNE run contains 43,275 f842 and 95,205 each e457 and 0709 dispatches. F842 accounts for 3.18% of the attributed time. The three vector programs add 1.09%. These are separate runs, builds and scenes. In particular, the machine code of the historical build should not be assumed identical to this pack's FP16 comparator.

[Dockside timings](replay/raw/matrix-hardware/matrix-dock.csv) use the separate historical scaling study, phase 22–41. At the three resolutions, the tiled families occupied 3.940, 3.978 and 3.824 ms of 23.35, 25.31 and 23.73 ms of attributed compute per frame. Each MatMul span had one pipeline and the same 15/33/33 mean call counts. Mixed vector spans were excluded. Encoder splits perturb overlap. The grid sample at 42–45, validation sample and event tables are distinct. None provides synchronized matrix values. No frame-rate inference.

**Preliminary.** [Historical weights](replay/raw/matrix-hardware/timingOrder-weights.csv). In the 2,592-call sample, SG reversed beat FP16 on 2,208 calls by size but lost all 384 f842 calls with N=128. These 384 calls alone represent 1.101 billion MACs. Same loss on all 509 such entries in the earlier 2,128-check distribution. FP16, reversed SG and direct WinMac give weighted standalone sums of 32.85, 20.37 and 15.88 ms in the former and 28.00, 18.35 and 14.73 ms in the latter. They are sums over samples, not measured gameplay time.

From `research/` use `bash replay/scripts/matrix_reversed.sh audit`, or `run` with a fresh output set on the M5 Pro following the hardware and reuse packs. Read [the study inputs](replay/scripts/matrix_inputs.py) for local-only prerequisites.

## Do normal inputs avoid the rounding problem?

**Verified no.** [Inputs](replay/src/matrix_normals.inc) have magnitudes between 1/128 and 1, including initial C. In the first directed case the odd product is 1025/2048 and the even product is (1025 × 1023)/2³². This is 2⁻³² below the half midpoint added to the odd value. It lands on the midpoint in FP32. The second uses 1/2 and (1055 × 994)/2³², just above the lower midpoint. All remaining pairs contribute 2⁻¹⁴ each, too small to erase the difference in this order. The initial C is 1/32. In six shapes with one and three chained updates, **all 152,080** directed outputs differ between the two references. For one K=128 output the half bits were 0x3842 WinMac, 0x3841 fused and 0x3849 ordinary MPP.

**Verified with generated data.** Four additional cases use signed inputs with varying exponents, values concentrated around unit magnitude, a 1/128 grid and positive inputs with varying exponents. The oracle counted 25,731,840 finite triples and zero special triples including directed cases. Results include repeated inputs. No distribution of gameplay tensor values is available. [By case](replay/raw/matrix-hardware/n2Oracle/normaln2IBase-modes.csv).

| Path | Words differing from optimized WinMac out of 304,160 additional outputs |
|---|---:|
| Ordinary SG half | 244,921 |
| Ordinary SG float | 194,479 |
| Ordinary MPP half or float | 194,477 |
| Reversed half SG pair | 7 |
| Masked SG or masked MPP, WinMac order | 0 |
| Matched shuffle, WinMac order | 0 |

All seven [observed differences](replay/raw/matrix-hardware/n2Oracle/observed.csv) in reversed SG occurred in four locations. [Reconstructing just those cells](replay/scripts/matrix_divergence.py) matches both GPU outputs. For 0709 at row 83, column 7, K index 8, the exact pair is 0.3160400539636612. Its FP32 midpoint rounds down at the half step and the once-rounded pair goes up. After the rest of the reduction the accumulators are 0.15673828125 and 0.1572265625. Adding −0.1751708984375 separates the final values by 32 half ULPs. [Every step](replay/raw/matrix-hardware/n2Oracle/rounding.csv).

**Controls.** [Equal readbacks](replay/raw/matrix-hardware/n2Oracle/equal_views.csv) for float with split A versus unsigned with shared backing and for signed versus unsigned on the special suite. These are tested fixtures only. Signed formats remain outside the guard. Discard the earlier n1 normal run, where an unsigned promotion in case 14 caused overflow. The retained n2 inputs trap on any value outside the specified range. Reproduce after the components pack via `bash replay/scripts/matrix_normals.sh audit` or `run`. [Audit log](replay/raw/matrix-hardware/normals-audit.log).
