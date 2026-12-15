# Which rays can change traversal?

[Reproduction](REPRODUCE.md#profile-wide-traversal) · [Stage hashes](rt/raw/series.csv) · [Paired numbers](rt/raw/mask-comparisons.csv) · [Loop screen](rt/raw/mask-loops.csv)

**Verified.** The four existing profile anchors and 127 additional local conversions give DXIL, AIR, and native archive main sections for 124 Resolve and seven Gather hashes. All 127 additional PSOs passed strict archive lookup at their exact DXIL group shapes. The initial census did not dispatch these programs. Later [Resolve](WHOLE-MASK.md) and [Gather](WHOLE-GATHER.md) tests use complete programs with synthetic bindings. The profile is a workload selector. It is missing a binding-complete replay. [series.py](rt/scripts/series.py) runs the previous hot emitter without overrides (two Gather anchors use option mask 127, others 0). Old and new builds remain separate. Each DXIL, MTLB and main body has a saved hash.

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

## A smaller legality question

**Verified.** A control-flow parser that sees only branch instructions missed switch edges. [The corrected parser](rt/scripts/check_cfg.py) agrees with both printers on 194,597 labeled blocks and 280,636 distinct predecessor edges in 262 modules, including 423 switches. That correction changed loop and collective counts without changing the 85-site screen.

**Source.** [The independent structural rule](rt/scripts/mask_guard.py) checks the actual guard, skip phis and backedge. When entered with nonzero bits, the loop visits set bits in increasing order. A skipped bit leaves every carried payload unchanged. The union therefore computes the same per-lane sequence as its own mask under the following conditions.

* The incoming lanes see the same active set at the union and throughout the broadcasts. The body has no operation sensitive to participation. Regrouping does not affect later wave or quad results.
* The only observable results are the carried payloads. All accessed data and view pointers are valid, stable, and free of write races. A read-only body does not prove that other threads cannot change an input.
* Each iteration removes one bit and the 16,384-step escape cannot trigger. The limited inner cycles have their own checked counters. Mask state, counters and first-lane results cannot leak into payload computations.

[The edit](rt/scripts/mask_edit.py) can replace only the first-lane operation or also the OR and its dead duplicate. It keeps the test, latch, types, indices and entry contract. The fixed-view and control-flow conditions are static filters. In particular, the [reachability log](rt/raw/mask-effects.csv) shows potential later SIMD use in every candidate and quad operations in 32. Runtime preconditions remain unproven.

**Verified.** The four [synthetic shapes](rt/scripts/mask_fixture.py) include split or combined latches with and without nested control flow. 234 saved buffers match the CPU-checked HLSL reference byte for byte. 70 text perturbations are refused and eight repeat applications are inert. The [ablation](rt/raw/mask-clear.csv) adds another 180 exact outputs. **Preliminary.** With a nested split latch, two random bits took 172.35 / 172.41 µs in the union and 38.86 / 38.70 µs with lane traversal, unconditional ownership and x & (x−1). Dense inputs still took 244.10 / 244.77 vs 239.54 / 240.10 µs. An unconditional predicate is legal here only after the induction has become lane-local.

**Verified static evidence.** Applied without shader names to all 131 typed AIR modules, the rule selected the same 85 sites across 53 Resolve hashes. Both edits built and reloaded with strict binary archive hits. Archived kernel size changes in bytes were −714 to +1,476 (median −42) for broadcast removal and −750 to +1,474 (median −46) for lane traversal. Twelve and fifteen kernels grew, respectively. See [hash audit](rt/scripts/mask_audit.py) and [native table](rt/raw/mask-native.csv). The initial sweep stopped at PSO creation. The [follow-up](WHOLE-MASK.md) runs both variants for 9a6e on synthetic inputs.
