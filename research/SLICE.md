# A Resolve inner loop on synthetic data

[Commands](REPRODUCE.md#isolated-resolve-arithmetic) · [Eligibility](TRAVERSAL.md) · [Numerical summary](rt/raw/slice-host.csv) · [Cross-run audit](rt/raw/slice-results.csv)

**Scope.** The previous [mask model](TRAVERSAL.md) demonstrated why a per-lane ownership test matters. Here the arithmetic is an actual 21-block loop from the local 9a6e Resolve conversion. All external values and storage are synthetic. This measures the isolated loop, with no rendering, ray queries, textures or later collectives. Its register pressure, control flow and timing cannot stand in for the complete shader.

## What ran

**Verified.** [Extraction](rt/scripts/slice_build.py) uses the same MSC kernel wrapper as the model, replacing the body. The original module is pinned by SHA-256. The inner loop through its three exit phis and outer group increment was reprinted by Apple's typed LLVM tools. All 2,401 lines from the pair of OR calls through the outer comparison agree after naming SSA temporaries and removing printer comments. There are eight mask words per thread, three carried payload words initially zero and four synthetic scalar inputs. A fourth output word records the thread ID. An escape through the safety exit would fail this check.

**Verified.** [The address check](rt/scripts/slice_memory.py) parses integer address expressions and enumerates their domains. The first eight bits in group zero would cause a negative displacement. The wrapper clears them before the OR and never requests those records. Of 70 scalar loads, 65 address 512-byte records using an index from 8 to 255, four address a second table using only the low nine bits of one fetched word, and one loads at offset 1,804. All 18,169 tested addresses satisfy bounds and declared alignment. [Per-load ranges](rt/raw/slice-loads.csv) include the last possible byte in the secondary region through a four-byte load at 8,188.

**Source and verified.** Metal index 0 supplies five 24-byte records. They point at the masks, 128 KiB record area, output, 8 KiB secondary area and 4 KiB constant area. The three areas are non-overlapping slices of one buffer. Indices 1 and 2 hold unused sampler and root placeholders. [The runner](rt/scripts/slice_run.py) reuses the earlier harness with explicit resource residency, strict archive reload, 64-thread groups and 32-wide execution. Standard trials dispatch 8,192 threads once per timed command buffer. There are 12 rotated samples after a warmup in each submission order. Clock changes affect the first case. The output and 64 guard words are checked on every repetition and saved once per case and variant.

## Correctness and sensitivity

**Verified.** [Host driver](rt/src/slice_cpu.cpp) scans all record IDs directly in increasing order. The [per-record function](rt/scripts/slice_cpu.py) uses the same arithmetic IR with host half conversion, FMA, square root, reciprocal square root, clamp and extrema. This independently tests bit traversal and intrinsic execution. It cannot validate an error shared in the arithmetic itself. The maximum error is |GPU − CPU| / max(1, |CPU|). No non-finite payloads occurred in the four reference suites.

| Table | Nested iterations on CPU | Switch arms visited | Exact words out of 294,912 | Max error |
|---|---:|---:|---:|---:|
| Unit floats | 103,592,492 | 1 | 240,774 | 6.55 × 10⁻⁶ |
| Rotate high two type bits | 103,592,492 | 4 | 222,329 | 2.39 × 10⁻⁶ |
| Also cap count at 15 | 10,485,639 | 4 | 220,199 | 2.39 × 10⁻⁶ |
| Also cap count at 3 | 990,134 | 4 | 220,682 | 2.37 × 10⁻⁶ |

Each suite has 5,583,404 record visits. The high byte at record offset 60 controls the nested loop. Using only floats in [0,1) gave consistently large counts. The controlled tables change the type bits at offset 24 and the count byte without disturbing the other bytes. No distribution is asserted to be representative.

**Verified negative.** The original 512-thread pilot's `wrong` variant forced only the ownership branch. The same test still fed nine other instructions, and its outputs agreed on this fixture. Forcing the predicate at its definition in the union variant (`unguarded`) instead changed 1,320,070 words over four paired suites. All 1,632 positive comparisons in ten paired experiments agreed exactly with their corresponding union baseline. [Audit](rt/scripts/slice_audit.py) checks the run order, all inputs, CPU results, native body hashes, thread IDs and consistency across runs.

## A density rule has a cost model problem

**Preliminary.** Let U be the population of the SIMD OR and M the maximum per-lane population. A wave-uniform decision can use the lane mask for sparse groups and the union otherwise. All candidates drop the first-lane broadcast. The original branch and bit order are retained. The generic [AIR rule](rt/scripts/mask_density.py) generated the same archived main for U > 2M as the earlier one-off edit. Its conservative variant uses U > 3M and M ≤ 4. Selected GPU medians in µs per dispatch, forward / reverse, from [mixed](rt/raw/slice-cap.csv) and [short](rt/raw/slice-cap4.csv) trials follow.

| Synthetic masks and count | Original | U > 2M | U > 3M and M ≤ 4 |
|---|---:|---:|---:|
| Two random bits, long | 545.56 / 538.96 | 134.25 / 134.65 | 135.60 / 135.13 |
| Independent dense, long | 618.10 / 605.60 | 602.02 / 603.52 | 604.27 / 605.38 |
| Dense or single bit by wave, long | 558.23 / 549.50 | 473.63 / 469.44 | 472.92 / 472.08 |
| AND of three hashes, long | 607.42 / 596.10 | 432.02 / 427.71 | 595.15 / 598.02 |
| Two random bits, short | 81.63 / 90.60 | 30.29 / 30.65 | 30.19 / 30.54 |
| Independent dense, short | 132.85 / 133.10 | 130.69 / 130.69 | 131.08 / 131.00 |

**Preliminary counterexample.** In [fixed-population trials](rt/raw/slice-full.csv), 4,096 threads cover every bit of every word before the first-byte filter. At 14 bits per lane the two-times rule lost 32–35% with long counts and saved about 34% [with short counts](rt/raw/slice-full4.csv). In [partial overlaps](rt/raw/slice-part16.csv), 11 of 31 bits cost about 20% more under the same rule. Three times the longest, capped at eight, also lost about 10% at 8 of 27. Capping at four was selected after observing the data. It misses some wins. There is no proven universal threshold.

**Hypothesis.** Reducing the number of mask iterations can put different record types, table offsets and different nested trip counts into the same SIMD issue group. Long and imbalanced inner work can offset the savings. Hardware counters to separate divergence, cache effects and occupancy are unavailable. Seek actual per-wave masks, record types and nested counts before evaluating a deployment policy. Keep downstream reconvergence, invariant views and data validity as separate requirements.

## Applying the same rule to the profile

**Verified compile only.** [Density panel](rt/scripts/density_panel.py) independently selected the same 85 loops in 53 of 131 input AIRs. It inserts the capped rule with convergent OR and max operations. Each edited library reprinted with the expected call counts and predecessor edges and passed strict archive lookup at its original group shape. Archived mains changed by −808 to +1,736 bytes, median +22, with 34 larger. [Hashes and sizes](rt/raw/density-native.csv) are for diagnosis. We did not execute any of these full shaders.
