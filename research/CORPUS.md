# Real compute library census and table reuse

**Decision.** Do not add a descriptor invariance pass to WinMac for this ABI. The [synthetic device table](INVARIANT.md) had a substantial cost. The same pointer access pattern is absent from the 770 reference libraries. Apparent redundancies in constant argument tables mostly disappear downstream. The measurements below separate emitted AIR, archived code and dispatch time.

## Matched inventory

**Verified.** [Input manifest](air/raw/corpus/programs.csv) comes from the prior 744 touched compute containers plus other retained RT and MatMul cases, 770 total, 764 distinct DXIL payloads including the root signature. The [emitter options](msc/src/vote_emit.rs) keep the WinMac 781f76d wave and wide-load profile with the experimental vote allocator disabled. This is a controlled reference configuration. It is not a reconstruction of every game's runtime setting.

[Reused 216 libraries](air/raw/corpus/plan.csv) by matching DXIL SHA256, reused another four internal duplicates and converted 550 with the [PR 58](https://github.com/sahib453/WinMac/pull/58) driver. The private build changes its input length allowlist to the manifest sizes. Every new log reports family 1010 and 0x696. [Library hashes](air/raw/corpus/libraries.csv) · [LLVM 14 verification](air/raw/corpus/texts.csv). 129 of 131 prior hot inputs matched DXIL. The [two differences](air/raw/corpus/hot.csv) are Gather 776d and 8bbc. [hot.rs](direct/src/bin/hot.rs) enables mode 127 for them, including math and cleanup options. This inventory uses mode 0 for both. HairOnly, NoHair and MatMul match the existing replay libraries.

[The scan](air/scripts/corpus_scan.py) keys typed loads by storage address space. A load of a device pointer **from** constant storage belongs to AS2. Explicit nonvolatile operands are checked first by identity, then with an approximate expression comparison through casts, address arithmetic and preceding AS2 field loads. This last comparison only generates leads. It does not establish alias safety, dominance or equality on different executions. A cross-block barrier count follows printed order. Only the within-block entries enforce an actual intervening barrier along one linear segment.

| Dataset | Programs | All loads | AS1 pointer fields | AS2 pointer fields | Barriers |
|---|---:|---:|---:|---:|---:|
| Repeated synthetic device reads | 12 | 272 | 136 | 0 | 124 |
| Direct RT AIR | 131 | 164,000 | 0 | 21,847 | 0 |
| MSC compute corpus | 770 | 549,251 | 0 | 63,490 | 9,020 |

**Verified within this test.** [Summary](air/raw/corpus/summary.csv) · [MSC matches](air/raw/corpus/msc-pairs.csv). All 124 positive control crossings were detected. None of the eligible AS1 or AS2 address operands in MSC repeated exactly in the same block or across a barrier in print order. Structural comparison found six AS2 pointer and 49 AS2 scalar pairs across a same-block barrier. AS1 had zero such pairs. Its 9,529 cross-block pairs are not a safe transformation list. Of the 9,020 barrier calls in 166 MSC programs, 8,938 are workgroup barriers.

## Validate real libraries

**Verified.** [44 libraries](air/raw/corpus/stable/selected.csv) include all matches to the same-block barrier condition and selected controls. The [experimental pass](air/scripts/corpus_roots.py) marks only fields reached by casts and address arithmetic from read-only indirect arguments, 3,646 typed loads. It stops at dereferences and skips 101 other constant loads. This tests a hypothetical immutable host allocation. It does not infer the required lifetime contract from `air.read`.

[197 strict pipeline comparisons](air/raw/corpus/stable/summary.csv) used the original DXIL geometry. Identity reassembly matched in all seven controls. Adding the flag alone matched in all 44. EarlyCSE with MemorySSA removed 2,332 loads. Forty of 44 resulting libraries still matched on main, prefix, metadata and relocations, covering 1,749 of those loads. HairOnly lost 44 and the two six-crossing exemplars lost 91 and 18. All three retained identical native results. GVN changed six of seven mains. Adding the flags to GVN had no further effect. There was no dispatch on undocumented bindings.

**Verified negative.** Two inputs (20b7, f133) lose another three 2D texture handles each after marking. [Each load pair](air/raw/corpus/stable/correlated.csv) uses the same operand after EarlyCSE, with one barrier. Four sample users join the earlier fifteen. Apple `metal-opt` exposes `-earlycse-mssa-optimization-cap`. [Sweep](air/raw/corpus/stable/caps.csv) on the same unannotated inputs gives 72, 72, 71, 66 and 63 constant loads at 0, 1, 128, 500 and 65,536. The 500 result matches default. The high-budget result reproduces the annotated function body after deleting just that annotation. This is consistent with [upstream EarlyCSE](https://github.com/imperatormk/llvm-project/blob/d817b702abff09aebf2f4754dbdcc6984bde3780/llvm/lib/Transforms/Scalar/EarlyCSE.cpp#L1137-L1153) limiting MemorySSA queries. Apple implementation details are unverified. [No cap arm changed the archived main](air/raw/corpus/budget/pilot-native.csv) on either program. All 44 flagged EarlyCSE native results match the unflagged ones on all four sections.

## What reached Resolve

**Verified.** This is a different pass configuration from the prior [124-program series](air/raw/rtcv/native.csv). With the simple `function(early-cse)` pipeline on the exact same 20 originals, the archived mains were identical to the originals. Enabling MemorySSA removes [another 1,920 device and 865 constant reads](air/raw/corpus/budget/cross.csv), changing all 20 mains. Raising the query cap has no effect on the 8c99 input. At the 500 setting 8c99 loses 304 AIR loads, including 142 device reads. Main grows from 293,504 to 294,300 bytes and F14 rises 1,584 → 1,600. F14 is a measured field with [evidence about private storage](PRESSURE.md), not a direct counter of spill traffic.

**Verified.** [Cross the input form](air/raw/corpus/budget/cross-native.csv), holding the pass fixed. Reading the original bitcode or reassembling LLVM 14 printed text yields the same Apple-rendered IR and identical archived main, prefix, complete text, metadata and relocation tuples in 40/40 pairs. All 40 whole objects differ. [Bitcode analysis](air/raw/corpus/budget/blocks.csv) identifies only two block size differences, the use list order and metadata kind. Median excess size on the text route is 21,642 bytes for simple and 21,540 for MemorySSA. [Explicitly disabling order preservation](air/raw/corpus/budget/toggle.csv) removes the former block for 8c99. LLVM describes [use-list order](https://llvm.org/docs/LangRef.html#use-list-order-directives) as independent of IR semantics. There is no demonstrated GPU speed gain from this size reduction.

**Verified.** [Per-program controls](air/raw/corpus/budget/resolved.csv) use the unannotated MemorySSA pass at 500, once on the original MSC inputs and once after the [WinMac prefix transformation](PREFIX-PANEL.md). All 40 mains grew, with medians +1,767 and +1,732 bytes respectively. Each arm lost 5,405 AIR loads. The same CPU-checked 1-group and 256-group host from [row expansion](ROW-MAP.md) admits these inputs and strictly reopens the archives. All 720 output entries passed both image checks and the ownership check.

**Preliminary timing.** Four rotating treatments, both starting orders, eleven measured trials after warmup. The table shows the median across programs after taking the median of both orders per program. A win or loss requires the same direction in both orders. [Paired changes](air/raw/corpus/budget/times.csv) · [Summary](air/raw/corpus/budget/overall.csv) · [First program](air/raw/corpus/budget/pilot/early/) · [Other 19](air/raw/corpus/budget/panel/early/).

| Input | Stock change | Both faster / slower | Prefix change | Both faster / slower |
|---|---:|---:|---:|---:|
| lit.fade.4 | +0.11% | 8 / 9 | +0.14% | 8 / 8 |
| lit-uneven | −1.39% | 8 / 4 | +0.34% | 6 / 6 |
| late-uneven | −0.87% | 4 / 2 | −1.20% | 5 / 4 |

8c99 stock improved 1.56–2.20% across the three inputs. In the wider data even the sign is unstable. On late-uneven stock, 14 programs disagree between orders. The evidence does not justify adding the pass.

## Reproduce

From `research/` run `bash air/scripts/corpus_audit.sh` for the [saved evidence](air/raw/corpus/audit.log). Use `run` on a new tree after the previous private vote build, direct graphs, table study, RTCV and 20-program prefix/loop studies. This uses the same local converter and DXC helper, Xcode Metal tools, llvmlite environment, Homebrew LLVM bitcode analyzer and archive host. A source checkout alone lacks the private inputs. The emitter, converter, archive and device steps preserve completed files. The acquisition scripts bind file names to hashes and reject mismatches. For a smaller inspection, use `python3 air/scripts/corpus_review.py audit` and `python3 air/scripts/corpus_transfer.py audit`.
