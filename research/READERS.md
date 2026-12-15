# When a typed UAV is only read

[Device results](replay/raw/shapes/srv/medians.csv) · [Reverse](replay/raw/shapes/srv-rev/medians.csv) · [Archive hashes](msc/raw/reader-main.csv) · [Commands](REPRODUCE.md#typed-reader-experiment) · [Matrix contract](SHAPES.md)

## Why the barrier count changes

**Source.** In the original [WinMac buffer lowering](../crates/winmac-shader/src/emit/lower/buffer.rs#L411) even an ordinary typed load receives the UAV bit if its descriptor was declared as a UAV. In these three programs WinMac annotates all three views as read-write, including two used only on loads. Changing the group synchronization flag does not address this choice.

**Verified.** First we edited the AIR of the tagged half-use compiler. In [one order](replay/raw/shapes/fence/medians.csv) and [reverse](replay/raw/shapes/fence-rev/medians.csv), id reserialized unchanged calls, rf removed fences on input handles only, cf on the output only, and af on both. These interventions are justified here by the controlled resource ranges, single-owner output and serialized dispatches. All 336 validations matched the baseline. The id archives matched unedited mains. **Preliminary.** At 115 × 32 × 3 the input-only intervention changed 15.10/15.09 to 10.08/10.13 µs. Removing only output fences gave 13.28/13.21 and removing both gave 8.37/8.36. There was a common slowdown on the first M53 pass, including the unchanged control. We chose the read-only case to pursue a compiler proof.

**Source.** The [private prototype](msc/src/readers.inc) reuses the [single-table resource proof](msc/src/study_scope.rs). It requires known four-dword descriptor origins and rejects dynamic addressing, unsupported effects, unrecognized cache flags, coherent accesses and uncertain layouts. Any store through a slot anywhere in the program rules it out as a reader. It is restricted to compute. The [lowering hook](msc/scripts/readers.py) requests an SRV on qualifying typed loads. It explicitly requires disjoint, valid, immutable views. Changing a DXIL resource annotation is not by itself a guarantee of resource compatibility on any other API. The test targets MSC with the local Metal binding scheme.

## What changed with a real DXIL intervention

**Verified.** With the hook off the three DXIL outputs match tagged. With it on two annotations change from 4106 to 10 on each. DXC and MSC accept them. The original typed read/write counts stay 12/4, 72/16 and 12/4. MSC reduces the texture fences from 12/72/12 to 4/16/4 and changes the final argument of the input read from 3 to 0. The [isolated argument change](msc/scripts/reader_test.py) on rf (rf0) yields identical archived main bytes in all three. SRV matches the whole R16 rf main. Each vector build has eight differing byte positions relative to rf. Equal size alone would have missed that distinction.

**Verified.** All 432 output comparisons, including one and three chained calls, special values, and separate allocations, matched translated stock. **Preliminary.** Median µs per serial dispatch over eleven rotated trials of 40. Two orders shown. Tagged still uses the original resource annotations.

| M × K × N | Tagged | Tagged + SRV | Prior MSL |
|---|---:|---:|---:|
| 200 × 128 × 128 | 15.88 / 15.88 | 14.86 / 14.84 | 10.23 / 10.18 |
| 53 × 32 × 3 | 14.92 / 14.80 | 10.04 / 10.01 | 6.43 / 6.43 |
| 115 × 32 × 3 | 15.03 / 15.14 | 10.25 / 10.23 | 6.49 / 6.51 |
| 53 × 32 × 32 | 7.72 / 7.66 | 7.25 / 7.25 | 5.15 / 5.10 |

**Verified, compile only.** Comparing [770 final outputs](msc/raw/reader-census.csv) against known disabled hashes gave 13 changes, including the 16×16 example. Both 8×8 cases are additional inputs outside this panel. 734 programs failed the layout restriction, including all 131 Resolve and Gather shaders. For [the other 12 changed pairs](msc/raw/reader-stats.csv) both sides passed strict pipeline lookup with unchanged execution width and threadgroup allocation. Their aggregate 126 reads and 74 writes remained, with 126 → 19 fences. No unqualified program in this panel was dispatched.

## Binding is part of the optimization

**Verified.** The [guarded experiment](replay/src/shape_guard.h) examines the runner's actual shared allocations, root, heap, raw parameter pointer, metadata and formats before choosing the optimized pipeline. It accepts an A subview at offset 256 and independent allocations. It rejects shared allocations conservatively, including some disjoint active ranges used in the earlier controlled trials. [63 decisions](replay/raw/shapes/guard/decisions.csv) selected the SRV variant 27 times and fell back to tagged 36 times, including nine true single-group overlaps. The three table slots 0, 39 and 4096 all worked. Eleven invalid-record controls per accepted combination failed closed, 297 total. All 189 GPU results matched the stock output. The corruptions affected only temporary CPU validation records.

**Limitations and next step.** The guard is specific to the runner's ownership and descriptor setup. It does not handle mutable tables, aliased heaps or arbitrary resource reinterpretation. Generalizing this requires trustworthy producer-side allocation and alias information and a distinct pipeline cache key. A conservative fallback can erase the gain when A and C share a larger allocation. No timing includes runtime guard or cache costs. Keep this optimization opt-in.
