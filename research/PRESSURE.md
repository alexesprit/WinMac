# Private storage and register pressure on M5 Pro

[Reproduction](REPRODUCE.md#private-storage-and-load-order) · [Predictions and hardware checks](agx/raw/meta/) · [Synthetic source](agx/scripts/meta_trials.py) · [Slot detector](agx/scripts/spill_view.py)

**Result.** We can diagnose some pressure effects without a working general disassembler. A private storage field in device archives tracks both declared private arrays and excess live 32-bit values. Controlled substitutions also expose a first-use versus final-use distinction in spill reads. Exposure is high among the retained Resolve and Gather programs. The most dramatic scheduling win required ordered volatile accesses. It does not justify reordering ordinary loads.

## What the metadata measures

[Apple's compute talk](https://developer.apple.com/videos/play/tech-talks/10580/) discusses spills and occupancy. The public [pipeline limit](https://developer.apple.com/documentation/metal/mtlcomputepipelinedescriptor/maxtotalthreadsperthreadgroup) does not give the register count. [metal-profiler](https://github.com/imperatormk/metal-profiler/tree/45decf505ccb469267a5872066f4b0ba1d863484) estimates occupancy from decoded liveness. We cannot rely on its G17S instruction coverage. This study uses [table positions](agx/scripts/meta.py) in `__GPU_METADATA`, reading the root vtable, following field 0, then reading 32-bit entries by field number. `side2` follows root field 3 instead. Byte offsets move with table layout. These names and interpretations are local to this study.

**Verified experimentally.** [409 synthetic programs](agx/raw/meta/checks.csv), including [164 predictions fixed before compiling](agx/raw/meta/predicted.csv). Every GPU result and guard matched the CPU and all specified predictions held.

- All 33 shared arrays have `f28` equal to source bytes rounded up to four, `side2 = f28/4`. Metal reports the 16-byte aligned length. The private controls have zero in these fields.
- Dynamically indexed private arrays of uint or ushort above 64 bytes have `f14 = f41 = align16(bytes + 4)`. Shorter arrays have zero. With uchar, lengths above one already show this frame. This threshold is specific to the tested access pattern.
- No array is declared in the live-value experiment. Load N independent 32-bit words, then stream them in reverse through a serial XOR and multiply. In all 80 uint cases `f0 = min(N+2,126)`. The first nonzero `f14` is at 125. Above 124 the value fits `align16(4 × (N−124) + 4)`. With 16-bit locals and the same 32-bit inputs the threshold is 249, with `align16(2 × (N−248))` thereafter. The simple half-density formula for `f0` missed 41 of the first 52 ushort tests, so the held-out predictions omit it.

**Interpretation.** `f0` is consistent with a 32-bit register allocation measure and `f14` with a per-thread private frame including spills. A private array can allocate storage with low `f0`. Frame size alone does not measure executed memory accesses, stalls, concurrency or occupancy. The field difference in [d013](OFFLINE-ARCHIVES.md) corresponds to 1,680 vs 1,696 bytes in this view.

## Slot access and last use

**Verified experimentally.** The public Mesa AGX2 XML byte gates for stack operations are absent at every even offset in the sampled high-pressure controls. A dynamically rotated array plus one fixed private uint access yields a local template. Let `v = k+1` where k is the array index. For automatic spills v starts at zero. In these templates the low-to-high bits of v map to the following bit positions, little endian from the first byte of the window.

| Access | Bytes | Positions |
|---|---:|---|
| Short read, v below 64 | 4 | 9–14 |
| Long read | 8 | 9, 27, 28, 25, 30, 31, 29, 49, 62, 36, 39 |
| Write | 8 | 4, 59, 60, 7, 61, 23, 19, 20, 62, 35, 36 |

[78 calibration examples and 128 held-out predictions](agx/raw/meta/idx-predictions.csv) reconstruct the full bodies in these layouts. [128 substitutions](agx/raw/meta/idx-swaps.csv) using the original source function, a strict lookup and a fresh process changed all 64 answers each time. All matched the new compiler-generated donor and host model. Control windows include register and scheduling fields. This is local evidence for an address operand. Arbitrary neighboring boundaries remain unknown.

**Verified independently.** [The pilot](agx/raw/meta/spill-pilot.csv) exchanged two equal-context reads from scalar spills. All 64 hashes matched the corresponding input permutation. Exchanging the writes had the same effect. Swapping both restored every output. [78 more permutations](agx/raw/meta/spill-round.csv) across six pressure levels all agreed.

**Important negative and correction.** Reusing the read of slot 1 instead of reading slot 0 failed on all 64 lanes. The result exactly matched a zero last operand. [Two live uses](agx/raw/meta/reuse-pilot.csv) revealed a one-bit difference at position 34 in an eight-byte read form. [Replacing just that earlier read](agx/raw/meta/keep-pilot.csv) with its compiler-emitted earlier-use equivalent changed exactly one bit in the entire duplicate archive. All 64 repeated values were now correct. [40 additional controls](agx/raw/meta/keep-more.csv) preserved the originals when clearing the bit alone and delivered the expected repeated values on paired changes. This supports a last-use interpretation in these layouts. It does not establish why a repeated read after the final use returned zero.

## Transfer to real programs

**Verified byte and field counts, preliminary interpretation.** Freeze an eight-byte scalar pattern from 56 pressure controls. Also require exact non-slot context in a separate narrow column. Candidate offsets are tested against the frame after the search. One loose pattern matched six false writes on MatMul and was rejected. The final patterns had no overlaps or out-of-range addresses. Of 1,510 synthetic objects with zero frame, none matched. All 17 held-out uint pressure positives matched. **All 14 held-out ushort positives missed.** Dynamic private arrays and other layouts can be invisible too.

| [Retained programs](agx/raw/meta/scan-originals.csv) | Nonzero frame | Median nonzero bytes | Any candidate | Exact tested context |
|---|---:|---:|---:|---:|
| Resolve MSC | 87/124 | 1,600 | 87 | 73 |
| Resolve direct | 87/124 | 1,648 | 86 | 79 |
| Gather MSC | 7/7 | 416 | 7 | 3 |
| Gather direct | 7/7 | 416 | 7 | 2 |

Across [4,703 local variants](agx/raw/meta/scan-retained.csv), deduplicating by main gives [1,905 bodies](agx/raw/meta/transfer.csv). Of 1,059 with nonzero frames, 1,054 have a candidate and 861 have a tested context. None of the 846 zero-frame bodies has either. Every nonzero frame has `f0=126` here. HairOnly original versus coloring shows 368→352 private bytes, with 1,512→1,536 shared bytes. Original and signed-select MatMul both show zero private bytes. Exact-context matches are still candidate sites in unfamiliar programs. Do not convert static counts into memory bandwidth.

## Cost and transfer limit

**Verified setup.** [112 embedded AIR records](agx/raw/meta/ordered/schedule-ir.csv) retain the intended load count, [addresses and order](agx/raw/meta/ordered/indices.csv). Timed 32,768 lanes per dispatch, 64 threads per group and 64-word strides. The input regions overlap between neighboring groups, deliberately making this a cache-friendly probe. The first attempt with independent buffers had 169 overlapping adjacent intervals. Discard its latency results. A shared output with GPU snapshots between encoders yielded [2,688 ordered intervals](agx/raw/meta/ordered/orders.csv) and every output and guard matched the host. Each panel warms three rotations and discards the first recorded rotation. Eleven samples per schedule in each order.

| 320 words per lane | Original µs | Alternative µs | Original → alternative frame bytes |
|---|---:|---:|---:|
| [Volatile, reads in first-use order](agx/raw/meta/ordered/normal-512.csv) | 102.63 / 103.58 | 20.71 / 22.71 | 800 → 0 |
| [Ordinary reads, same change](agx/raw/meta/ordered/pure-512.csv) | 27.92 / 17.29 | 23.58 / 19.33 | 0 → 0 |
| [Ordinary, no barrier](agx/raw/meta/ordered/free-512.csv) | 22.04 / 18.96 | 21.96 / 21.08 | 0 → 0 |
| [Volatile, same order, ushort locals](agx/raw/meta/ordered/narrow-512.csv) | 106.04 / 109.29 | 40.33 / 34.04 | 800 → 144 |

**Preliminary.** The ordered volatile case is an experimental stressor. These are separately authored programs. A compiler cannot freely permute volatile accesses. Removing volatile changed the native main only in the seven ascending-order cases and eliminated the frame throughout. At 64 words the reverse-order volatile variant regressed slightly. The last row uses the same uint loads on both sides with every input constrained to 16 bits. The promising generic question is whether high-pressure values have an independent proof of narrow range. Do not apply a global scheduling, storage or arithmetic narrowing rule.
