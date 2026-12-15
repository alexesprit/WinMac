# Wave64 control flow, vote scratch and correctness boundaries

**Decision.** Keep investigating reuse of two scratch arrays for successive wave votes. Test with a single writer per SIMD group as a separate control. Using only a partner load loses on HairOnly. Do not force the lockstep plan on all shaders. The ordinary lowering has a synthetic correctness counterexample, and its applicability depends on how the original branch and active mask are used. No captured output defect was established.

## From upstream tests to Metal

**Verified.** [halves.py](msc/scripts/halves.py) lifts the Windows GPU tests from [halves_tests.rs](../crates/winmac-shader/src/emit/halves_tests.rs) in a private Git export. The callback records GFX10 words, the original lowered DXIL, the CPU answer, LDS size and exact group shape. No DirectX hardware or validator ran. [The Metal adapter](msc/scripts/halves_run.py) supplies a zeroed table base through a CBV descriptor at argument 2. The raw UAV at table dword 16 maps to heap entry 2 at argument 0. The sampler table is at argument 1. It requests a strict binary archive hit and repeats the dispatch after reopening the serialized archive.

[63 programs](msc/raw/halves.csv) span 32, 64, 96, 105 and 128 threads. One is native Wave32. The 8,758 reference words cover masks, first and indexed reads, halves, DPP, swizzles, permutations, reductions, prefix scans and LDS loops. All comparisons agree given the reference initial state. The diagnostic 0xCC fill exposed one case with 64 mismatches, all the same unwritten word. [The seven stores](../crates/winmac-shader/src/emit/halves_tests.rs#L70) leave slot 7 unchanged. [Zero-initializing the output](msc/raw/halves-zero.csv) matches the CPU model and preserves the trailing sentinel. All archive reloads agree.

## A branch counterexample before MSC

**Source.** The [AMD machine-readable ISA](https://gpuopen.com/machine-readable-isa/) for RDNA2, entries S_CBRANCH_VCCZ, S_CBRANCH_VCCNZ and SRC_VCCZ, defines SOPP 6/7 in terms of whether VCC is zero. For these full-EXEC tests that is a single decision for the whole wave. [WinMac's per-lane structural model](../crates/winmac-shader/src/structure.rs#L1738) uses the lane's mask. [The lockstep retry](../crates/winmac-shader/src/emit/lockstep.rs#L117) can already make the group decision with ballots, but ordinarily declines if strict lowering succeeded.

**Verified.** [These synthetic programs](msc/src/lock.rs) compare the loop counter with a different input in each lane and branch over an addition without narrowing EXEC. For example, the ramp in the 12-site chain should give 2,304 in all 64 lanes. [Ordinary DXIL](msc/artifacts/waves/lock_chain_v0.dxil.dis) branches directly on a per-thread comparison. The GPU gives 2,682, as predicted by an intentionally lane-local model. Four plain loops each fail on 8/10 patterns and 511/640 output words. The different scratch budgets here share compiled libraries. The [measurements](msc/raw/lock.csv) identify reuse by hash.

**Verified.** Adding a conditional lane-32 read activates the existing exact plan. All 80 distinct executions of the original lockstep cases agree with the CPU. [Requesting the one-wave plan directly](msc/scripts/lock_exact.py) for the *original* GFX10 words also corrects the plain loops. [All 160 executions](msc/raw/lock-exact.csv) across 16 distinct libraries agree with the model. The seven shapes cover a two-group wave, a partial second SIMD group, cycles and a chain without a backedge. Unchanged, unoptimized, and forced paths are separately recorded. Compiler changes are confined to the disposable tree.

**Preliminary relevance.** [The scan](msc/raw/vcc-reach.csv) found 14,245 VCC branch sites in 510 of 770 selected programs, including 13,370 sites in 485 of 744 active programs. The branch itself reads only VCC, so its EXEC field is unknown throughout. An initial filter on that field was ineffective. [The corrected screen](msc/raw/vcc-classified.log) found four ordinary direct-comparison sites with a simple skip and no EXEC write in the skipped block. [Tracing the producers](msc/artifacts/vcc-context/) shows three direct LDS reads from a constant address and one bit test on a fourth such read. The synthetic varying input is unproven in all four. This screen omits more complex control flow and is no estimate of miscompiled shaders. The other mask idioms need analysis of live effects and producer uniformity.

## Scratch lifetime under load

**Verified.** The [scaled generator](msc/src/lock_scale.rs) emits GFX10 group and thread indexing for 2,048 independent groups of 64 threads each. The original WinMac lockstep plan is held fixed to isolate the [tagged vote pass](msc/src/vote.rs). A rolling 32-bit hash of ordered actions, combined with the lane index, is checked on every dispatch. The [CPU model](msc/src/lock_oracle.h) and [independent Python check](scripts/lock_audit.py) cover eight distinct input patterns including empty, ramp, single-half, repeated and independent masks. A 32-bit hash can miss collisions. All 1,728 timed dispatches across 96 configurations, including the controls below, match all 131,072 result words and guards. Raw buffers are saved for the first dispatch of each configuration. Trial logs retain all error counts.

**Preliminary GPU timing.** Each entry gives median candidate time divided by the unoptimized exact plan in the same rotating trial. Eighteen trials per path, first two excluded. Lower is faster. [Forward](msc/raw/lock-scale/), [reverse](msc/raw/lock-back/) and [all ratios](msc/raw/lock-ratios.csv) are retained. A two-slot cap sometimes uses fewer slots. The self-edge control keeps its trailing barrier.

| Shape | Two slots | Reversed | Three slots | Reversed |
|---|---:|---:|---:|---:|
| Self-edge | 1.003 | 1.007 | 1.001 | 1.001 |
| Two votes | 0.777 | 0.780 | 0.780 | 0.781 |
| 12 votes | 0.820 | 0.819 | 0.820 | 0.819 |
| Five votes | 0.841 | 0.832 | 0.789 | 0.786 |
| Conditional lane read | 0.824 | 0.823 | 0.798 | 0.797 |
| Nested diamonds | 0.945 | 0.941 | 0.888 | 0.886 |
| EXEC masks | 0.883 | 0.884 | 0.852 | 0.852 |
| Scalar conditions | 0.839 | 0.833 | 0.788 | 0.788 |

**Negative control.** Separate medians suggested 267 → 153 µs for a third slot on the conditional read. [The samples](msc/raw/lock-scale/force/samples.csv) show all paths crossing timing regimes at slightly different trial indices. Ratios agree closely when paired. [Moving the single retained barrier](msc/scripts/lock_positions.py) to each of the seven legal positions while changing its scratch assignment cost 2.9–4.6% vs the barrier-free tail of the three-slot plan. This explains why the much larger apparent gain should be discarded.

## Which stores and loads matter?

**Verified.** [The AIR controls](msc/scripts/lock_traffic.py) hold all barriers fixed. One elects lane 0 of each full SIMD32 to write the already uniform vote. Another reuses its own value and loads only the other half's word. The latter changes 115 of 145 sites on HairOnly and leaves 30 lane-zero-specific decisions alone. It assumes exactly two converged SIMD groups. The single-writer experiment removes the dependence on multiple threads storing the same value to a common location. The original scratch allocation and convergence assumptions still require review.

**Preliminary.** The partner-only read saved 6–7% in two synthetic loops, but regressed [full HairOnly](replay/raw/hairPeer.log) from 580.17 to 598.96 µs and two-light from 127.52 to 130.94. [Reversing](replay/raw/hairPeerBack.log) reproduced the loss. Keep the standard loads. [Single-writer controls on both sides](replay/raw/hairWriterBase.log) still favor two slots over original barriers, 633.88 → 594.50 µs full and 138.60 → 129.94 µs two-light. [Two slots with one writer vs the original](replay/raw/hairWriterBack.log) measured 594.96 vs 629.15 and 130.00 vs 137.29. All 30 image comparisons across the six traffic experiments matched. This is evidence for the lifetime optimization even with distinct writers. A global guarantee of race freedom or a prediction for other hardware remains open.

[Recipes](REPRODUCE.md#wave64-control-flow-and-scratch-lifetime) · [Main report](REPORT.md#2-wave64-vote-scratch)
