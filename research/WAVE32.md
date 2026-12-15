# Wave32 first-lane semantics on M5 Pro

An origin check for a surprising [Metal result](agx/README.md#divergent-masks). Keep the correctness intervention separate from the performance candidates in the [main report](REPORT.md). All tests are offline. The numerical oracle is software, with no console trace. No claim about rendered game pixels follows from this test.

## Separating causes

**Verified on these kernels.** [HLSL probes](msc/scripts/waves.py) use the installed D3DMetal DXC, cs_6_6 and a directly indexed resource heap. Two SIMD32 groups read the same three buffer patterns as the Metal controls. Test branch-local ballot, first value, elected lane, sum and prefix against a CPU subset and a full-wave model. The [39 comparisons](msc/raw/waves.csv) show these differences against the subset model across three patterns.

| Form | Disagreeing words |
|---|---:|
| Branch-local active mask or ballot of bit 3 | 51 each |
| Ballot of live lanes in the parent block | 0 |
| Ballot using short-circuit logical AND | 51 |
| Eager comparison of both bits in the parent | 0 |
| Branch-local first or elected lane | 2 each |
| Explicit first index from the parent ballot | 0 |
| Sum and exclusive prefix, implicit or explicit | 0 |

The short-circuit expression became separate DXIL calls. Its archived body matched the branch vote. The eager vote changed the result even though all three bodies were 116 bytes. Guard words survived. [Repackaged AIR](air/scripts/ballot.py) tests the same issue on both the heap and direct Metal buffer ABI. The latter library layout has HSRP, HDYN, RLST and SLST after the AIR region. The script checks and relocates four offsets, preserving the payloads.

**Verified.** Across [36 AIR comparisons](msc/raw/wave-air.csv), putting the explicit participation predicate *inside* the branch gave the same native body as the corresponding identity rewrite. Both still disagreed on 51 words for each ABI and operation. Moving the call to the parent block and passing a predicate gave zero mismatches on both ABIs. This remains true without MSC. **Preliminary.** A late change to participation or branch structure would fit these results. No particular compiler pass was isolated. Using the same predicate at the wrong control-flow location is insufficient here.

## WinMac controls

**Verified.** Exported the portable parts of [WinMac's cross-lane tests](../crates/winmac-shader/src/emit/crosslane_tests.rs) from an isolated 781f76d copy. The existing 18 DPP16, five DPP8 and six DS swizzle cases [all matched](msc/raw/crosslane.csv) on 928 words plus 13,920 guards and archive reloads. The Metal host supplies a 24-byte heap with an output UAV at descriptor 0, an explicit CBV with zero user dword at buffer 2 and one 32-thread group. This checks resource setup independently of the added cases.

**Source.** The [AMD RDNA 2 ISA reference](https://www.amd.com/content/dam/amd/en/documents/radeon-tech-docs/instruction-set-architectures/rdna2-shader-instruction-set-architecture.pdf) describes the first active thread in its waterfall example. [WinMac](../crates/winmac-shader/src/emit/lower.rs#L6840) handles the scalar write independently of EXEC, and the [default first read](../crates/winmac-shader/src/emit/lower.rs#L7948) uses the host wave's first lane. A scalar write can be unconditional while the correct *source* still depends on EXEC. The console-lane test around line 910 does not enable lane handling on the strength of a lone Wave32 first read.

**Verified.** [Fixed masks](msc/src/first.rs) keep lanes satisfying `(lane & k) == k` for k = 1, 3, 7, 15 or 31. Two ways of changing EXEC use compare-and-update or save-and-branch. Ten exact EXEC controls passed. In the ten first-value cases all 62 active words disagreed, consistent with selecting lane zero. The guarded scalar read appears outside a branch already in DXIL. The explicit branch case still has a branch and broadcast in AIR. [Baseline](msc/raw/crosslane-first.csv) and [indexed](msc/raw/crosslane-fixed.csv) compare identical GFX10 bytes. The private [reference](msc/src/first.inc) enables console lane handling, reuses WinMac's definition-site EXEC ballot, selects the lowest set bit with a bounded fallback for zero and emits WaveReadLaneAt. All 20 passed. Native first-value bodies grew from 92–102 to 226–236 bytes.

**Verified.** [Buffer-driven cases](msc/src/first_dynamic.rs) use 8,192 SIMD groups per case. Include singleton masks for every lane, empty, full, alternating and seeded patterns. Inactive destinations use zero. Never consume an empty wave's scalar result. Check the first value, optional mask and two copied words in every 16-byte output. [Raw inputs, expected, both results, timing and logs](msc/raw/dynamic/) are retained.

| Control flow | Stock wrong words | Indexed wrong words |
|---|---:|---:|
| Guard | 63,182 | 0 |
| Guard, also return EXEC | 63,182 | 0 |
| Branch | 0 | 0 |
| Branch, also return EXEC | 0 | 0 |
| Branch and nested guard | 29,747 | 0 |

For non-nested cases 128,818 lanes were active, with 4,100 nonzero first indices across 8,064 nonempty waves. Nested cases have 64,199 active lanes and 6,066 nonzero indices across 8,038 nonempty waves. All mismatches were in the first word. The reference passed all 5,242,880 words. [Twelve timed dispatches per path](msc/raw/live.log) after two warm-ups give roughly 48–50 µs. **Preliminary.** No speedup established. The dynamic branch pass does not generalize to constant masks.

## Screening the captures

**Verified, static.** [First scan](msc/raw/first-reach-summary.txt) covers 2,734 compute programs. Then [trace tagged calls](msc/scripts/first_survival.py) through the final DXIL live set, identifying the selected module by byte equality. Exclude waterfall reads. Of 1,573 Wave32 programs, 1,560 translated with these options. Thirteen inactive programs hit an untracked lane-mask join. The [strict pass](msc/raw/first-summary.txt) covers 404 active plus 25 additional hot programs. Both modes gave identical counts, with 141 retained pairs of equal DXIL. The strict trace also checks that tagged live calls are still WaveReadLaneFirst.

| Population | Live vector first calls | Narrowed | WinMac classifies uniform | Remaining | Guarded subset |
|---|---:|---:|---:|---:|---:|
| Active Wave32, 404 | 7,143 | 4,084 | 3,519 | 565 in 218 | 126 in 14 |
| Resolve, 124 | 2,270 | 1,510 | 1,330 | 180 in 105 | 36 in 4 |
| Gather, 7 | 110 | 59 | 59 | 0 | 0 |

These populations overlap. The [uniformity algorithm](../crates/winmac-shader/src/emit/lower/halves.rs#L554) was designed for split waves. This is an analysis result, not an independent proof of runtime equality. The last column agrees with testing whether block reach can hold while EXEC is false. The boolean search is conservative if its budget runs out. A branch-local read can still fail after compilation. The last column prioritizes investigation, and cannot bound the actual error count.

**Verified, static.** [Guarded panel](msc/raw/first-panel.csv). Every one of the 126 reads comes from a vector shift and feeds a compare-and-mask plus an eight-dword descriptor load. [Context traces](msc/artifacts/first-panel/context/) show a sampler choice in an outer loop and an image choice in an inner loop. [Resource tracking](../crates/winmac-shader/src/resource.rs#L2006) explicitly rejects the combined proof because one of the reads is defined in another block. All 126 hit that rejection. Thus the earlier exclusion removes only *recognized* waterfalls. The remaining reads include real nested loops.

The diagnostic [indexed variant](msc/scripts/first_panel.py) keeps both loops. All 14 pairs compiled, archived and reloaded with 32×1×1 groups. Each replaced nine first reads with nine each of ballot, count-trailing-zero and indexed read in both DXIL and AIR. Body size changed by −1,510 to +4,014 bytes. No saved game inputs for these dispatches. No claims of output equivalence or speed. A better test is to prove local image selection independently of the enclosing sampler and use the existing per-lane path when safe.
