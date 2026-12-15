# Does the spelling of a high-half read matter?

[Reproduce](REPRODUCE.md#upper-half-air) · [Native observations](SUBWORD.md) · [AIR variants](air/scripts/upper_air.py) · [Timings](air/raw/upper/effects-grouped.csv) · [Intact replays](air/raw/upper/intact/)

**Decision.** Leave the compiler unchanged. This local rewrite is useful for diagnosis and worth retesting if a real program reads many independent high halves from disjoint immutable buffers. In the retained programs the strongest replicated improvement is about 1% on two MSC Resolve shaders. Other workloads and direct AIR lose time.

## Keeping the load intact

**Source and algebra.** On a little-endian target, bitcasting a defined i32 to two i16 lanes, extracting lane one and zero-extending gives the same bits as unsigned shift by 16. All candidate loads retain their type, alignment, order, address spaces and metadata. The changed arithmetic is local to the original shift. This does not introduce a second memory operation. An additional experimental control reads directly from the upper two bytes. That control uses a fully initialized immutable buffer and has a narrower access contract.

```llvm
; Original
%upper = lshr i32 %word, 16

; Alternate
%parts = bitcast i32 %word to <2 x i16>
%hi = extractelement <2 x i16> %parts, i32 1
%upper = zext i16 %hi to i32
```

**Verified mechanics.** Start with runtime-compiled Metal from [the high-half controls](SUBWORD.md). Inspect the embedded AIR, change that expression, then reload the resulting metallib. The single-trailer MSC writer rejected the wrapper. Reuse [the earlier ballot writer](air/scripts/ballot.py) to relocate all four trailer offsets. Verify byte-identical trailing tables and the kernel ABI. The simple path now runs through two independent processes, one archiving and one requiring the archive. The direct writer is discussed below.

## Controlled pressure

**Verified.** [299 builds](air/raw/upper/structure.csv) at 13 lengths pass 598 full checks with the same inputs, complete host hashes and guards. Each lane reads a sequence of 32-bit values at stride 64 and folds the high halves in reverse. The ordering test includes a device-memory barrier. Ordinary sources are read-only, non-aliasing buffers. Volatile is a stress test. It matters because the compiler has more scheduling options on ordinary loads.

| 320 values per lane | Stock main bytes | Cast main bytes | Stock → cast f0 | Both f14 |
|---|---:|---:|---:|---:|
| Volatile with barrier | 18,956 | 18,956 | 126 → 126 | 800 |
| Ordinary with barrier | 15,832 | 14,956 | 69 → 37 | 0 |
| Ordinary without barrier | 15,826 | 14,950 | 69 → 37 | 0 |

- All 26 ordinary combinations have precisely two main bodies across eight inputs. Shifting at the load, delaying the shift, truncating and extending, pairing adjacent high halves, and identity serialization produce one body. Placing the vector extraction at either end and the direct i16 load produce the other. These are exact native hashes. They do not prove the final physical width of a bus transaction.
- Volatile variants can change native bytes, including at equal size. All seven retain identical f0 and f14 at each length. At 128 values the private frame reaches 32 bytes. At 512 it reaches 1,568. See [the limitations of these fields](PRESSURE.md).
- In the earlier [32,768-lane pilot](air/raw/upper/timer320.log) the 320-element barrier case measured 16.58 → 14.25 µs in one order and 65.00 → 65.58 in the other. The pilot is retained separately. The reason for the absolute shift is unknown.

**Preliminary timings.** [Ordered measurement](air/scripts/upper_time.py) uses the existing serial snapshot host, four variants, GPU stage timestamps, three warm rotations and 12 recorded rotations in each order. Drop the first recorded rotation, then take the median ratio of the geometric means of both vector and both shift variants in each rotation. This uses equal weighting by variant and makes two same-body controls available in ordinary trials. Compare medians across orders and barrier settings. [All 6,528 measured encoder outputs](air/raw/upper/effects.csv) passed, including guards and the pilot. Timestamp intervals did not overlap. Neighboring threadgroups reuse input cache lines.

| Ordinary loads | Values | Median change | Orders and settings favoring cast | Median absolute shift-copy / cast-copy difference |
|---|---:|---:|---:|---:|
| 131,072 lanes | 32–192 | +0.38% | 11/28 | 0.72% / 0.61% |
| 131,072 lanes | 224–512 | −4.90% | 24/24 | 1.68% / 0.95% |
| 98,304 lanes | 32–192 | +0.49% | 11/28 | 1.13% / 0.62% |
| 98,304 lanes | 224–512 | −2.70% | 21/24 | 1.54% / 0.73% |

The split at 224 was chosen **after** the first grid. The second grid changed both size order and number of lanes. These results establish a workload dependence. They cannot select a production threshold. The large volatile cases changed by a median of +0.02%.

## Checking the actual compiler paths

**Verified structural evidence.** The [265-function census](air/raw/upper/census.csv) inspects a direct i32 device load followed by the shift. A sole use means the original load has no other SSA consumer. In a split use every other consumer directly masks or truncates the low half. Everything else is shared. The liveness walk treats phi inputs as edge uses. SSA name counts are conservative exposure estimates and cannot be interpreted as allocated registers.

| Workload | Matched shifts | Sole | Split | Shared | Peak sole names in one program |
|---|---:|---:|---:|---:|---:|
| 124 Resolve, MSC | 11,601 | 1,163 | 5,928 | 4,510 | 5 |
| 124 Resolve, direct | 10,411 | 1,172 | 6,623 | 2,616 | 5 |
| 7 Gather, either path individually | 52 | 3 | 46 | 3 | 1 |
| HairOnly, MSC | 23 | 3 | 3 | 17 | 1 |
| MatMul, MSC | 0 | 0 | 0 | 0 | 0 |

**Verified.** [Bounded panel](air/scripts/upper_transfer.py) of HairOnly, 776d Gather and 9a6e, 2302, d432 Resolve. Rebuild unchanged AIR and modify sole, split or all sites. Skip duplicate site selections on Gather. The Apple verifier rejected unmodified direct 776d for a missing `air.max_device_buffers` flag. Using the existing direct LLVM writer in a separate process kept that backend’s own ABI and module flags. [All nine unchanged controls](air/raw/upper/intact/native.csv) reproduce the original native main and both metadata fields. 22 of 23 edits change the main, none reduce f0. f14 changes by at most 16 bytes. D432 is compilation-only because the typed host lacks a validated binding map.

**Verified execution and limitations.** The [six HairOnly fixtures](air/scripts/upper_hair.py) use the existing multi-light and lighting comparison runner. Both orders of each active edit produce 24 exact payload matches to the original GPU. [Four Gather profiles](air/scripts/upper_gather.py) meet the current host and input provenance checks. All 320 texture comparisons to the earlier GPU agree. The host still differs numerically on the known projection calculations. Profile 3 has 10,602 components over the relative threshold. We require GPU identity to the saved baseline for this test.

[The Resolve experiment](air/scripts/upper_resolve.py) uses six fixtures from 9a6e and five from 2302. One group for preflight, then 256 groups and a four-library panel rotated through both orders. All 264 comparisons on three surfaces matched the original CPU. A separate [duplicate control](air/scripts/upper_pair.py) runs original, candidate, unchanged rebuild, candidate. Reverse the list for the other order. Both cases per program passed another 192 comparisons. Single-use edits have limited reach. [Host visits](air/raw/upper/intact/reached.csv) count 5 of 10 such sites on 9a6e uneven and 9 of 14 on 2302 lit-uneven. All four Gather sites execute in every profile. These figures use original host blocks and direct SSA value IDs. The optimized AIR block name differs at six of the retained shifts in each Resolve. No exact MSC mapping or native issue count follows.

**Preliminary timing.** Four-library medians in the first panel use the within-rotation change from the unmodified rebuild. The additional panel compares geometric means for duplicate library pairs within each rotation. [Raw order effects](air/raw/upper/intact/resolve-summary.csv) · [Duplicate controls](air/raw/upper/intact/double-summary.csv).

| Resolve | Sole first panel | Sole duplicate panel | All first panel | All duplicate panel |
|---|---:|---:|---:|---:|
| 9a6e MSC | −0.80% | −0.89% | −1.04% | −1.04% |
| 9a6e direct | +0.08% | −0.29% | +0.37% | +0.65% |
| 2302 MSC | −0.57% | −0.76% | −0.59% | −0.34% |
| 2302 direct | +0.42% | +0.28% | +0.86% | +0.96% |

Each sole edit ran faster in all four additional MSC orders. Median absolute differences for its duplicate controls were 0.24–0.33%. Changes remain small in these synthetic conditions. On HairOnly, full coverage reversed from −0.78% to +1.26% on sole. Multi-light all regressed +1.98% and +5.46%. On Gather three of four MSC profiles reversed sign. All eight direct orders regressed, median +3.65%, despite reducing the native body by two bytes.

**Hypothesis.** The extra spelling can expose a narrower access to Apple's late compiler on ordinary reads. A different load schedule, register allocation or instruction choice could explain part of the timings. Immutable cases never needed a private frame in the synthetic grid. Do not ascribe the measured gain to eliminated spills. The experiments establish neither a profitable portable pattern nor permission to narrow accesses on volatile or atomic resources.
