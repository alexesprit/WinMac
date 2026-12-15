# Recovering per-lane texture width

[Reproduce](REPRODUCE.md#texture-width) · [Compiler guard](rt/src/water_proof.inc) · [Six-path test](rt/scripts/water_paths.py) · [Resolve inputs](rt/scripts/water_cases.py) · [Timing comparisons](rt/raw/water/deltas.csv) · [Audit](rt/scripts/water_audit.sh)

**Recommendation.** Teach WinMac's existing descriptor loop analysis about this narrow use of a descriptor as data. An optimization in the resource tracker reaches both the reference path and the [direct backend](RT-SSA.md). Keep the proof conditional. The benefit depends on the distribution of indices within a wave. Production safety and the frequency of this case in actual scenes remain open.

## How this emerged

**Source.** After [local traversal](SSA-MASK.md), the next reachable first-lane operations in complete Resolve 9a6e were b1342 and b1344 in WinMac's exported graph. Both group lanes by the same index. In the original program at offsets 97552 and 97616 the corresponding blocks are 870 and 872. Each selects the first remaining index, restricts EXEC to equal indices, reads eight scalar descriptor words and retries for the unserved lanes. The first extracts a vector width with `v_alignbit_b32`. The second has a scalar bitfield extraction. [Tracing](rt/scripts/water_emit.py) puts the first repeated selection upstream of MSC.

[resource.rs](../crates/winmac-shader/src/resource.rs#L280) already recognizes vector image accesses. The width block has no image instruction. [descriptor_data](../crates/winmac-shader/src/emit/lower.rs#L5320) recovers the kind from another access and synthesizes descriptor words using a dimensions query. Kind 1 maps to a 2D view with height one here. The width-minus-one bits straddle words 1 and 2. The second extraction reads bits 12–15 of word 3. In this translation they are zero because the base is 0xFAC, the type starts at bit 28 and the highest mip starts at bit 16. The original resource's base mip is unknown.

**Verified.** Editing only the first broadcast to its per-lane source in both AIR versions removes the expensive repeat. The second-only edit gives byte-identical archived mains to stock. Editing both produces the same mains as width alone. A no-op round trip matches stock. These controls and the [mip variation](rt/scripts/water_final.py) explain why two visible broadcasts present one useful target. The prototype leaves the scalar case alone.

## Guard and counterexample

**Source.** [The opt-in extension](rt/src/water_select.inc) uses the original resource and control-flow analyses. It accepts a six-instruction Wave32 compute self-loop with an exact load, matching equality, address and extraction, a one-dimensional read of that same view and private scalar values. It rejects the destination feeding the selector, escaping descriptor values and conflicting consumers. The [retry test](msc/src/inner_retry.inc) requires both incoming and loop-carried masks to agree. The original emitter then selects each lane's own offset, suppresses the grouping compare and marks the heap handle nonuniform. No hash enters this decision.

**Verified negative.** A synthetic retry reading a different saved mask slipped through the inherited membership check in the first prototype. A [32-bit model](rt/scripts/water_rerun.py) with two or more distinct keys alternates between the first two groups through the 34-step cap. The malformed control was never dispatched. With the stronger check, [one positive and eleven rejected mutations](rt/src/water_controls.rs) and all 36 filtered resource tests passed. All 132 retained DXIL, symbolic graph, layout and root product sets matched the original experiment after tightening. The counterexample concerns the admission test. We have no evidence of this malformed retry in the retained programs.

## Device experiments

**Verified.** Use [synthetic code](rt/src/water_controls.rs) assembled from WinMac GFX10 test helpers with one grouped width query and a separate indexed texture load. All six routes read the same indirect table pointer, 24-byte descriptor records at buffer 0, root at buffer 2 and one output. The [MSL](rt/src/water.metal) explicitly mirrors this layout. Each lane packs a tag that identifies both texture and coordinate with width minus one. The 32 textures have widths 32–16,384, including values immediately either side of powers of two. The pilot, 65,536 and 1,048,576 invocations all matched exact words and the 64-word guard across all paths. There were 1,152 dispatches at each larger size.

**Preliminary.** Medians of 16 command-buffer GPU times in µs per dispatch of 1,048,576 lanes. Each pair gives rotating and reverse-start panels. [Raw summaries](rt/raw/water/large.csv) include the full range.

| Choices per wave | WinMac MSC | Post AIR | WinMac width MSC | Direct stock | Direct width | MSL |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 80.35 / 28.98 | 77.67 / 28.73 | 79.96 / 28.71 | 80.56 / 28.94 | 80.79 / 28.67 | 81.44 / 28.54 |
| 8 | 83.71 / 80.38 | 30.81 / 29.00 | 29.08 / 28.98 | 80.04 / 79.98 | 29.04 / 28.92 | 29.00 / 28.98 |
| 16 | 152.19 / 152.23 | 35.71 / 35.85 | 35.79 / 35.83 | 151.75 / 151.56 | 35.75 / 35.71 | 35.63 / 35.63 |
| 32 | 292.65 / 292.54 | 68.33 / 68.50 | 68.25 / 68.63 | 291.00 / 291.25 | 68.46 / 68.46 | 68.27 / 68.25 |

Absolute clocks drift, especially in the [shorter dispatch](rt/raw/water/synth.csv). The 32-choice result isolates an operation. Dispatch time for a complete shader includes much more work.

**Verified.** For [complete Resolve](WHOLE-RESOLVE.md), synthetic view 275 selects a structured record, word 17 in buffer 297 enables the path, and the record supplies an index into slots 320–351. Keep 32 height-one textures allocated. Vary index count, order, active set, mask, width or mip independently. The CPU checks address sets, both retry sequences, participation, live handles, output writes and guards before execution. All four CPU policies agree for [14 layouts](rt/raw/water/admit-256.csv) at 32 and 8,192 lanes. Width loop lane visits at 8,192 invocations grow from 8,192 to 135,168 as distinct indices increase from one to 32. The optimized visit count is 8,192.

**Verified controls.** The device results match the two complete CPU buffers, including their untouched portions. Changing only widths to 3,328 changes 7,680 of 8,192 output words on view 292. Changing only mip counts changes zero. Forcing lane zero's width for everyone yields 7,424 changed words and agrees with a host reference forcing all widths to 512. The minimum first width keeps accesses in bounds. The [actual compiler products](rt/raw/water/compiler.csv) passed 20 further checks across five layouts with the same native hashes as the AIR screen.

**Preliminary.** For 8,192 invocations the [timing screen](rt/raw/water/time.csv) used 44 panels of four variants. Each median covers nine encoder timestamp intervals, each divided by eight independent dispatches. Correctness snapshots are separate from those intervals. The earlier mask contains disjoint triples in these rows. Local means only the [mask pass](SSA-MASK.md). All times in µs.

| Backend and choices | Stock | Width | Local | Both |
|---|---:|---:|---:|---:|
| MSC 1 | 123.33 / 123.13 | 122.41 / 123.08 | 108.43 / 108.79 | 108.20 / 108.19 |
| MSC 32 | 131.14 / 130.69 | 122.83 / 122.78 | 116.57 / 117.18 | 108.88 / 108.44 |
| Direct 32 | 132.51 / 133.21 | 124.50 / 125.14 | 118.56 / 118.29 | 110.79 / 110.34 |

## Transfer and native evidence

**Verified.** A [survey](rt/raw/water/shapes.csv) of 428 dimensions sites found 124 width/mip pairs and four other single-block retries with a different kind and shape. All 124 Resolve programs selected one width site. All seven Gather controls were unchanged. Across 125 candidates including one combined variant, [DXIL, MSC AIR and direct AIR](rt/raw/water/calls.csv) each lost one first-lane operation for width. DXIL gained a nonuniform index. The combined case also lost the mask pass calls. No other named intrinsic counts changed. All 250 strict pipeline reloads succeeded.

Every width-only archive changed. MSC median size delta was −226 bytes with one larger main. Direct median was −210 with eleven larger mains. [The signed-distance screen](BRANCHES.md) finds exactly one fewer backward candidate in every [MSC](rt/raw/water/msc-edges.csv) and [direct](rt/raw/water/direct-edges.csv) pair. Earlier distances match exactly in 112 and 107 pairs respectively. The last stock candidate spans 338–350 bytes. Its neighborhood filter was fitted on this set. A loose neighborhood also matched unrelated loops. On the [independent synthetic kernels](rt/raw/water/edges-synth.csv) only the two stock routes retain a backward candidate, spanning 336–342 bytes. Four extractions agree for each kernel and path. This is bounded structural evidence. Exact post-link bytes and individual instructions inside those regions are unresolved.

**Hypothesis.** Index diversity and participation predict the gain better than the number of calls removed. The 32-choice effect survived distinct inputs and both routes. Actual visibility, descriptor sharing, aliasing and entry masks in a scene are unknown. Keep this path experimental and use the original lowering for everything outside the checked form. The independent local-mask change retains its [convergence caveat](SSA-MASK.md).
