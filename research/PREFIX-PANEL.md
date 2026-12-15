# Conditional lookup specialization across twenty other Resolve programs

[Compiler and focus controls](PREFIX.md) · [Earlier binding study](RESOLVE-PANEL.md) · [Commands](REPRODUCE.md#coefficient-transfer) · [Audit](msc/scripts/prefix_transfer_audit.sh) · [Raw files](msc/raw/coeff/transfer/)

**Recommendation.** Continue evaluating this pre-DXIL transformation only under the verified resource contract. The best evidence is on long, uneven traversals across additional programs. Short traversals give little improvement beyond the disabled control. Captured record counts, branch frequencies and resource stability remain unknown.

## Transfer design

**Verified.** Twenty-one of the 22 previously runnable programs overlap the static screen. Exclude 9a6e, which motivated the change. The remaining 20 contain 71 matching loops. Use the identical rooted DXIL and alternate live-SSA serializations from [the first panel](msc/raw/coeff/panel/native.csv). Each program has its own verified slots and layout. Reuse the earlier six- and eight-static-sampler typed replay hosts, the two possible placements of the slot-179 input and the counter order rotation. Every performance pair uses the required 32×1×1 threads. No geometry changes or approximation in the edited design.

**Verified.** [The first host probes](msc/scripts/prefix_transfer.py) failed in 18 of 60 cases. One accumulator asserted increasing light positions across two separate loop sites. Both legitimately received the same positions. [A copy of the observer](msc/scripts/prefix_observe.py) tracks each mask separately and retains the original checks. Its 42 overlapping successes reproduce the complete original block counts and outputs. The other 18 now pass. For the two count-nine controls, the four programs containing only the middle region also have a different downstream partition, confirmed in the unmodified interpreter. The fixture predicts it separately.

**Verified.** [Input checks](msc/scripts/prefix_admit.py) compare every unchanged block, bypass, original iteration count, new tail count, mask, handle, texture width, mip, slot address range, output ownership pattern and three complete 128 KiB surfaces. The read prediction is original iterations less one initial read per entry and one per tail iteration, for each loop containing the raw count access. On the lit uneven input, the predicted reductions in buffer 73 reads per group are 0, 224, 384 or 608. All host counts agree. This measures work in the interpreter. Hardware memory transactions may differ.

**Verified.** Across ten one-group and six 256-group inputs there are 1,760 exact GPU result comparisons, with 80 stable archived main identities. The timed samples compare stock and all-site builds from WinMac via MSC and direct AIR. Each run interleaves the four pipelines in a rotating order, then repeats with the reverse starting order. Each timestamp covers eight dispatches with separate outputs. Drop the first trial, compute the median of eleven paired percentages per order and use both orders per program. The results below are medians across programs. No weighting by captured scene frequency.

## Results

**Preliminary** on the lit uneven fixture. The upper byte of each count cycles through 2, 3, 5, 6, 8, 11, 16 and 24 in the synthetic light records. Three records per lane, replicated across four octets. A two-site program makes 330,752 original body visits at 256 groups and 138,240 in the edited tail. The straight-line work also executes. The stock and edited time columns are separate medians in GPU µs.

| Active sites | Programs | MSC stock → edited | MSC paired | Direct stock → edited | Direct paired |
|---:|---:|---:|---:|---:|---:|
| 0 | 4 | 203.80 → 202.21 | −0.25% | 203.44 → 202.89 | −0.29% |
| 1 | 6 | 201.15 → 193.21 | −3.66% | 203.56 → 196.16 | −3.71% |
| 2 | 10 | 212.58 → 192.38 | −9.22% | 213.20 → 194.97 | −8.94% |

MSC improved in both orders on all 16 active programs. Direct did so on 15 of 16. One direct reverse panel on ee63 was +8.36%, versus −9.69% forward. See [unfiltered pairs](msc/raw/coeff/transfer/paired-lit-uneven.csv). Six two-site programs with no change in host read counts measured −8.79% MSC and −7.56% direct. Removing a load does not explain every improvement. [Host and device subsets](msc/raw/coeff/transfer/summary-lit-uneven.csv).

**Preliminary sensitivity.** With all sites disabled, the overall median changes are −0.98% MSC and −1.07% direct. The build alone can shift timing. To estimate the additional effect, divide each within-program, within-order edited/parent ratio by the corresponding disabled ratio and subtract one. Aggregate by program first. This is a sensitivity check across separate panels. Other paths and hardware activity can still change. [All control rows](msc/raw/coeff/transfer/control.csv) and [per-program calculations](msc/raw/coeff/transfer/adjusted.csv).

| Input | Active sites | Normalized MSC | Normalized direct |
|---|---:|---:|---:|
| Count 2, one original step | 2 | −0.44% | −0.39% |
| Count 8, seven original steps | 2 | −5.65% | −4.43% |
| Uneven | 2 | −8.32% | −7.23% |
| Uneven | 1 | −2.74% | −2.21% |
| Uneven | 0 | +0.63% | −0.19% |

Two other input paths isolate early and late visits. In the [early-only panel](msc/raw/coeff/transfer/summary-early-uneven.csv), 16 active programs gave −6.91% MSC and −7.20% direct. The [later path](msc/raw/coeff/transfer/summary-late-uneven.csv) gave −3.94% and −4.71% across ten active programs. Both orders improved in all these active cases. These use their original paired controls without disabled normalization.

## What the numerical check establishes

**Verified.** Output 292 takes three distinct digests across the four primary lit fixtures in every program, even in the four that do not execute any matched loop. The final output responds to other calculations too. [The additional observer](msc/scripts/prefix_phi.py) follows the incoming edge at the consuming phi and logs each value in lane and visit order. An initial filter incorrectly included unrelated value ID zero. The corrected observer requires an actual registered edge and verifies trace length against exits.

All **16,608 outgoing words** across nine host cases match between original and edited graphs. Each of the 26 visited sites changes on every reached exit when only a selected row is perturbed at fixed count eight. With row one halved, increasing the count from eight to nine changes every observed exit at the eight equality sites. The other 18 sites keep the value, consistent with the different default row. See [internal comparisons](msc/raw/coeff/transfer/outgoing/witness.csv) and [value sets](msc/raw/coeff/transfer/outgoing/values.csv). These are host observations. The device comparison checks final surfaces. Forty-five middle loops remain unvisited in this panel. Additional branch probes are kept separate.
