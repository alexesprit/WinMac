# Descriptor and root address spaces in intact AIR

[Reproduce](#reproduce) · [Synthetic controls](BANK.md) · [Native descriptors](UNIFORM.md) · [Seven Gather programs](FAMILY.md) · [Paired data](air/raw/placement/) · [Local artifacts](air/artifacts/placement/) · [Indirect follow-up](INDIRECT-PLACEMENT.md)

**Decision.** Preserve the default bindings. Moving the descriptor heap from `constant` to read-only `device` was useful on repeated synthetic Gather commands. The same edit has mixed results on single dispatches. On the existing two-pass Gather producer, every placement change made execution slower. An alternative program can be selected experimentally at pipeline creation, subject to input lifetime and binding checks. Shader size and the number of AIR loads do not establish a safe selection rule.

## What was changed

**Verified.** The [transform](air/scripts/place_ir.py) selects the argument by `air.location_index`, independently of parameter numbering. It changes only the outer address space from 2 to 1 for the read-only resource table at slot 0 (heap), top-level arguments at slot 2 (root), both or neither. It updates the function signature, kernel type, `air.indirect_buffer` metadata, pointer casts, addresses and typed loads. Same-table PHIs are supported after all incoming pointers are known. A load terminates propagation. The nested sampler, buffer and texture types stay intact. Slot 1 is untouched.

The direct compiler already does common-subexpression elimination, including pointer merging. Two such PHIs in 8c99 caused a useful verifier failure in the first draft. The new version checks the edit is exactly reversible and the bitcode reads back as the requested IR, allowing LLVM module comments and predecessor print order. [64 negative tests](air/raw/placement/negative.json) reject changes to argument declarations and unsupported pointer uses. These deliberately incomplete inputs exercise the text filter only. The transform is restricted to verified, known signatures and derives no runtime immutability proof.

Apple `metal-opt` verifies MSC paths. Its required module flags are missing in the original direct libraries, so their reader, verifier and writer use the prior LLVM 14 environment. The interval producers keep their original Apple assembly route. [Pilot](air/raw/placement/pilot-ir.csv) and [family](air/raw/placement/family-ir.csv) contain all library and edited-text hashes. All 80 PSOs loaded strictly. All 20 reassembled controls reproduce the original main, prefix, metadata and relocation bytes. The other two Resolve programs, d513 and d846, were compile-only controls.

## What reached the device

[Native pilot](air/raw/placement/pilot-native.csv) · [Other Gather programs](air/raw/placement/family-native.csv) · [Split producers](air/raw/placement/split/native.csv)

| 776d through MSC | Main bytes | Prefix bytes | F1 | F14 |
|---|---:|---:|---:|---:|
| Original class | 48,042 | 5,056 | 172 | 512 |
| Heap | 49,870 | 3,456 | 120 | 864 |
| Root | 53,750 | 64 | 48 | 864 |
| Both | 53,722 | 64 | 48 | 928 |

**Verified.** Across all 14 Gather libraries from the two frontends, root alone takes the prefix to 64 bytes. F14 moves from the 400–512 range into 688–912. Prior [pressure tests](PRESSURE.md) connect this field to private storage. No claim about dynamic private traffic follows. In Resolve 8c99, MSC root alone produces identical code and metadata even though the edit changes the outer types of 111 loads. The direct version changes native code with 35 such loads. This is an Apple backend decision visible after both frontends. The mechanism behind the latency differences remains open.

**Preliminary.** On the CPU-checked [active Resolve replay](air/raw/placement/resolve-msc/), all six comparisons per order were within 0.69% on `lit-uneven`. All 72 single-group and timed entries across three input profiles agreed exactly with the CPU on both frontends. [Direct results](air/raw/placement/resolve-direct/) include the same output checks. There is no compelling reason to generalize this edit to Resolve.

## Gather

The [first stress test](air/scripts/place_device.py) compares the original and one retagged library per frontend. On [profile 5](air/raw/placement/gather-heap/profile-5.csv), MSC heap saved 17.39/16.27% in the two orders. On [profile 4](air/raw/placement/gather-heap/profile-4.csv) it cost 3.70/1.92%. All 960 saved images agreed with the prior device reference. These are eight dispatches per encoder. The CPU errors discussed in [the projection study](EXP.md) remain.

The [family panel](air/scripts/place_grid.py) uses ten validated mask/program recipes, eight paths per panel and two orders. Each fresh command uses either one or eight grids, each 1,024 groups of 8 × 4. Eight measured rounds rotate through the programs. A separate [duplicate panel](air/scripts/place_duplicate.py) compares stock and reassembled controls against two instances of the same heap change for 12 measured rounds. Average each pair per round before computing relative time. Every last-round output is compared across copies, and ten images per program are compared to the prior MSC. Output capture verifies the final dispatches and does not cover every timed iteration.

**Source.** The original host uses `setBytes` for slots 1 and 2. WinMac [binds heaps](../tools/macos/metal-bridge.sh#L6227) and usually [copies root data into a pool](../tools/macos/metal-bridge.sh#L5663). The [private bridge test](air/scripts/place_bind.py) extracts that setter, disables the optional byte-cache shortcut, binds an independent sampler buffer and uses a shared untracked one-MiB pool. Root payloads are 48 bytes, with a rotating 16-byte-aligned starting offset. Every additional dispatch uses `setBufferOffset`. The prior command completes before bytes are reused. Root payloads stay equivalent within each command, so these comparisons cannot detect every possible stale-root bug.
**Preliminary.** Each row reports the median of 20 paired percentage changes, ten recipes in two orders. A negative number means faster. The last column gives the median absolute difference within each pair of equivalent native programs. Equal weight per recipe is not capture weighting. Timings of the paired paths within a panel are the relevant comparison.

| MSC heap change | Grids | Median change | Wins / 20 | Both orders / 10 | Stock / heap controls |
|---|---:|---:|---:|---:|---:|
| [Eight-way panel](air/raw/placement/grids/pairs.csv) | 1 | −6.75% | 15 | 7 | — |
| [Eight-way panel](air/raw/placement/grids/pairs-x8.csv) | 8 | −7.92% | 20 | 10 | — |
| [Duplicate panel](air/raw/placement/grids/controls-msc-heap-1.csv) | 1 | −1.60% | 11 | 5 | 4.51 / 3.63% |
| [Duplicate panel](air/raw/placement/grids/controls-msc-heap-8.csv) | 8 | −8.49% | 19 | 9 | 2.75 / 2.56% |
| [Pooled root and bound samplers](air/raw/placement/bridge/controls-msc-heap-1.csv) | 1 | −4.18% | 15 | 6 | 3.35 / 2.62% |
| [Pooled root and bound samplers](air/raw/placement/bridge/controls-msc-heap-8.csv) | 8 | −8.70% | 20 | 10 | 3.65 / 3.44% |

The [per-recipe results](air/raw/placement/recipes.csv) include more combinations than this table. A −0.54% comparison, for instance, counts as a win despite being much smaller than typical control differences. One individual pair of equivalent stock paths differed by over 12%. The eight-grid result is evidence of throughput under repeated synthetic loads. In a real chain the resources, dispatches and ordering may differ.

## Two further controls

**Verified.** Retagging the [separate interval producer](air/scripts/place_split.py) keeps its read-write ranges buffer at slot 3. All 56 PSOs [reflect correctly](air/raw/placement/split/reflection.csv). The unedited reassembly is byte-identical to the previous library. All 160 final streams agree with the retained interval proof and all 1,600 image comparisons are exact. The consumer is unchanged.

**Preliminary negative result.** [All 120 changes](air/raw/placement/split/pairs-x1.csv) took longer in single-grid panels. The median penalty for the MSC heap edit is 21.8% end to end, 26.6% in the producer, and 0.5% in the unchanged writer. For the direct compiler the corresponding numbers are 23.0%, 27.7% and 0.9%. On 8a7b even the single-grid advantage of the original shader disappears. Moving the stores also changes liveness, scratch and scheduling, so this does not prove a particular AGX bottleneck.

**Verified.** A [fixed-binary experiment](air/scripts/place_depth.py) changes only the scale at byte 592 in resource 24 on mask zero, mode 3. Scales 0, 0.5, 0.9375 and 1 partition the same 242,760 voxels per volume into 3,570, 9,595, 12,528 and 12,535 ranges, respectively. CPU walks reject invalid accesses and conflicting ownership. All four participants agree across both orders. The [primary](air/raw/placement/depth/primary-validation.csv) and [sibling](air/raw/placement/depth/other-validation.csv) checks include the original one-grid controls at 0.9375 and a shared/private cross-check. Volume error vs CPU is below 2 × 10⁻⁷ scaled. Only output 287 crosses the 10⁻⁴ threshold.

**Preliminary.** At scale 0.5 with shared volumes, MSC heap saves 12.61/9.76% on 8a7b and costs 2.74/2.76% on 87df. At 0.9375, 776d regresses in both storage modes and bc6c improves in both. [First two programs](air/raw/placement/depth/primary-device.csv) · [Other two programs](air/raw/placement/depth/other-device.csv). The range count, storage mode and static root load count are each insufficient to predict the effect.

**Hypothesis.** Shortening setup can shift work into ordinary instructions and private storage. That trade may depend on the store loop, cache reuse and scheduling across grids. The available GPU counters have yet to separate those causes. The next informative workload would be an offline sequence with distinct per-dispatch descriptor contents and known usage frequencies.

## Reproduce

From `research/` run `bash air/scripts/place_audit.sh` to verify the saved runs locally. The [driver](air/scripts/place_audit.sh) lists each command. It needs the retained RT, [projection](EXP.md), [family](FAMILY.md) and [lighting](PREFIX-PANEL.md) inputs, prior archive and host tools and the bridge source revision. On a fresh placement directory, use `bash air/scripts/place_audit.sh run` to generate the device results. Allow about 14 GiB for fresh files here. The logs and generated libraries are private. See [summary](air/raw/placement/summary.csv) and [audit output](air/raw/placement/audit.log).
