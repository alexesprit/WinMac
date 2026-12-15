# A dense pass for sparse volume writes

[Reproduction](REPRODUCE.md#two-pass-gather) · [Locality evidence](VOLUME.md) · [Initial results](rt/raw/defer/original.csv) · [32 variable-depth panels](rt/raw/depth/panel-scores.csv) · [Encoder durations](rt/raw/depth/panel-stages.csv)

**Preliminary finding.** On the two tested complete Gather programs, moving two related volume writes into a dense second dispatch can reduce end-to-end GPU time while keeping the original texture layout. A second dispatch that recreates the original variable-length walks can lose the whole gain. The strongest result here is about how the GPU executes the writes. Both WinMac → MSC → edited AIR and a direct AIR path show it. No case isolates a defect in MSC. Shaders 776d and 8bbc share a very similar graph. They are distinct programs from one family.

## Unchanged textures and a new temporary resource

**Verified on the controlled inputs.** Full-grid CPU checks require unique ownership of each written column, in-bounds accesses and no cross-lane aliases. Each 8 × 4 group consumes one classification list item. The first dispatch remains a complete 1,024-group Gather program with ten output images and the same descriptors. Only experiments with a split bind additional scratch through record 319 of the synthetic heap. This is a local test assignment. The runtime would need to reserve and track its own scratch. The original pipeline remains the fallback.

[The driver](rt/scripts/defer_host.py) times a clear, the producer, encoder transition and the second dispatch in one command. The compute encoders use tracked resources. The input/output reset and snapshots are outside timing. GPU timestamps for the command must fit inside independent host clocks. We check 256-byte buffer guards, every saved record, the whole original volume including unused layers and the eight other textures. Scratch records repeat across all trials and copies. Output comparisons cover the last timed batch. Inputs are synthetic. The interval colors are checked against the actual MSC output. This tests write equivalence, not the arithmetic that derives each color.

## One late range

**Verified.** [Starting at zero](rt/scripts/defer_volume.py), write a 48-byte record holding XY, cutoff, valid bit and two colors at the output column index. A 116-group [MSL writer](rt/src/store.metal) covers 3,712 padded indices in row order. The active region is 85 × 42 within 86 × 43 × 72. Each of eight independent dispatches has 178,176 bytes of scratch before guards. Empty, first-column-only and even-column-only cases validate mixed execution. The [10-panel audit](rt/scripts/defer_suite.py) covers 41 build runs, 410 images and 328 timings.

| Synthetic panel | MSC µs | With split µs | Median paired change |
|---|---:|---:|---:|
| 776d profile 0 | 182.6 | 67.9 | −60.5% |
| 776d profile 3 | 358.2 | 188.6 | −43.4% |
| 8bbc profile 3 private | 381.5 | 225.7 | −38.6% |
| 8bbc profile 5 private | 187.8 | 150.0 | −20.2% |
| 8bbc profile 3 scattered | 1,275.2 | 182.3 | −85.6% |

**Preliminary.** Direct profile 3 also falls from 350.6 to 188.2 µs. Scattered is an intentional stress control. Applying the split to just alternating columns on profile 0 regressed to 365.6 µs. The other large caveat is that the original synthetic table left two depth parameters at zero. That suppressed an earlier loop and concentrated all 68 levels in the final loop.

## Controlled nonzero depths

**Verified.** [The screen](rt/scripts/depth_profile.py) changes only distance, scale and slope at bytes 576, 592 and 596 of synthetic table 24. It constrains the maximum transformed endpoint using scale × log2(1+slope) ≤ 1 and walks the entire host graph before a GPU run. [Thirteen grids](rt/raw/depth/776d-1024-summary.csv) cover one to five consecutive ranges per owner, 0–207,624 earlier writes out of 242,760 per texture. A partial 33-group screen overestimated the earlier share on the full profile. Every host column covers 0 through 67 once. The same six [sibling grids](rt/raw/depth/8bbc-1024-summary.csv) checked on 8bbc have the same aggregate counts.

**Preliminary.** [Encoding start + 1](rt/scripts/depth_tail.py) supports nonzero tail starts with zero as the inactive sentinel. On individual dispatches the tail-only split measured 251→194 µs for short and 370→354 for full, where only 35,136 voxels moved per output. The paired change on mid2 was +5.6%. Single commands are noisy. Do not assume the earlier zero-start improvement for arbitrary depth inputs.

## Ordered lists and the consumer experiment

**Verified on the checked graphs.** [Both loop entries](rt/scripts/span_source.py) can now append a 32-byte range with six color channels, endpoints and an alpha cutoff. A six-record limit and 16-byte header give 772,096 bytes of scratch per grid. A later range that cannot fit marks the list closed and uses the original loop. Three 32-bit words track any actual in-place writes in layers 0–67. The second encoder honors these newer values. The [one-slot case](rt/raw/depth/overflow/scores.csv) forced overflow in all 3,570 columns. It deferred 100,530 voxels per output, and retained every final byte. The controlled producer inputs do not exercise overlapping ranges. Unknown XY bounds, aliases, observable intermediate writes and external synchronization still require fallback.

**Verified negative.** [The first consumer](rt/src/spans.metal) follows each recorded range separately. It regressed on six of seven follow-up fixtures using complete batches. [Counters](rt/scripts/span_time.py) put the short producer at 198 µs and the writer at 311 µs. The initial assertion requiring disjoint encoder timestamps failed. The sampled ranges overlap by up to 0.089 µs per dispatch on those first five measured panels excluding warmup. Use the enclosing command duration. The stage tables also report overlap and time outside the union of the two intervals.

**Verified.** [Five MSL alternatives](rt/src/layers.metal) keep each original producer binary and its entire scratch buffer identical within a panel. One thread per voxel searches the records backward for the last matching range. The new grid has 116 × 68 groups with the same 32-thread shape, so neighboring X columns process the same Z. The clipped 4- and 17-layer alternatives often regress. An ordered cursor and six live records also recover much of the cost. The temporary records and final XYZ layout are unchanged.

| Fixture | First writer µs | Voxel writer µs | Stock total µs | Split total with voxel µs | Paired total change |
|---|---:|---:|---:|---:|---:|
| short | 282.0 | 44.3 | 363.6 | 233.3 | −30.1% |
| b4 | 269.3 | 36.8 | 318.3 | 144.6 | −54.1% |
| high | 130.0 | 48.1 | 294.7 | 259.6 | −12.2% |
| full | 192.6 | 66.5 | 386.9 | 375.6 | −3.7% |
| base | 79.0 | 78.3 | 637.0 | 420.6 | −35.6% |

**Preliminary.** The base run was unusually slow. Compare variants within each rotated panel. Medians of paired ratios can differ from ratios of medians. [The full audit](rt/scripts/depth_suite.py) covers 139 build runs, 1,390 surface checks and 1,330 timed samples including the tail-only, overflow and stage experiments. The effect depends on the distribution of writes and work before them. No frame-level estimate follows.

## Keeping the count in SSA and testing overlapping ranges

**Verified.** [Promote just the private count](rt/scripts/queue_promote.py) when a column belongs to one lane throughout the producer. The two count reads become three phi nodes. Keep header writes for the consumer. Homebrew LLVM 23 rejects the AIR target in this invocation, but runs `mem2reg` on a copy without the target lines. Only the integer phi placement and incoming values are taken back into typed AIR. Apple `metal-opt` agreed after renaming for both MSC programs. It rejected the independent modules over device buffer metadata. This method avoids replacing the entire module with stock LLVM output.

[Six panels](rt/raw/queue/comparisons.csv) keep the final writer fixed, use eight independent grids per command, and check the promoted version against the initial split within each backend. The records were byte-identical, including padding. **Preliminary.** The first encoder's paired median was lower in 11/12 comparisons. The end-to-end change ranged from −15.4% to +10.2%. There is no evidence here for a general policy of promoting device loads.

**Verified negative control.** [Expand the last range](rt/scripts/queue_overlap.py) to overwrite 172,105 earlier voxels per texture, while preserving the last color and alpha test. The CPU reconstructs expected pixels from the original tail and the independently enumerated thresholds. For a [one-slot list](rt/raw/queue/overlap1/delta.csv), removing just the overflow mask updates made 1,094,478 and 388,140 bytes wrong on each path. With protection both paths were exact. With [room for six](rt/raw/queue/overlap6/delta.csv), all writers reproduced the new expected result. This test uses the original memory count and modified synthetic bounds.

**Preliminary.** Eight more panels ran a single grid per command. The whole GPU duration includes scratch clear, both dispatches and their transition. Compare promoted split with unsplit on the same route. All 400 image checks passed and the two record buffers matched for each fixture. Median paired change in ten rounds follows.

| Program and depth | List | MSC | Direct |
|---|---|---:|---:|
| 776d curve | row | −33.8% | −26.8% |
| 776d high2 | row | −19.8% | −9.6% |
| 776d units | row | −18.8% | −18.9% |
| 8bbc mix | row | −17.7% | −37.7% |
| 8bbc short | Morton | +3.7% | −10.0% |
| 8bbc full | column | −29.9% | −0.4% |
| 776d high | random | −71.8% | −71.3% |
| 8bbc base | row | −21.8% | −31.6% |

The control with the unchanged shader plus clear and an empty writer ranged from −8% to +37%. The synthetic random case stresses store locality. No evidence establishes the game's distribution. In one trial of `once-curve` the outside wall bracket exceeded the timestamp sample interval by 301 µs. [The audit](rt/scripts/queue_results.py) retains that trial, checks that the GPU and CPU sample times coincide exactly, and checks stage containment and total duration. All 640 measured command times remain in the two panels of six and eight fixtures.
