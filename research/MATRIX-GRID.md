# Tile scheduling, texture layout and arithmetic

[Validation and indirect fallback](MATRIX-ADMISSION.md) · [Recorded coverage](MATRIX.md) · [Source versus translated arithmetic](MATRIX-PAIRS.md) · [Instruction evidence](MATRIX-NATIVE.md) · [Audit and reproduction](replay/scripts/matrix_grid.sh)

**Decision.** Exploit independent subtiles first. With exact WinMac arithmetic and the existing typed bindings, ordinary SIMD shuffles and SIMD-group (SG) matrices both deliver essentially the same improvement over the optimized FP16 baseline. MPP can also preserve WinMac's per-pair result, but repeated masking and typed reads cost enough to lose on all four dense f842 shapes. When raw addresses can safely replace texture access, MPP does better. No equivalence on unobserved game inputs or actual in-game improvement is inferred.

## What changed

**Source.** A 64×64 output group contains up to 64 independent 8×8 tiles. With 256 threads only eight SIMD groups divide them. At M=50,N=128 there are only two original threadgroups. [The expanded grid](replay/scripts/matrix_grid.py) assigns one 32-thread group per 8×8 or 16×16 output tile. Multiply each original grid axis by the original output span divided by the candidate span. This is fixed per pipeline and uses no CPU readback. Groups fully outside the extent return uniformly before any collective. The old 1×2 becomes 8×16 for SG, including 16 empty groups. E457 can waste at least three quarters of those groups.

**Verified on this sample.** [952 schedule checks](replay/raw/matrix-hardware/g1/grids.csv) assign every logical output exactly once. Same original grid boundaries, arguments and C dependencies, still one dispatch. The threadgroup count, shape and required Metal pipeline descriptor change. A real substitution needs cooperation from the dispatch path and a proof that the source group has no observable cross-tile dependence. The [routing study](MATRIX-MATCH.md) covers 68 shapes on specific layouts. The private tests assume positive extents, slice zero, K=32 or 128, N=3 or aligned columns, adequate storage and no interfering accesses. No change to the working bridge.

**Source.** [Two-output controls](replay/src/matrix_equal.metal) assign the same two values to every lane and keep the old root, slot, offset and flag layout. The typed variants read R16 or RGBA16 textures. Two neighbor lanes join their half pairs for one RGBA write and one C read. [Checked per-pixel ownership](replay/raw/matrix-hardware/eq2/pixels.csv). The raw variants instead use the corresponding device address, assuming sufficient bounds, alignment and byte correspondence. Direct controls load each operand locally. Shuffle and SG controls share one loaded panel in registers, with the same row and column mapping.

[MPP variants](replay/src/matrix_typed_tensor.metal) load a 16×16×32 product in cooperative registers. [All 2,560 observed component coordinates](replay/raw/matrix-hardware/tt1/proven.csv) agree with a four-adjacent-value layout on the 26.2 target. The exact code masks both operands, retaining just one K per dot and rounding a float accumulator at the original boundaries. It handles K in groups of 32. The previous dynamic K=1 views were much slower. Helper and explicit-coordinate variants both use the measured layout for grouped accesses. A different compiler, OS or device needs renewed calibration. No whole-buffer transpose, widening pass, extra barrier or packing dispatch was used.

## Does this produce the same result?

**Verified on retained cases.** [Independent comparisons](replay/raw/matrix-hardware/grid-references.csv) cover 144 comparisons by suite and variant. Each complete panel has 97,925 ordinary, 97,925 split-buffer and 456,240 stress words. All translated-order SG, MPP, shuffle and direct versions checked here match the optimized FP16 output bitwise. All reversed-pair versions match the independent half-FMA GPU control, changing 4,824 midpoint words on stress. [Source model](MATRIX-PAIRS.md) distinguishes rounding and NaN payloads. Ordinary MPP changes 55,849 of 97,925 ordinary words even through typed views. All tests are synthetic data with observed dimensions.

**Verified static evidence.** [AIR and archived mains](replay/raw/matrix-hardware/grid-stages.csv) on these actual PSOs. Reachable code for typed WinMac SG has four static SG multiply sites and eight matching archived regions. Reversed SG has two and four. Typed masked MPP has a cooperative run site and eight 10-byte regions. The typed shuffle control has seven shuffle sites and no matrix sites or regions. [Scanner limits](MATRIX-NATIVE.md). The counts do not give dynamic issue rates.

## How much of the gain comes from matrix hardware?

**Preliminary.** [Original and expanded schedules](replay/raw/matrix-hardware/dockGrid/medians.csv). The same sparse, WinMac-order SG path, direct address reads, 15 modeled dockside f842 dispatches, took 528 µs at the original grid, 276 at 16×16 and 114 at 8×8. FP16 took 273. The 4×4 register implementation wastes lanes on the smaller grid, so the next comparisons use controls with two outputs per lane.

| Kernel and view | 200×128×128 (µs) | Sum over 2,592 calls (ms) | Wins vs FP16 by size |
|---|---:|---:|---:|
| FP16 in SG comparison | 16.21 | 32.66 | — |
| Raw direct 2 columns | 10.23 | 10.78 | 68 |
| Raw shuffles | 12.24 | 10.43 | 68 |
| Raw SG, translated order | 12.91 | 10.96 | 68 |
| Typed shuffles | 15.04 | 15.19 | 68 |
| Typed SG, translated order | 14.80 | 15.20 | 68 |
| Typed SG, fused model | 9.70 | 12.72 | 68 |
| Raw SG, fused model | 7.10 | 8.24 | 68 |
| FP16 in MPP comparison | 16.23 | 32.70 | — |
| Raw masked MPP | 14.39 | 15.19 | 68 |
| Typed masked MPP | 19.04 | 23.35 | 64 |
| Typed masked MPP with coordinate helpers | 19.17 | 23.45 | 64 |
| Typed full MPP, incorrect | 8.37 | 14.49 | 68 |

[SG, 18 rotated trials](replay/raw/matrix-hardware/timingEq/rates.csv) · [SG weighted](replay/raw/matrix-hardware/timingEq/weights.csv) · [MPP, 14 rotated trials](replay/raw/matrix-hardware/timingTC/rates.csv) · [MPP weighted](replay/raw/matrix-hardware/timingTC/weights.csv). These are medians of repeated, dependent standalone dispatches. Weighting gives a serial equivalent, never a frame estimate. Nearly all reduction work is in the f842 family. For its four parameter shapes typed SG and shuffles each took about 6.26 ms weighted, masked MPP 8.67 and FP16 7.76. The smaller shapes explain the better MPP total.

**Preliminary.** [Integer views](replay/raw/matrix-hardware/dockEq/medians.csv) and [complemented float views](replay/raw/matrix-hardware/revEq/medians.csv) in the modeled sequence. With typed reads f842 went from 273 to 169 µs (SG) and 165 (shuffles). On e457 and 0709, 555 and 311 µs became 192 and 173 (SG), 193 and 173 (shuffles). The [typed MPP comparison](replay/raw/matrix-hardware/dockTT/medians.csv) measured 264/291/249 µs with register masks. Full MPP on the dense sequence took 59 µs on direct cooperative vectors and 141 through textures, both wrong on 55,692 words.

Reproduce from `research/` with `bash replay/scripts/matrix_grid.sh audit`, or `run` for fresh local files after the reversed-pair study. The [audit log](replay/raw/matrix-hardware/grid-audit.log) checks byte identity, arithmetic and schedules. Generated libraries, prior shape fragment, game-related inputs, measurements and private archives stay in ignored directories.

## Does this match the gameplay dispatch stream?

**Verified from earlier recordings.** [Five fence controls and three scale settings](replay/scripts/matrix_windows.py) contain 32 dockside grid samples. Each has 81 tiled and 89 vector calls, all logged at direct encoding. The ordered tuples within each class match in all samples, with four ways of interleaving the two classes. F842 has twelve 1×2 and three 1×1 launches. Both small shaders have 33 single-group launches. These grids are compatible with changing a fixed multiplier at encoding. They cannot tell us the precise M or whether the backing is safe. [Even among direct calls](replay/raw/matrix-hardware/windows-batches.csv) no uninterrupted f842 sequence exceeds three. Treat 15 repeated launches as a cost comparison, never as one contiguous execution window.

**Historical attribution.** In the separate 20-frame split periods the tiled share was [15.71–17.83%](replay/raw/matrix-hardware/windows-timing.csv) of the measured non-render, non-AS intervals. This extends evidence for this particular scene only. [The fence experiment](replay/raw/matrix-hardware/windows-fences.csv) included all six shaders. Its original, global removal and reassembled-control f842 means were 2.278, 2.083 and 1.910 ms, respectively. Control drift exceeds the apparent saving. Keep dependency barriers in the comparison.

## Reducing typed read cost

**Verified.** [Share both B pairs between adjacent lanes](replay/src/matrix_components.metal) and read a full A quartet at once. [Check 128 lane selections and all 68 schedules at both widths](replay/scripts/matrix_components.py). The WinMac modes matched the optimized baseline on all 97,925 ordinary and 456,240 stress words. Fused modes had the same 4,824 directed differences [as before](replay/raw/matrix-hardware/fused1/stressCo-sum.csv).

**Preliminary.** On the [200×128×128 case](replay/raw/matrix-hardware/timingCo/rates.csv), FP16 took 16.22 µs, typed masked MPP 19.10, shared SG 14.67, shared shuffles 14.77 and fused SG 9.12. Four outputs per lane slowed exact SG to 16.35 µs. Across [2,592 weighted calls](replay/raw/matrix-hardware/timingCo-weights.csv), matched SG and shuffles took 14.99 and 14.97 ms vs FP16 33.54 ms. [Modeled dense sequence](replay/raw/matrix-hardware/dockCo/medians.csv) went from 170.5 to 160.8 µs for SG and 165.5 to 156.1 for shuffles. This saves a little texture work either way. All these measurements assume prevalidation.

Run `bash replay/scripts/matrix_components.sh audit` after the grid pack. `run` also requires the original ablation manifests (`MATRIX_ABLATION`, default sibling `ablate` of the isolation directory). [Audit output](replay/raw/matrix-hardware/components-audit.log).
