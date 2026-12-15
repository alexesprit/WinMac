# From five Resolve reads to archived G17S code

[Earlier AIR study](LOOP-PANEL.md) · [Synthetic fields](DEVICE-READS.md) · [Measurements](air/raw/loop/mark/) · [Archives](air/artifacts/loop/mark/) · [Reproduce](REPRODUCE.md#resolve-read-localization)

**Decision.** Keep the existing scalar lowering. The four adjacent words already appear grouped in the actual 8c99 pipeline. Disabling expansion of these loops gave a small gain, including a case in which none of them ran. That observation needs a larger control group.

## Localizing the five loops

The original WinMac SSA and the AIR produced through MSC each have five reads in a block. The first four address words 397 through 400 plus four times a row counter. The fifth starts at 420 with the same stride. [Earlier diagnostics](LOOP-PANEL.md) established that all five sites were feasible, and that replacing the four loads by one vector in AIR left the archived native body unchanged. Neither observation by itself identified a load on the GPU.

**Verified.** [Change only the address constants](air/scripts/mark_row.py), moving the first four together by one row or the fifth by one row. These are intentionally non-equivalent diagnostics. No game-derived native code is patched. Use the intact body and its existing observer. Rebuild the CPU reference by shifting the same accesses in an isolated copy of the WinMac interpreter. The [event verifier](air/scripts/mark_trace.py) cross-checks all reads between both paths, reconstructs values independently from the synthetic configuration and verifies a per-lane digest.

| AIR site | WinMac block from observer salt | Backward span ordinal | Bytes differing between intact diagnostic mains |
|---:|---:|---:|---:|
| 0 | 555 | 0 | 75 |
| 1 | 551 | 6 | 12 |
| 2 | 1363 | 11 | 12 |
| 3 | 1361 | 13 | 12 |
| 4 | 1187 | 25 | 12 |

All differences are confined to the indicated span when comparing each [pair of diagnostics](air/raw/loop/mark/correspondence.csv). Against the unmodified control, sites 0 and 1 also change layout. On sites 2–4 the first address change produces four instances of `b4 → c4`, and the second produces four instances of `80 04 → 00 05` five bytes later. This identifies adjacent fields. General decoding of arbitrary immediates remains open.

**Negative control.** A first CPU diagnostic targeted the observed integer bitcasts. These do not perform memory accesses and left the observer digest unchanged. Following the bitcast through the extraction to the raw call fixed the reference. The old incorrect trace is a regression test in [the verifier](air/scripts/mark_trace.py). The AIR blocks also appear in a different order from the numeric WinMac block IDs.

The [two synthetic cases](air/raw/loop/mark/marks-events.csv) cover 9,632 rows. The final intact outputs did not distinguish the edits. The observer distinguished all 11 programs, including the control, with tags enabled and six otherwise. All [44 complete GPU outputs](air/raw/loop/mark/marks-gpu.csv) matched their own references. A matching hash cannot rule out collisions.

## Does the wide form really cover four words?

**Verified locally.** Within those five spans, collect even-offset candidates with the low nibble of byte 0 equal to 15, byte 1 masked by 252 equal to 140 and byte 2 masked by 63 equal to three. Use bits 5–6 of byte 4 plus one for width. The table shows the widths per repetition. These tests also cover variants with other format bits, in particular the final scalar whose byte 4 is zero.

| Address intervention | Widths in each copy of the loop |
|---|---|
| Original, or shift the four or the fifth independently | 4 + 1 |
| Move fourth away by four words | 3 + 1 + 1 |
| Move third away by four words | 2 + 1 + 1 + 1 |
| Reuse third as fourth | 3 + 1 |
| Reuse fourth as fifth | 4 |

All [16 additional outputs](air/raw/loop/mark/components-gpu.csv) match. The tagged case distinguishes the four [observer traces](air/raw/loop/mark/components-events.csv). Across the complete [190 spans](air/raw/loop/mark/windows.csv) all 1,580 candidates agree with the grouping and expansion predictions. This does not imply 1,580 unique instructions, bus transfers or dynamically executed accesses. The direct-buffer stride model from the simple kernels predicts a split of three plus one for this start. The archived loop is a counterexample to extending that model to indirect inputs and loop counters.

## Expansion and cost

**Verified.** [Change only the backedge metadata](air/scripts/mark_shapes.py) on all five loops. Disabling unrolling and asking for factors two, four and eight produce respectively one, two, four and eight copies of the 4 + 1 sequence per span. Both factor-four binaries reproduce the corresponding unedited main, prefix, metadata and relocations. Main sizes for the intact variants are 291,156, 292,028, 293,504 and 297,970 bytes. [40 observer](air/raw/loop/mark/hints-probe/gpu.csv) and [72 intact](air/raw/loop/mark/hints-intact/gpu.csv) checks passed.

**Preliminary.** The median of 12 [paired comparisons](air/raw/loop/mark/hints-intact/changes.csv), six inputs and two orders, was −1.41% without unrolling, −0.49% at two and −0.25% at eight relative to four. Disabled won all 12. The zero-visit case also improved by 1.45% and 1.25%. This cannot be attributed solely to work inside the marked loop. Each panel uses 11 rotations after trial zero and 256 groups.

## Transfer to 20 Resolve programs

**Verified.** The [family matcher](air/scripts/expand_build.py) selects only this five-load pattern, including the common index, three fused operations and the 16,384 iteration cap. There are 99 sites on both stock and guarded versions. The two 0d0e programs each have four sites, all others five. Each of 40 [explicit four-way controls](air/raw/loop/expand/native-once-quad.csv) reproduces the original main, prefix, metadata and relocation records. We reused both earlier stock 8c99 variants.

Among the backward spans, the four repeated 4 + 1 pairs select the expected number of sites in all 40 programs before looking at the edits. At the same ordinals in the disabled binaries, [all 198](air/raw/loop/expand/spans.csv) change to a single 4 + 1 pair. The masked byte 1 stays fixed within each comparison but varies between programs. For example, even `%res_heap.32.unpack` occurs with several values. There is no source name to native binding rule here.

The [archived size changes](air/raw/loop/expand/difference.csv) range from −4,380 to −404 bytes, median −2,354. The identified spans shrink by a median 3,483 bytes while their complement grows by a median 1,010. Medians need not add. F0 stays fixed. F14 changes by −48 to +64, with no useful direction rule. On 503c, it fell by 32 both times while [active input timing](air/raw/loop/expand/programs.csv) improved by 2.30% on stock and regressed by 1.93% on the guarded version, averaging the two orders.

**Verified correctness and preliminary timing.** All 960 comparisons against the earlier CPU references passed, including untouched output regions. Each row gives two separate changes relative to the matching original, with the number of programs faster in both orders. There are 20 programs × 2 orders × 11 paired observations after trial zero per contrast. [Results](air/raw/loop/expand/summary.csv) retain within-run ratios, medians and reversals.

| Change | Stock | With prefix |
|---|---:|---:|
| Same native code, active rows | −0.066% · 6 | −0.049% · 7 |
| Disable, active rows | −1.10% · 15 | −0.35% · 11 |
| Disable, mixed with no visits | −0.71% · 12 | +0.026% · 8 |
| Disable, late with no visits | +0.28% · 8 | +0.029% · 8 |

The same-code median absolute differences are 0.178% and 0.210%. Only eight stock and seven guarded programs improve on all three inputs using the mean of each pair of orders. Keep the default expansion. The prefix deserves priority for these programs.
