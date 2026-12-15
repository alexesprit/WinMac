# Which rays can change traversal?

[Reproduction](REPRODUCE.md#profile-wide-traversal) · [Stage hashes](rt/raw/series.csv) · [Paired numbers](rt/raw/mask-comparisons.csv) · [Loop screen](rt/raw/mask-loops.csv)

**Verified.** The four existing profile anchors and 127 additional local conversions give DXIL, AIR, and native archive main sections for 124 Resolve and seven Gather hashes. All 127 additional PSOs passed strict archive lookup at their exact DXIL group shapes. No game shaders in this set were dispatched. The profile is a workload selector. It is missing a binding-complete replay. [series.py](rt/scripts/series.py) runs the previous hot emitter without overrides (two Gather anchors use option mask 127, others 0). Old and new builds remain separate. Each DXIL, MTLB and main body has a saved hash.

## Tests with defined ownership

**Source.** In the prior local study `174dd03:tools/metal/msc-probes/rt-study/hot` duplicate OR removal had already produced unchanged GPU text. Its [mask study](rt/scripts/mask_source.py) had HLSL for 1 (broadcast the remaining union), 2 (union without broadcast), 3 (own mask) and 5 (switch after two union steps). It measured Metal kernels. This extension executes the HLSL modes through MSC, reuses the MSL input generator and adds ownership-negative controls and controlled AIR substitutions.

**Verified.** [Runner](rt/scripts/mask_run.py) binds three 24-byte records at Metal index 0 with masks, table and output GPU addresses, and a zero sampler heap placeholder and unused root at 1 and 2. MSL binds three direct buffers and a scatter flag. All cases use 32,768 threads, 64 per group, eight masks per lane, the scattered table and three dispatches per sample. An archive hit is mandatory. The [checker](rt/scripts/mask_check.py) checks two submission orders, stable repeated output, 64 sentinel words and an [independent double oracle](rt/src/mask_cpu.cpp). Worst absolute error divided by max(1, |reference|) was below 7.70 × 10⁻⁷. All six translated variants with a predicate agreed bit for bit. Metal results match each other and differ in rounding from MSC. Both AIR substitutions matched their separately compiled HLSL equivalents at the native level in both ownership configurations.

**Verified counterexample.** Remove the original predicate and every lane must visit every bit of the union. Substituting its own mask then changes 901,120 of 1,179,648 output words. The two shared-mask distributions still pass. Uniform examples alone could approve a wrong rewrite.

**Preliminary timing.** Medians of 12 rotated samples in GPU µs per dispatch, with order reversed for the second run. See [all modes](rt/raw/mask-comparisons.csv). Clock changes are visible in case zero.

| Masks | MSC union | MSC own | Observation |
|---|---:|---:|---|
| Up to two random bits | 169.00 / 168.76 | 38.60 / 38.72 | Replacing only the broadcast gave 160.83 / 160.79. MSL union 137.88 / 137.92 |
| Independent dense | 239.50 / 239.13 | 249.50 / 252.04 | Compaction regresses |

## Screening actual shaders

**Verified static evidence.** [traversal.py](rt/scripts/traversal.py) traverses SSA uses to the loop state, first-lane operation and bit index. It computes the predecessor closure of the latch and follows data dependencies inside it. Both sides of MSC have 451 broadcast mask loops in 69 Resolve shaders, three in Gather, and three other direct low-bit uses in Gather. There are 457 unused OR results. Of the 454 broadcast loops, 279 lack a direct bitwise ownership branch of the tested form, 69 further loops have selected-bit data dependencies to heap handles marked uniform, and another 21 have additional collectives. For 9a6e the analysis reproduces ten uniform-flag handles from DXIL value %45751. There are 85 candidates in 53 Resolve hashes after these checks. The [audit](rt/scripts/traversal_audit.py) matches the AIR and DXIL candidate counts per hash. This screen alone cannot establish legality. Data dependence can overestimate use, control flow can add other hazards, and a positive bit test need not guard all work.
