# Wave mask traversal in a complete Resolve shader

[Reproduction](REPRODUCE.md#typed-resolve-and-heterogeneous-masks) · [Original loop screen](TRAVERSAL.md) · [Isolated body](SLICE.md) · [Earlier texture path](WHOLE-RESOLVE.md)

## Change one control and the output ABI changes

**Source.** In the 9a6e graph the gate is an unsigned test of `root[7] - 4 < 3`. Changing word 7 from 4 to 7 enables a different path with two typed buffer stores. It also enables the last paired OR reduction, corresponding to MSC value 53242. Rather than patching control flow, the [CPU harness](rt/scripts/typed_cpu.py) supplies the new root value, sets bit 27 in a per-column structured record and uses a 90-degree rotation to avoid a zero-length difference. Both writable views use R32Uint and are indexed by `128*x + y`. The transposed source needs a larger allocation than the earlier texture path. Typed buffer 278 carries a half-precision scalar. An unused texture remains a sentinel.

**Verified.** [Nine mask fixtures](rt/scripts/typed_cases.py) control bits 8 through 255. The first word includes a directory for later words. The 512-byte records are synthetic. The loop can add a nonzero internal color even when a later exponential attenuates it to zero. Supplying a positive scalar and coefficients makes the bit matter to the final packed word. Turning on bit 8 changes the first word of output 292 from 0x6450ea35 to 0x6551eb36, leaving 290 at 0x3f800000. [Fifty comparisons](rt/raw/resolve/typed/gpu.csv) with the CPU passed for five GPU paths on 32 or 8,192 lanes including every untouched byte. Each wave saw a single common mask.

## Different records within a wave

**Verified.** [Set positions](rt/scripts/typed_mix.py) at eight values in the structured input. Each group of 32 covers eight table cells and four depths. Each cell points at one or more records with separately controlled intensity. The reference computes per-lane addresses and visits before admitting any GPU job. The [alternate host walk](rt/scripts/typed_lane.py) reads only each lane's own remaining bits. It checks selection order, restores no bits, and leaves every other collective in place. For one-record cases a third comparison composes the expected output at each address using eight separate uniform-mask inputs. All controls passed at [32](rt/raw/resolve/typed/mixed-1.csv) and [8,192](rt/raw/resolve/typed/mixed-256.csv) lanes. A narrower extent led to negative coordinates at unsigned casts and was rejected on the host.

**Verified.** [Seven-library comparison](rt/raw/resolve/typed/heterogeneous.csv), 9 × 8,192 lanes, two writable buffers and one unused texture. All 63 GPU comparisons agree with both CPU walks on all bytes. The direct AIR repack is a different library with the same archived kernel body. The [one-site direct-air edit](rt/scripts/typed_direct.py) removes the two OR operations and first-lane broadcast while retaining every branch and guard. The preexisting [MSC edit](rt/scripts/mask_edit.py) makes the analogous change on this hash. The archive bodies shrink by 40 and 18 bytes respectively. This is an input-dependent change in executed work.

## How much does loop disagreement cost?

**Verified measurement setup.** [Ordering](rt/scripts/typed_time.py) and [timestamps](rt/src/typed_time.inc) follow the Gather stage-boundary method. Each interval measures eight 256-group dispatches to independent writable buffer pairs. The host checks the GPU clock against a CPU interval, rotates the pipelines, takes nine samples per path and reverses order. All 810 measured intervals are ordered. After timing, eight fresh copies for each path are compared with the same references, including guard words. One untouched RGBA texture is checked after the batch. [Full medians](rt/raw/resolve/typed/ratio.csv) include a broadcast-only control.

**Preliminary.** GPU µs per complete dispatch, forward / reverse. A local traversal visits bits in the same increasing order, with per-lane termination. The ownership guard is still present. The first four rows hold input positions fixed and change only which table bit each cell owns.

| Distribution | Union | Peak per lane | MSC | MSC local | Direct | Direct local |
|---|---:|---:|---:|---:|---:|---:|
| Same record | 1 | 1 | 103.42 / 104.09 | 103.48 / 103.48 | 104.94 / 105.36 | 103.95 / 104.45 |
| Two records | 2 | 1 | 104.70 / 104.36 | 103.77 / 103.76 | 105.95 / 106.10 | 104.33 / 104.22 |
| Four records | 4 | 1 | 106.46 / 105.66 | 104.59 / 103.71 | 107.64 / 107.21 | 105.41 / 104.41 |
| Eight records | 8 | 1 | 108.61 / 108.37 | 103.99 / 104.88 | 110.32 / 109.54 | 104.21 / 104.46 |
| Disjoint triples | 24 | 3 | 120.04 / 119.65 | 105.43 / 105.07 | 119.97 / 120.47 | 105.42 / 106.05 |
| Interleaved triples | 24 | 3 | 120.12 / 119.65 | 105.41 / 105.68 | 120.52 / 120.46 | 105.65 / 105.73 |
| One through eight | 8 | 8 | 108.66 / 107.85 | 109.05 / 108.19 | 110.27 / 110.22 | 109.04 / 109.52 |
| Eight shared | 8 | 8 | 108.56 / 108.48 | 108.56 / 108.71 | 109.83 / 110.41 | 108.93 / 109.14 |

**Interpretation.** Removing broadcast alone saved less than 1 µs on the triple cases. The local traversal saved about 14–15 µs across both compilers. The ownership guard already skips unowned work in the original. Use the change in the number of SIMD iterations as a cost signal. Counting skipped lanes alone incorrectly predicts appreciable benefit for the one-through-eight case.

### Control for the busiest lane

**Verified.** [Four further cases](rt/raw/resolve/typed/balance-controls.csv) share 24 union bits, 196,608 original visits, 32,768 active body visits and 163,840 skipped visits. The only input change is ownership distribution among eight cells repeated four times per wave. Two orders, 384 further measured intervals, no overlaps, all final outputs exact.

**Preliminary.** [GPU time saved per dispatch](rt/raw/resolve/typed/balance.csv) in µs. The original median remains near 120 µs and the local variant's cost rises with the maximum number of records.

| Maximum per lane | MSC saved | Direct saved |
|---:|---:|---:|
| 4 | 13.76 / 13.40 | 13.90 / 14.63 |
| 8 | 11.65 / 11.60 | 10.63 / 11.58 |
| 16 | 7.61 / 7.09 | 7.36 / 7.82 |
| 24 | 2.61 / 1.82 | 2.82 / 2.92 |

**Hypothesis.** For each mask word, compare popcount of the active group OR with maximum popcount of any participating lane. This predicts much of the change here. The residual at 24 suggests effects of lane utilization or scheduling. Changing cell ownership also changes individual addresses. No counters establish the cause.

**Limits.** The current benchmark has no scene-derived inputs. No estimate of frame-time impact follows. The tested record access is stable and read-only. The [structural proof](TRAVERSAL.md) still requires checks on later collective use, nested control flow, resource aliasing, and visibility of reads. A general pass needs a justified way to establish those facts or to decline the change.
