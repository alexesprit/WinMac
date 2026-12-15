# Do the matrix results hold at the recorded sizes?

[Reproduction](REPRODUCE.md#matrix-dimensions-and-heap-controls) · [Dimensions](replay/raw/shapes/counts.csv) · [All recorded counts](replay/artifacts/shapes/frequency.csv) · [Per-shape timings](replay/raw/shapes/full/medians.csv) · [Reordered](replay/raw/shapes/split/medians.csv) · [Compiler stages](replay/raw/shapes/regions.csv)

## Which work this represents

**Verified.** The recovered matrix and native-abc studies have byte-identical frequency tables. They contain 902 rows across 24 frame samples and 2,592 recorded dispatches. All have segment zero. The previous comparison focused on guarded narrowing and a native replacement. This experiment adds the subsequent analysis of observable half bits, the rewrite of original MSC AIR, and independent AIR under three binding conventions.

| Case | Threadgroup | Size M × K × N | Descriptor slots 0, 1, 2 | Shapes | Dispatch count |
|---|---|---|---|---:|---:|
| 0 | 16 × 16 | 50 or 200 × 128 × 32 or 128 | B, C, A as RGBA16Float | 4 | 480 |
| 1 | 8 × 8 | 9…151 × 32 × 3 | A, B, C as R16Float | 32 | 1,056 |
| 2 | 8 × 8 | 9…151 × 32 × 32 | B, C, A as RGBA16Float | 32 | 1,056 |

**Source.** Most of these layouts fall outside the PR58 fixture's dimension and group checks. We kept [PR58 conversion and validation](msc/scripts/convert.py), the [PR71 study adapter's archive logic](replay/src/archive.h) and the prior [native-abc runner](replay/artifacts/shapes/bench.m) for these layouts. [The wrapper](replay/scripts/shape_bench.py) retains the earlier input generator, descriptor binding, dispatch, scalar reference and output checks. It rotates variants and ensures strict pipeline archive hits. The earlier harness and runtime sources remain unchanged. There is no game launch. Input values are synthetic.

## Evidence and performance

**Verified.** [The reference](replay/artifacts/shapes/bench.m) rounds each odd product to half, uses the even product in a float sum before rounding to half, and rounds the horizontal sum, accumulation and external C addition at the original points. Each validation reads back C, checks non-output words in the shared allocation and verifies B. In the separate case the original runner also checks the first 60,000 bytes of the A view, covering all active A elements. The [independent audit](replay/scripts/shape_check.py) reads both saved outputs and CPU expectations, recomputes differences and checks the schedule and archive hashes.

The [six-way](replay/raw/shapes/full/checked.json) and [separate allocation](replay/raw/shapes/split/checked.json) sweeps cover 816 validations. The [additional heap arms](replay/raw/shapes/heapall/checked.json) and [reverse order](replay/raw/shapes/heapsplit/checked.json) add 544. All 1,958,500 checked half values match stock and the CPU bit for bit. Separate [binding diagnostics](replay/raw/shapes/binding/checked.json) at three sizes include integral, exceptional and chained cases. The 288,540 differing CPU representations there were all NaNs. Every GPU variant agreed bitwise with stock. Timed trials and validation are separate.

**Preliminary.** The numbers below are weighted sums in milliseconds across all 24 frame samples, calculated as the median GPU time for each synthetic shape multiplied by the corresponding dispatch count. Two warm-ups and seven rotated trials, 32 serial dispatches per command buffer with texture and buffer barriers. The second run reverses the order and splits A from C. Both use disjoint active ranges. These sums do not estimate elapsed gameplay time. They assume serial execution and omit other work, resource history and overlap. [Per-sample calculation](replay/raw/shapes/per-frame.csv) and [component sums](replay/raw/shapes/per-layout.csv).

| Path | A and C share allocation | Separate allocations |
|---|---:|---:|
| A. Current WinMac DXIL and MSC | 352.68 | 344.82 |
| Earlier signed nearest-even experiment | 109.65 | 107.00 |
| WinMac tagged use analysis before MSC | 33.15 | 32.20 |
| B. AIR rewrite of the current MSC library | 33.34 | 32.06 |
| C. Direct AIR with original texture handles | 14.67 | 14.58 |
| D. Prior handwritten Metal using the heap | 17.91 | 17.64 |
| Direct AIR reading device pointers from the heap | 10.00 | 9.91 |
| Direct AIR with raw buffers bound separately | 9.84 | 9.67 |
| Direct AIR with a fence before each texture read | 92.92 | 93.57 |

**Verified.** Three distinct current rooted DXIL inputs yielded 208 arithmetic corrections each. The emitter analysis and the AIR rewrite each eliminated 192. The 8 × 8 variants have nine mode-9 barriers instead of two mode-11. The scope selector changed neither. An inner-loop barrier blocks the initial AIR loop selector. R16 has 72 static read and fence calls versus 12 in each vector shader. **Preliminary.** R16 accounts for roughly half the remaining tagged cost and more than half of its gap to the handwritten reference. The strong slowdown in the last row warrants a controlled test in translated AIR. The direct programs read textures inside their own arithmetic loop. This result alone cannot quantify the cost of the differently scheduled reads in WinMac.

## Binding controls and limitations

**Verified.** [The partial-row generator](direct/scripts/tails.py) extends our hand-authored direct AIR. There is no input from DXIL, MSC or Apple-generated AIR. It uses four columns per lane for RGBA and explicitly accesses only three adjacent scalar values in case 1. A row outside the matrix uses a valid input row and its store is suppressed. Direct raw uses buffers 0, 1, 2 for A, B, C and buffer 3 for constants. [The heap generator](direct/scripts/heap_gemm.py) emits a separate entry with buffer 0 as the resource table and buffer 2 as the root, leaving buffer 1 bound and unused. Root byte 16 contains the table offset. Add 32 per slot, shift by five, clamp to 2,097,151 and use a 24-byte physical stride. Read the address at +0 or the texture ID at +8. Descriptor 3 points to the eight parameter words. Offsets are in units of eight half values.

**Limitations.** These are research references with fixed contracts. The direct variants assume positive K divisible by four, a nonempty segment, the correct tile size and layout, exact N=3 for the scalar path, N divisible by four otherwise, and no overlap of output writes with source reads. They omit the integer reinterpretation modes, allocation-length checks and general resource handling in the translator. No threadgroup storage is used. The handwritten Metal reference uses the original heap and threadgroup storage. No general conclusion about the relative quality of Metal and AIR generation follows. The pointer experiment requires correctly offset, buffer-backed views. It cannot select pointers on arbitrary texture descriptors.
