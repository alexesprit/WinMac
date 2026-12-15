# From a live atomic classifier to a complete Gather

[Previous list-order experiments](SPARSE.md) · [Host model](FAMILY.md) · [Commands](REPRODUCE.md#classification-and-indirect-gather) · [Local tables](rt/raw/classification/)

## Evidence for a producer

**Verified on archived input.** A name-based scan of 2,682 registered compute programs found 32 Gather variants and 92 related names. Six similarly named `CS_ClassifyTiles` programs pack the second coordinate at bit 16. Gather takes it from bit 8. A separate [scan of live buffer stores](rt/scripts/store_candidates.py) examined 25,680 payloads across all 1,490 compute programs with AMD buffer stores in the retained census. It searched for two fields combined by addition or bitwise operations, and an atomic return value feeding the index. With depth limits of five and ten instructions, respectively, 115 hashes have a possible eight-bit shift, and 26 also have an atomic index. At most one edge to each operation left **one program** and four stores. These are the two format branches on each of two outputs of `CS_ClassifyRayTiles` (690e). This is a structural screen with possible false negatives, including separate packing, shared memory and prepacked values.

[Live graph coverage](rt/raw/classification/graphs-all.csv) is 2,669 of 2,682, including all 635 keys in the historical cost table. The [first sweep](rt/raw/classification/registered.csv) reused 248 existing graphs. Two extra exports required a type for anonymous compare-exchange results. One used the descriptor-as-data option set by [the Mac launcher](../tools/macos/play-main-mac.sh). The remaining 13 shadow-tracing variants failed in WinMac's [lane-mask join](../crates/winmac-shader/src/emit/lower.rs). They have no recorded cost here. These exports use the study options, which do not reconstruct every per-program runtime override.

**Source analysis with solver checks.** Using the study's fixed root table, heap indices are local to each dispatch.

| Producer operation | Checked consumer property |
|---|---|
| One 8 × 4 group, leader at logical lane 0 | One group of the same shape for each selected list entry |
| Counters at slots 281 and 278, add 1 at byte `32 * class` | Use X group ID as the ordinal in the selected class |
| Write slot 280 or 279 at `W * H * class + old_count` | Read slot 273 at `W * H * class + groupX` |
| Dimensions in raw slot 117 at bytes 2416, 2420 | Same words except class 0 which needs no base |
| `payload << 16 \| y << 8 \| x` | Low two bytes select the tile origin scaled by 8 and 4 |

[Z3 expressions](rt/scripts/class_relation.py) track the selected integer values in each graph. All 34 mismatch queries were unsatisfiable. [Negative controls](rt/scripts/class_witness.py) found 68 counterexamples and rejected 32 extra group-ID uses. These are limited bit-vector properties. They assume a single 32-lane SIMD group, identical typed payload bits, valid dimension words and representable coordinates. The mapping in the table does not establish which resource the game binds. The second list has its own class expression and a conditional append.

**Verified compile holdout.** The original WinMac emitter, MSC and direct AIR backend accept the classifier and all 25 additional Gather variants. All DX operation multisets and root blobs match the corresponding live graphs. The [existing volume pass](rt/scripts/family_check.py) accepts all 50 new consumer AIR modules without a rule change. Strict M5 reload and binding reflection pass for the 52 original and 50 modified libraries. The 25 untimed variants have no extrapolated speed or correctness result.

## Synthetic resources, real dispatches

**Verified.** [Classifier fixtures](rt/src/class_inputs.hpp) include a 31 × 17 odd grid, 32 × 32 grids, contiguous and scattered sublists, a one-group control and a two-entry bucket. [The CPU interpreter](rt/scripts/class_model.py) checks 13,840 groups on 15 inputs, including every raw address and texture coordinate. A separately specified class formula checks the primary assignments. On GPU, [150 classifier dispatches](rt/raw/classification/producer/device.csv) agree on 184,630 full records by class including the four distinct upper-half values on the secondary stream. Both counters, their padding, unwritten keys and guard areas pass. The primary high half stays zero in these fixtures.

**Verified ordering.** On ten full primary class-18 runs there were ten distinct order hashes. The median mean Manhattan distance between consecutive tiles was 13.185 tiles, and about 0.5% were immediate right neighbors. This demonstrates disorder with the retained classifier on synthetic data. It does not measure a scene's distribution.

**Verified shared texture.** [Fixed-order link](rt/scripts/class_link.py) binds the actual classifier output view directly at consumer index 273. The first dispatch runs once outside timing. All paths share the resulting list, W and H, with independent synthetic bindings for the remaining resources. Use an auxiliary heap for the ordered output, preserving every 32-bit word, and compare an identically rebound copy-only control. Every protected range, unused element and frame of the scratch list is checked. Each build's last ten output textures are checked against the spatial subset of a previously verified GPU reference. A full backing check includes all 32 buckets in both lists. All **840** final surface checks passed.

**Preliminary paired evidence.** Across four full 1,024-group [panels](rt/raw/classification/link/results.csv), column ranking cut time 43–59% and deferring volume stores cut it 49–70%. These timings exclude classification. In a mixed 560-entry panel the reductions were 24% and 25%. At 80 entries the same methods cost 1% and 18%. Compare within a panel. Device timing varied significantly during these short runs.

## Fresh GPU classification and indirect dispatch

**Verified.** [The timed command](rt/scripts/class_indirect.py) initializes two 1,024-byte counter arrays on the GPU with X at zero and Y/Z at one. The same original classifier fills X and the two lists. Consumers use the reservation counter at the selected class as the three dispatch arguments. Copy and rank controls read X from that buffer. There is no CPU feedback inside the command. Unrelated input setup, host poison initialization and output resets precede timing. Each command recomputes one selected class use, so its classifier cost is not amortized over other classes. Readback validates both lists including sentinels, counter padding and full payloads. All 443,976 selected entries across 1,092 commands passed. The final snapshots add 840 matching surfaces.

**Preliminary GPU results.** [Twelve paired rotations](rt/raw/classification/indirect/results.csv) per case after warmup. Negative percentages mean faster. Baseline is the same compiled consumer route on the unmodified list. Each build receives a new permutation, with membership checked each time. A and C designate MSC and direct AIR respectively. Times are median command GPU µs. The percentages are medians of paired differences.

| Class | Producer to consumer | Entries | Original | Copy | Column rank | Deferred write |
|---|---|---:|---:|---:|---:|---:|
| 18 | A → A | 1,024 | 1,968 | −7% | −53% | −55% |
| 19 | C → C | 1,024 | 2,002 | −1% | −44% | −51% |
| 2 | A → C | 1,024 | 964 | −5% | −56% | −60% |
| 16 | C → A | 1,024 | 2,040 | 0% | −55% | −69% |
| 18 mixed | A → A | 560 | 1,129 | −8% | −31% | −35% |
| 19 band | A → A | 256 | 352 | +1% | +1% | +5% |
| 17 secondary | C → C | 192 | 458 | −1% | −6% | +1% |
| 19 mixed | C → C | 80 | 392 | +2% | +2% | +17% |

All 48 full-grid pairs favored each optimization. The copy control and variation in absolute times make the smaller effects hard to interpret. The original route has different clock and activity conditions between panels. The standalone producer measured little compared with the largest consumers. All tests have the checked synthetic depth distribution, 32 × 32 maximum grid and unique owners from the prior study. Neither dispatch order nor the value of sorting in a live workload has been observed.

### Fixed versus indirect control

**Verified negative.** [Class dispatch controls](rt/scripts/class_dispatch.py) use one shared consumer PSO per job. Set the known count on the CPU, supply it in a preset indirect buffer or use the classifier counter. Repeat all three using one encoder with a memory barrier. All 624 commands and 480 final surface checks passed. On the two-entry fixture, split encoders measured 243.04, 244.44 and 242.92 µs for the consumer. On the 18-entry fixture they measured 61.71, 61.79 and 61.75. The initially surprising 240 µs interval occurs with a known count too. [The comparisons](rt/raw/classification/dispatch/results.csv) give no consistent advantage to changing the dispatch interface. Absolute GPU times vary, and the source of that variation is unresolved.

## One classifier and seven consumers

**Verified.** [The seven-consumer harness](rt/scripts/many_device.py) dispatches the intact classifier once and reads seven indirect counts at the assumed argument offsets. The resource *shapes* of ordinal 19 contain those of the other six. The synthetic resources agree on common slots, with distinct static sampler layouts at indices 6 and 7. Class ordinals 0, 1, 2, 16, 17, 18 and 19 write the same ten physical textures. All 32 counters and both complete classifier outputs are compared to the host. Empty classes issue a zero-X indirect dispatch. The [six inputs](rt/src/class_many.hpp) change sampled texture values to control geometry without changing the classifier.

For the shared pass, clear 772,096 bytes once, emit ranges from the seven consumers into one buffer and write both volumes with a single adjacent-X encoder at the end. This requires no output to be consumed in between. In a competing approach, the [rank kernel](rt/src/many_rank.metal) processes seven lists in parallel and feeds the original consumers. A separate test covers 480 class inputs across three extents. Duplicates and bad coordinates copy through unchanged. Oversized counts are reported without writing and require caller rejection before any consumer. In the linked trials each list is bounded by construction. The sorter alone cannot authorize arbitrary indirect draws.

[Reference model](rt/scripts/many_model.py) assigns exactly 1,024 unique tiles and 3,570 distinct column owners to each configuration. The host combines matched source regions from independent full-grid GPU runs. Compare all ten complete surfaces on both warmup and last rotation, including initial poison in unwritten positions. Reconstruct all 12,528 interval records for each split path. [Ordinary runs](rt/raw/classification/many/results.csv) and [queued rotations](rt/raw/classification/many/burst/results.csv) together verified 1,872 complete commands with 13,104 indirect calls, 1,916,928 active input records and 2,880 surface checks. The queued test submits a full rotation before CPU verification, with independent GPU snapshots outside each timed command.

**Preliminary paired medians from the queued test.** Negative is faster. Both input preparation and snapshot copies are outside timing. The reset of both counter headers, classification, all seven indirect dispatches, optional range clear and all optional compute stages are inside timing. Each method was compared with its route's stock shaders. Ordering only large classes uses the experimental threshold of 512 entries and copies all other active lists.

| Spatial distribution | Counts | MSC stock µs | MSC column | MSC ≥512 | MSC split | Direct stock µs | Direct split |
|---|---|---:|---:|---:|---:|---:|---:|
| Contiguous rows | 148 + 6 × 146 | 488 | +21% | +12% | −5% | 530 | −11% |
| Interleaved | 148 + 6 × 146 | 817 | +1% | +2% | −45% | 821 | −37% |
| Scattered majority | 640 + 6 × 64 | 733 | −16% | −17% | −37% | 718 | −37% |
| Banded majority | 640 + 6 × 64 | 620 | −28% | −27% | −29% | 618 | −28% |
| Single | 1,024 | 553 | −49% | −52% | −59% | 621 | −63% |
| Four classes | 448 + 384 + 128 + 64 | 401 | −5% | 0% | −20% | 395 | −20% |

**Decision.** The strongest option in these inputs is to share a deferred pass across independent classes. Sorting is a smaller intervention if modifying shader code is undesirable, but it did little for the interleaved near-equal lists. The contiguous split result is weak with seven of twelve wins on each route. Interleaved and row cases have matching counts but different tile sets per class. They test distribution, not a pure change in issue order. The [fixed-membership tests](SPARSE.md) isolate issue order. These measurements supply no estimate of the improvement in a captured scene.
