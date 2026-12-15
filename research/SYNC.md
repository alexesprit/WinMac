# Barrier scope and loop replication on the M5 Pro

[Commands](REPRODUCE.md#native-addressing-synchronization-and-loop-controls) · [Native fields](agx/README.md#threadgroup-constant-addressing) · [Base AIR transformations](AIR-MATMUL.md) · [Wave64 ownership](WAVE64.md)

## Which layer is responsible?

**Source.** WinMac [scans for writes](../crates/winmac-shader/src/emit/lower.rs#L869) and can [promote the flag](../crates/winmac-shader/src/emit/lower.rs#L1016) for ordering. The [barrier emitter](../crates/winmac-shader/src/emit/lower.rs#L4379) picks DXIL mode 11 when the flag is set, otherwise 9. It can order UAV memory even when the only stores are after the last barrier. Disabling this flag globally would change other behavior. An earlier read may need ordering before a later write to overlapping storage, even if there are no prior writes.

**Verified.** In the MatMul loop MSC lowered mode 11 to the adjacent AIR calls `atomic.fence(7,4,3)` and `wg.barrier(0,1)`. The [controlled replacement](air/scripts/scope.py) uses `wg.barrier(2,1)`, as in the LDS-only lowering. It retains both workgroup rendezvous, walks the CFG forward from all four device writes, rejects unknown calls and checks that neither barrier is reachable from them. Both input views and the output are independent in these comparisons. This test alone does not establish alias safety for arbitrary bindings. The experiment makes no claim about general equivalence of the fence tuples.

**Verified.** [16 MSL controls](agx/raw/sync-signatures.csv) separate group and SIMD barriers. With WG flags 0, 1, 2 the native windows start with 0751, 0f69 and 2751 respectively. WG flag 4 produces 8767 then 875f, combined flags concatenate the ingredients. In this arithmetic case SIMD flags 0–3 show none of these windows and 4–7 give 8726 and 871e. [15 fence controls](agx/raw/atomic-signatures.csv) and a [42-way AIR sweep](agx/raw/scope-grid.csv) isolate mask, order and scope. Both orders 4 and 5 give identical bodies for every mask and scope in the grid. Scope 2 to 3 flips 0f2b to 0f2f for mask 7. The MSC combination gives 0f2f, 8726, 871e and 0751. No general memory consistency result follows from an arithmetic echo.

**Verified.** [48 true cross-SIMD controls](agx/raw/shared-signatures.csv) cover 128 workgroup calls. Every one has a 2751 prefix. Additional device and texture windows sometimes end in 0c00. [72 live-value variants](agx/raw/pressure-check.csv) have 648 plain 2751 windows. [The scanner](agx/scripts/sync_view.py) looks for a four-byte prefix on even boundaries, recording the next two bytes separately. Treat the result as candidate evidence. It neither advances a decoder nor gives a dynamic instruction count.

**Preliminary.** In HairOnly the exact `275100060000` signature finds 459 sites. Counting 0c00 and 1000 tails gives 463, matching AIR. For the two-slot and single-writer variants the same method gives 349 instead of 347 and 334. Synthetic WinMac loop controls support including 0c00. The meaning of 1000 is unresolved. See [the full census](agx/raw/sync-parts-complete.csv), including separate texture and group windows.

## What changes on the GPU?

**Verified output, preliminary timing.** Medians in GPU µs on synthetic 64 × 1536 × 128. The starting point here is stock-exact, the numerically checked [post-MSC half repair pass](AIR-MATMUL.md). These are separate paired runs.

| Intervention | Before | After | Saved data |
|---|---:|---:|---|
| First broad site only | 190.38 | 186.06 | [first](replay/raw/scopeFirst.log) |
| Last only | 190.50 | 186.90 | [last](replay/raw/scopeLast.log) |
| Both with independent allocations | 189.58 | 181.73 | [forward](replay/raw/scopeCore.log), [reverse](replay/raw/scopeBack.log) |
| Hint to unroll the inner loop twice, original barriers | 188.60 | 172.04 | [forward](replay/raw/loopNoSpec.log), [reverse](replay/raw/loopNoSpecB.log) |
| Same hint, narrowed scope | 182.33 | 166.50 | [forward](replay/raw/loopStockinner2.log), [reverse](replay/raw/loopStockB.log) |
| Same hint plus prior conditional view changes, narrowed scope | 155.75 | 140.69 | [reverse](replay/raw/loopFastB.log) |

**Verified.** Each local replacement shrinks the archived main by 18 bytes. In stock-exact there are 12 texture fences plus two broad sites and 14 pairs of texture windows. Replacing one or both leaves 13 or 12. [Separate masks](air/scripts/scope_parts.py) keep the workgroup rendezvous. In the unrolled case removing the device component gave [173.25→169.63](replay/raw/partItexture.log), removing texture gave [172.35→170.02](replay/raw/partIdevice.log), and removing both gave [172.02→165.88](replay/raw/partIshared.log). Changing scope 3 to 2 alone [did little](replay/raw/partIs2.log). The broad flag is a WinMac decision. MSC chooses the tuple, then the final compiler chooses these native operations. Avoid drawing timing conclusions from a single region.

**Verified.** The fast conditional version in [this four-way comparison](replay/raw/loopAll.log) took 140.38 versus 3778.29 µs for the reconstructed baseline, 119.23 direct AIR, 119.42 MSL. Most of the improvement comes from the earlier FP16 changes. The four paths produced identical saved buffers on six ordinary and [five stress layouts](replay/raw/loopAllEdge/). Stress preserves the intentional upstream reference failures for nonfinite and exact-bit cases. The [unroll-only comparison](replay/raw/loopStockEdge/) also preserves stress bits. Short dispatches can regress. The conditional version relies on disjoint, validated input views. Baseline provenance, ABI and caveats are [in the report](REPORT.md).

## Replication controls

**Verified.** [Only change loop metadata](agx/scripts/unroll.py) after MSC. The 16 bitcode round trips reproduced each original body. Disabling unrolling reduced native TG candidates to the static AIR count in all 16 controls. Results changed in ten, with original multipliers 8, 4 or 2. The other six stayed identical. For example self v0 dropped from 878 B and 16 matches to 302 B and two, yet [slowed from 129 to 205 µs](agx/raw/unroll-run.log). On both [original](agx/raw/unroll-count0.csv) and [dual-slot](agx/raw/unroll-count2.csv) lowerings, every requested factor of 2, 4, 8 and 16 in eight synthetic Wave64 programs produced that native ratio. All 2,016 scaled dispatches agreed with the CPU oracle including guards. Each configuration has 18 trials of 2,048 groups. Read the paired ratios after dropping two warmups. Clock shifts affect the absolute times.

**Preliminary.** An explicit factor of two saved 10.37% on dual-slot chain but cost 4.36% on original chain. Sixteen cost 11.47% on dual-slot diamond. The same transformation on MatMul [inner four](replay/raw/loopStockinner4.log) grew the narrowed body from 11,926 B to 18,784 B, slightly regressing. Inner two gave 13,774 B and improved throughput. Both outer hints left native bytes identical on this variant and on the conditional view path. A requested unroll count is not proof the compiler followed it. Tuning by kernel shape after measuring a small variant set is more plausible than forcing a larger count on every shader.
