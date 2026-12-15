# Does the longest mask traversal predict time?

[Reproduction](REPRODUCE.md#additional-word-and-branch-controls) · [Inputs](rt/scripts/word_cases.py) · [Semantic checks](rt/scripts/word_check.py) · [Model](rt/scripts/word_forecast.py) · [Nested reads](NESTED.md) · [Original busiest-lane hypothesis](WHOLE-MASK.md#control-for-the-busiest-lane)

**Finding.** Moving the same 64 records among owners changes the preliminary saving from about 45 to 0 µs on the first two orders. All cases remove the same number of lane visits. For prioritizing profiles, use the reduction in the number of iterations the entire SIMD group must execute. The predicted absolute savings failed under a later change in GPU conditions.

## Go beyond the first word

**Source.** With the synthetic bindings, slot 89 has eight 32-bit words per cell. The high 24 bits of the first word are the first 24 lights. Flags 0 to 6 make the next seven words eligible. Word `w` bit `b` selects record `32*w+b-8`. Each record uses 512 bytes. Word 7 bit 31 starts at byte 126,464. This is the last of 248 addressable records in this scheme.

**Verified.** The [nine controls](rt/raw/words/host-all-1.csv) include the last bit, the low bit of word 1, a gap, several partial owner distributions, a case with twelve lanes skipping all words, empty words with live flags, and shared versus distinct selections across all words. A separate host model derives the selected records, address, first active lane, active subgroup and expected operand of each broadcast. It also checks handle types and ranges, bounded accesses, later retry loops and exact output addresses. All seven programs run both stock and transformed through MSC and direct AIR. Every [one-group result](rt/raw/words/series-check.csv) matches, 252 rows. On 9a6e a further 32 timed rows at 256 groups of 32 lanes also match every word and guard. The same original and compiler-generated archives from [the first test](NESTED.md) are required.

**Preliminary.** These [paired results](rt/raw/words/gain.csv) use 9a6e and two orders. Lane visits count active lanes across all header iterations in one group. Useful body visits match the last number of each pair. Times are µs per 8,192 lanes. The guard changes only traversal and its paired broadcasts.

| Input | Header lane visits | MSC saving | Direct saving |
|---|---:|---:|---:|
| Three disjoint groups with gaps | 768 → 96 | 17.87 / 19.75 | 18.74 / 19.60 |
| Eight words with distinct owners | 2,048 → 256 | 53.08 / 53.07 | 51.66 / 51.22 |
| Eight shared words | 256 → 256 | −2.51 / −0.38 | −0.14 / −0.55 |
| Skewed ownership | 320 → 56 | −0.20 / −0.63 | 0.23 / 1.43 |

## Test an ownership prediction

**Hypothesis.** For each word take the number of bits in the wave union, minus the maximum per-lane population in that word. Sum over words. A second estimate subtracts the mean lane population. Fit both through zero on the four prior 9a6e inputs. The fitted time saved per eliminated step is 0.92943 µs for the first estimate or 0.91275 µs for the second at this dispatch size. The [eight new fixture and prediction hashes](rt/raw/words/forecast/predictions.csv) were frozen before device work. All 32 new one-group and 96 timed compiler results passed. Each of the 1,152 timed intervals covers eight GPU dispatches. The reported times use one dispatch as unit.

**Verified configuration.** For each chunk test the 64 records, useful work, aggregate ownership count, and count per lane are fixed. Every lane owns eight records in total. A word goes to four, two, or one of the eight cell classes. Each such owner takes two, four, or eight records respectively. All three independent-variable changes happen through the ownership table. There is one executable per compiler and policy.

**Preliminary [held-out measurements](rt/raw/words/forecast/held.csv).** Median of four paired savings over the first two orders and both routes, µs. Cases other than the three below are in the linked table. Mean absolute error across all eight medians is 2.60 µs using the longest lane and 11.98 using lane totals. The two models give similar estimates outside these three cases.

| Owner chunk | Group iterations before → after | Longest-lane prediction | Lane-total prediction | Observed |
|---|---:|---:|---:|---:|
| 2 | 64 → 16 | 44.61 | 51.11 | 45.26 |
| 4 | 64 → 32 | 29.74 | 51.11 | 30.65 |
| 8 | 64 → 64 | 0.00 | 51.11 | 0.42 |

**Verified negative.** A [third order](rt/raw/words/forecast/third.csv) tested the large spread on the mirrored, two-owner case. The predictions failed as absolute times. Mean absolute error of the longest-lane model per route and input was 6.83 and 1.96 µs in the original orders, then **96.88 µs** in the third. All three retained. For chunk 2 the MSC stock median rose from 237–239 to 878 µs. [Independent calibration](rt/raw/words/forecast/clocks.csv) compares every interval with raw paired timestamps and bounds their span by full command-buffer times. Those times rose from 129–132 to 407 ms. CPU and GPU samples match independent Mach time. Aggregate [device utilization](rt/raw/words/independent.log) was 68% shortly after tests ended. No thermal warning was recorded. These observations cannot distinguish competing GPU work, frequency changes or scheduling.

**Recommendation.** Use the word-level statistic to select test inputs. Retain a common-ownership control. Track utilization and pair dispersion as well as timestamps before interpreting small differences. There is no measured distribution of these mask words for a live scene and no justification for a fixed microsecond threshold in WinMac.
