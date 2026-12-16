# Cooperative matrix operations in the recorded WinMac workloads

**Decision.** Keep optimized FP16 as fallback. Full cooperative dots fail raw correctness even on f842, the best mathematical fit. [Changing the group layout](MATRIX-GRID.md) lets a typed, WinMac-order SG implementation beat FP16 on 68 size comparisons. Typed shuffles were about as fast. MPP wins with exact register masks and raw addresses, but loses all four dense comparisons through the typed layout. The original-grid studies below explain why the launch change matters.

[Full-shape fused and translated rounding tests](MATRIX-PAIRS.md) · [Execution-checked matrix encodings and rounding](MATRIX-NATIVE.md) · [Recognition, routing and counterexamples](MATRIX-MATCH.md) · [Capture join](replay/raw/matrix-hardware/profiles.csv) · [Per-shader evidence](replay/raw/matrix-hardware/coverage.csv) · [Code](replay/src/matrix_hardware.metal) · [Per-size comparisons](replay/raw/matrix-hardware/timing/rates.csv) · [Reproduce](#reproduce)

## What actually runs

**Verified from existing captures.** [Join](replay/scripts/matrix_reach.py) of the local 19,098-program WinMac decoder census and the 2,734 compute programs against eight capture tables. No unmapped recorded compute IDs in these tables. The first three are separate opening profiles from an earlier A/B/C study. They use different scene timings. The stationary exterior and RT profile have different configurations. The three dockside resolutions have four grid samples each, at frames 42–45. These counts describe observed calls. They do not measure GPU occupancy or frame-time savings.

| Capture | Tiled calls/frame | Vector–matrix calls/frame | Tiled share of reported compute calls |
|---|---:|---:|---:|
| Opening A, 1,200 frames | 136.55 | 132.87 | 3.82% |
| Opening B, 1,200 frames | 149.56 | 121.30 | 4.37% |
| Opening C, 1,200 frames | 118.67 | 106.84 | 3.73% |
| Stationary outdoors, 1,034 intervals | 0 | 50 | 0% |
| Dockside, 1120×624 | 81 | 89 | 3.06% |
| Dockside, 1184×672 | 81 | 89 | 2.87% |
| Dockside, 1280×720 | 81 | 89 | 2.92% |
| RT, 531 estimated frames | 4.78 | 52.40 | 0.21% |

In the older split-encoder RT trace the three tiled kernels account for 0.609 ms per frame and the vectors 0.236 ms, respectively 1.71% and 0.66% of 35.63 ms of attributed compute. Split encoders disturb overlap. These are historical costs before the FP16 comparison below. In the same profile the unrelated Gather and Resolve families cost substantially more. Their texture lookups and irregular traversal do not match the same tiled reductions.

**Verified from the parameter sample.** The [frequency table](replay/artifacts/shapes/frequency.csv) is identical across three copies. It has 24 distinct frame IDs despite a prior prose count of ten. All 2,592 calls have slice zero. Another set of 2,128 live checks uses 48 of these dimensions. There are no game input values in these numerical replays. [Bounds and tile arithmetic](replay/raw/matrix-hardware/shape-bounds.csv).

| Program | Recorded M × K × N | Calls | Share of dense MACs | Useful fraction in 8×8 / 32×32 tiles |
|---|---|---:|---:|---:|
| f842 MatMulAligned | 50 or 200 × 128 × 32 or 128 | 480 | 93.96% | 99.4% / 88.7% |
| e457 SmallMatMul | 9–151 × 32 × 3 | 1,056 | 0.52% | 35.6% / 7.8% |
| 0709 SmallMatMulAligned | 9–151 × 32 × 32 | 1,056 | 5.53% | 95.1% / 83.1% |

These fractions model rounding M and N up to tile boundaries, weighted by actual repetition counts. Hardware may handle tails differently. The table mixes samples with different numbers of calls. The [dockside grids](replay/raw/matrix-hardware/grids.csv) rule out the costliest M=200 case there. They show twelve 1×2 and three 1×1 dispatches of 16×16 threads plus 33 single groups of 8×8 for each small kernel. The [sequence](replay/scripts/matrix_sequence.py) keeps the prior isolation study's model of M=50 for f842 and repeated 9,21,30 for e457 and 0709. Grid data alone cannot recover those dimensions.

**Source and verified selection.** The [operation-only filter](replay/scripts/matrix_survey.py) finds six tiled and the [extended classification](replay/scripts/matrix_reach.py) four vector forms. The ten cases agree with all compute names containing MatMul. 52 compute labels still lack a recovered name. The opcode screen covers them. Three additional tiled variants (433e, 4467, 6831) and a26a transpose-vector have no recorded calls. The simpler filter on 64 scalar plus eight packed adds misses scalar-format e457. Count both halves of a packed operation. [Live SSA export](replay/raw/matrix-hardware/ssa/programs.csv) gives 208 half narrowings, 64 multiplies, 64 FP32 tertiary operations and 80 adds in every tile candidate. The four vectors have only 8 multiplies and 8 tertiary operations each. Four other lookalikes were [refused](replay/raw/matrix-hardware/ssa/refused.csv) by the experimental exporter on atomics. [Following the value flow](MATRIX-MATCH.md) recovered the two 4×4 reductions in all six tiled graphs. An extended inventory covered 1,015 of 1,016 active compute IDs. The 68-size address trace checked 20.9 million ordered input pairs and found one unused half read beyond logical B per e457 group, within the replay allocation. Poisoning that word changed no outputs.

## Which arithmetic can be preserved

**Prior research.** The local M5 matrix bundle tested SIMD 8×8 with padded tail reads and MPP 32×32 with an accumulating C. [Rechecking its raw results](replay/raw/matrix-hardware/prior.csv) gives 20,913 and 19,375 differing outputs at 200×128×128. The tests predate the optimized baseline. [PR 58](https://github.com/sahib453/WinMac/pull/58) adds a segmented SIMD trial. Its aligned dimensions and binding convention do not cover the two small programs. I reused the original [native-abc adapter](replay/scripts/shape_bench.py), [PR 71 archive helper](replay/src/archive.h) and later sequence harness here. I skipped the earlier synthetic square throughput sweep.

**Source.** The [translated recurrence](SHAPES.md) starts with zero. Per quartet, round both odd products to half, combine each even product with its rounded odd neighbor at FP32 precision and round the two results to half. Round their sum to half and then round its addition to the half accumulator. Add prior C once at the end. The reference is unmodified WinMac on this GPU. Equivalence to every console behavior remains open.

**Verified.** [Metal kernels](replay/src/matrix_hardware.metal) share the original group size, dispatch grid, descriptor table and physical half storage. They use device addresses already in the entries and assume correct offsets, sufficient extent, immutable dense inputs and disjoint active ranges. They do not copy the whole matrices, convert input arrays, bind extra buffers or add a dispatch. The original barriers between dependent dispatches remain. Access through raw pointers is an additional condition for a real implementation. See [the fixture host](replay/scripts/matrix_device.py).

* `sg16` and `sg32` use the full dot product with half and float accumulators. A [lane calibration](replay/raw/matrix-hardware/laneB/ownership.csv) independently checks 64 component positions by storing each type and multiplying an identity on both sides. Tail loads and stores are masked. This evidence is device-specific.
* `mp16` and `mp32` use a 16×16 cooperative destination per SIMD group with relaxed precision disabled. Both add C only after rounding the result. [Apple's MPP guide](https://developer.apple.com/download/files/Metal-Performance-Primitives-Programming-Guide.pdf) describes cooperative tensors and extent checks. The new variants isolate reduction order from the earlier C handling.
* `sgstep` and `mpstep` force the recurrence using K=1 outer products. SIMD zero-fills the rest of the 8-wide inner tile in registers. MPP rejects [a fixed K=1](replay/raw/matrix-hardware/v1/compile.log). A dynamic one-column view with the original row stride and one-row right view works. Each repeats cooperative operations and explicit FP32↔half rounding inside the loop.

**Verified.** [All 68 sizes](replay/raw/matrix-hardware/all/results.csv), stock GPU reference, no changes to guards. Over 97,925 fractional outputs, sg16 changed 70,159, sg32 changed 55,845, both MPP modes changed 55,849. All agreed on 97,925 small-integer outputs. Integer **views** may contain arbitrary half bits. The integer-data result cannot be inferred from the descriptor. Both step paths, the FP16 and six-switch builds and the prior exact MSL reference matched every output, also on another [456,240 stress words each](replay/raw/matrix-hardware/stressDense/results.csv) and [97,925 split-allocation words](replay/raw/matrix-hardware/split/results.csv). Stress includes midpoint, subnormal, special, large and raw values with one and three accumulations. The old standalone midpoint stimulus required K=4. The private fixture repeats each quartet safely at larger K.

## Times against the existing optimized baseline

**Preliminary.** Median GPU µs per modeled dockside sequence, on integer views with a barrier every three calls. Thirty balanced trials after warm-up. Every ordered pair of distinct arms occurs adjacently equally often. The host restores the same initial C and checks every timed readback. Independent allocations between calls model neither overlap nor real interleaved dependencies. [First order](replay/raw/matrix-hardware/dock/medians.csv) · [Complemented order](replay/raw/matrix-hardware/reverse/medians.csv) · [Float views](replay/raw/matrix-hardware/floats/medians.csv).

| Path | f842 ×15 | e457 ×33 | 0709 ×33 | Exact in tests |
|---|---:|---:|---:|---|
| Retained FP16, including repair elision | 272.7 | 565.4 | 323.0 | Yes |
| Duplicate FP16 | 272.2 | 562.4 | 323.7 | Yes |
| Six general switches | 229.6 | 514.8 | 296.8 | Yes |
| Previous MSL reference | 182.9 | 266.8 | 225.1 | Yes |
| SIMD ordinary half | 360.9 | 126.8 | 270.5 | No |
| SIMD ordinary float | 362.8 | 126.4 | 271.6 | No |
| MPP ordinary half | 84.1 | 94.4 | 128.6 | No |
| MPP ordinary float | 84.2 | 94.2 | 127.6 | No |
| SIMD step | 1,259.3 | 223.9 | 717.2 | Yes |
| MPP step | 2,547.8 | 762.6 | 1,406.1 | Yes |

Across [all recorded dimensions](replay/raw/matrix-hardware/timing/weights.csv) the frequency-weighted serial sums over 2,592 calls were 32.83 ms FP16, 29.01 six-switch, 17.97 exact MSL, 63.72 exact SIMD, 141.50 exact MPP. Exact SIMD wins all 32 narrow sizes and no others. Ordinary MPP took 7.42–7.46 ms but fails correctness. These measurements use ten rotated trials per shape and 16 dependent dispatches per command. At 200×128×128 alone, FP16 was 16.26 µs, ordinary MPP float 4.56 µs with 17,295 bit differences, exact MPP 168.64 µs. No frame-time inference.

## What accounts for the three-column result

**Verified.** The [control study](replay/src/matrix_controls.metal) uses the same descriptor slots, direct addresses, dispatch dimensions and C write as the cooperative kernels. All variants matched stock on 750,015 raw results each over 276 arrays in [all sizes](replay/raw/matrix-hardware/allControl/results.csv), [split A](replay/raw/matrix-hardware/splitControl/results.csv) and [stress](replay/raw/matrix-hardware/stressControl/results.csv). The [timing script](replay/scripts/matrix_controls.sh) also checks the timed sequence against a repeatable output per variant. Run `bash replay/scripts/matrix_controls.sh audit` after the first study.

**Preliminary.** [GPU µs](replay/raw/matrix-hardware/dockControl/medians.csv) per 33 e457 calls with integer views and a barrier per triple. [Complemented order](replay/raw/matrix-hardware/revControl/medians.csv) and [floating-point views](replay/raw/matrix-hardware/floatControl/medians.csv) reproduce the ranking.

| Same inputs, original dispatches | µs |
|---|---:|
| FP16 and duplicate | 557.3 / 559.1 |
| MPP step | 760.4 |
| Shuffle broadcasts from the same source lanes as SIMD step | 232.9 |
| SIMD step | 218.2 |
| SIMD with two independent product pairs in columns 0–2 and 4–6 | 204.8 |
| Same output lanes with direct arithmetic and loads | 146.8 |
| One row of three values per lane with direct arithmetic | 115.1 |

SIMD step beats matching shuffles by 6%. Packing two pairs in registers saves another 6%. A vote selects separate products if an A value is nonfinite, since multiplying infinity by an off-diagonal zero can contaminate an independent result. Direct vector arithmetic keeps all three columns in a single lane, reuses the row load and needs no padded cooperative tile. Most of the opportunity here is accessible without matrix operations. Over [all 68 sizes](replay/raw/matrix-hardware/timingControl/weights.csv), the serial sum for the four-column control was 17.64 ms vs FP16 33.14 and exact SIMD 63.75. It is weaker than the earlier tiled MSL on the two aligned families.

**Preliminary.** On independent allocations, [no extra barriers](replay/raw/matrix-hardware/freeControl/medians.csv) and [a barrier after each previous call](replay/raw/matrix-hardware/strictControl/medians.csv) gave 115.0 and 115.3 µs for the direct N=3 vector control, 217.8 and 219.0 for SIMD step. Real interleaved dependencies may cost more. These trials give no license to remove runtime barriers.

## Reuse and rounding

**Verified negative result and fix.** Keeping both MPP inputs in cooperative tensors exposes a deployment constraint. The installed Metal 32023.922.4 headers [reject 16×16×16](replay/raw/matrix-hardware/b1/compile.log) because at least one dimension must be 32. A 16×16×32 implementation compiled with minimum target 26.0. On the same macOS 26.6.2 M5 Pro it failed on [13,578/14,270 words with float and 14,115 with half](replay/raw/matrix-hardware/pilotReuse/results.csv), even on integer data. Compiling the [same source](replay/src/matrix_reuse.metal) for [26.2](replay/raw/matrix-hardware/pilotReuseB/results.csv) fixed both. In the installed `MPPTensorOpsMatMul2dImpl.h` header and saved AIR, 26.0 generates destination-only accessors. The 26.2 calls include an operand index. A [probe without a multiply](replay/src/matrix_coordinates.metal) exposed [256 of 512](replay/raw/matrix-hardware/coords0/summary.csv) input coordinates at 26.0, [all 512](replay/raw/matrix-hardware/coords2/summary.csv) at 26.2. Both targets exposed all 256 output coordinates. Ordinary device-view MPP uses only the output accessors. Its reduction-order problem is independent.

**Verified.** Load each K tile once, zero both sides outside the selected position, and preserve the original rounding points. [SIMD float and both MPP forms passed](replay/raw/matrix-hardware/stressReuse/results.csv) all 750,015 words. A half SIMD destination passed all ordinary cases but changed 4,824 midpoint words. Even one nonzero term per product does not guarantee identical rounding.

**Preliminary.** [GPU µs, 30 balanced trials](replay/raw/matrix-hardware/dockReuse/medians.csv) and [frequency-weighted serial sums](replay/raw/matrix-hardware/timingReuse/weights.csv). The last column covers all 2,592 recorded calls. The sequence columns use the smaller dockside model.

| Variant | f842 ×15 | e457 ×33 | 0709 ×33 | Sum (ms) |
|---|---:|---:|---:|---:|
| FP16 | 275.3 | 559.3 | 317.7 | 33.57 |
| SIMD step | 1,250.2 | 218.4 | 708.1 | 65.08 |
| Reused SIMD float | 533.1 | 143.6 | 313.5 | 29.98 |
| Matched operand shuffles | 441.3 | 139.5 | 296.3 | 28.06 |
| Four-column direct | 316.2 | 115.1 | 248.6 | 18.02 |
| MPP step | 2,650.1 | 792.5 | 1,451.9 | 151.00 |
| Reused MPP half | 4,723.8 | 1,504.9 | 2,493.4 | 297.48 |

Reused SIMD beat FP16 on the 32 narrow sizes and 11 small aligned sizes with M ≤ 24. It lost all four f842 comparisons. For 200×128×128 the matched trial gave 36.96 µs SIMD and 16.31 FP16. Repeated masking of two 512-element inputs and handling the accumulator in this MPP variant cost more than reloading a single K position. No separate packing pass or new inter-dispatch barrier enters these times. To repeat, use `bash replay/scripts/matrix_reuse.sh audit` following the controls. This script includes the intentional old-target failure.

## One vector at a time

[Vector coverage, wave semantics and replay](MATRIX-VECTOR.md) distinguishes 89 dockside calls from the 81 tiled products. Only 2.86% of vector groups fit complete adjacent panels of eight before any check for shared weights. The active transpose has a second correctness boundary. WinMac and its optimized FP16 path agree even where the recovered Wave64 arithmetic differs. [In a disjoint 89-dispatch replay](MATRIX-VECTOR.md#recorded-order-sensitivity) at an assumed K=128, sign-corrected SIMD and MPP scaling took 382 and 490 µs. FP16 took 534 µs, direct arithmetic with typed access 268 and raw addresses 193. These are length sensitivities on generated data.

## Other contractions

The [FP32 survey and BC7 test](MATRIX-MATCH.md#do-the-fp32-hits-provide-a-second-matrix-dimension) found one small, genuinely two-dimensional Gram product. Both guarded cooperative implementations lost to local arithmetic once the exchange between threads was included. The recorded counts also make this a low priority.

## Reproduce

From `research/` use `bash replay/scripts/matrix_hardware.sh audit`. With the prior inputs and a fresh local experiment directory run `bash replay/scripts/matrix_hardware.sh run` on the M5 Pro. [Driver](replay/scripts/matrix_hardware.sh) lists each individual command. Keep the saved binaries and inputs for the audit. All generated libraries, private sources, graphs and outputs remain ignored in [artifacts](replay/artifacts/matrix-hardware/) and [raw](replay/raw/matrix-hardware/). The script pins Apple LLVM 32023.922.4. Set input overrides in [matrix_inputs.py](replay/scripts/matrix_inputs.py) for the prior matrix, native-abc, isolation, scale, compiler-next and RT studies. The device adapters require the retained [shape harness](SHAPES.md) and the [direct graph exporter](SSA-AIR.md).
