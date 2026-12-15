# Coefficient selection in intact Resolve programs

[Commands](REPRODUCE.md#intact-coefficient-loops) · [Isolated schedule experiment](SELECTORS.md) · [Conditional AIR transform](rt/scripts/coeff_pass.py) · [Trials](rt/raw/coeff/) · [One-site summary](rt/raw/coeff/summary.csv)

**Decision.** Keep the existing compiler path. Investigate record count and active-mask distributions before promoting finite loop specialization. The gain from earlier [ownership work](WHOLE-MASK.md) can absorb almost all of a gain measured on its own. Re-evaluate both changes together on any more representative inputs.

## Origin and eligibility

**Verified IR.** The [scanner](rt/scripts/coeff_scan.py) follows four chains with a common set of induction comparisons and an ending case at seven. Across all 124 Resolve and seven Gather programs, [187 such signatures](rt/raw/coeff/sites.csv) occur in 58 Resolve shaders at each of WinMac SSA, DXIL, MSC AIR and direct AIR. Each program has the same ordered list of first-case numbers across stages. The chains are already present before MSC. Thirty-four of the 187 retain a raw count-like load in the loop through DXIL and MSC. Direct AIR has none within the matched blocks. The 58 programs sum to 6.767 ms in the earlier rounded profiling table. No measured fraction of that time can be assigned to these loops from the profile.

**Source and verification.** The [conditional screen](rt/raw/coeff/eligible.csv) further requires three phis, one evolving value with a single exit phi, step one from index one, an independent counter starting at zero, a 16,384 guard, an upper-byte bound and effect-free arithmetic other than a possible immutable count reload. Of the 187 signatures, 123 loops across 48 programs on each backend pass the first guard, including six MSC name-pressure peaks. The other 64 start their comparisons at two. The two classes are independently tested below. In a runtime application one must establish non-aliasing and stability of the referenced memory, as well as the same intrinsic, floating-point, control and convergence semantics. The census is a syntactic screen.

## An exercised full program

**Verified.** [All 182 previous typed CPU walks](rt/raw/coeff/previous.csv) missed all five matching sites in 9a6e. A branch at WinMac b1130, reached in 166 walks, consumes bit 24 of word 6 of a synthetic 512-byte record in slot 73. The high byte of word 15 determines the count. The [new fixtures](rt/scripts/coeff_fixture.py) use those fields, and one varying coefficient within the four-word rows. A half-weight row and a row forced to zero independently change the final typed color. The one-group wrong-row programs each change all 32 active color words. These are actual output checks, not just visit counts.

The original and local-owner [CPU references](rt/raw/coeff/host.csv) agree on all bytes and expected addresses for 13 layouts each at 32 and 8,192 lanes. Checks include 131 resource handles, two R32Uint output views, unused texture and untouched storage, exact cell ownership, inner steps, and absence of unmodeled operations or nonuniform first-lane use. Nonuniform execution masks are allowed. Only b1134 of the five sites executes on these layouts. The rewritten region corresponds to MSC block 53749 or direct AIR b1134.

**Verified native evidence.** [Count-only motion and repack controls](rt/raw/coeff/metadata.csv) reproduced their respective archived mains exactly. The remaining schedules change the mains. The MSC middle split grows from 288,446 to 289,770 bytes, with private-frame proxy 1,616 → 1,600 bytes. Full prefix predication retains 1,616. Direct variants retain 1,648. All f0 values here are 126. The [restricted matcher](PRESSURE.md) detects candidate private-access sites. Counts on such a large program cannot attribute dynamic spill costs to this one loop.

## Does the slice result transfer?

**Verified method.** [Stage counters](rt/scripts/coeff_time.py) cover eight dispatches with separate outputs per sample and strict pipeline archive reload. The first study has eight timed samples per program after warmup. The [second study](rt/scripts/coeff_join.py) uses seven, crossing two traversal modes and three schedules. Both reverse program order and rotate the starting program every trial. All 572 program/layout/order rows passed the CPU and archive checks. No observed timing interval overlaps. The [paired table](rt/raw/coeff/paired.csv) retains both comparisons against the original and local parent. Percentages use within-trial ratios and times use medians, then average the two order results. Close effects are noise-sensitive.

**Preliminary.** GPU microseconds on the second panel. The local traversal column uses the previous optimization by itself. Predication specializes indices one through seven and drops all intermediate loop-exit branches for that prefix, retaining bit-preserving state updates.

| Synthetic records and backend | Original | Predication | Local traversal | Both |
|---|---:|---:|---:|---:|
| 24 spread, MSC | 142.56 | 136.98 | 109.00 | 109.42 |
| 24 spread, direct | 141.59 | 133.79 | 109.58 | 108.46 |
| Eight shared, count eight, MSC | 116.01 | 115.63 | 116.30 | 114.76 |
| Eight shared, count eight, direct | 117.07 | 114.22 | 116.84 | 114.27 |
| Eight shared, count 28, MSC | 132.86 | 117.94 | 132.98 | 117.43 |
| Eight shared, count 28, direct | 132.44 | 117.71 | 131.96 | 117.32 |

**Preliminary negative result.** On spread, the first panel showed full peeling with a branch after every step cost 5.06% MSC and 4.58% direct. On the second panel, leaving out the count-28 stress case, the unweighted median incremental gain from predication over local traversal is only 0.41% MSC and 1.20% direct. The large count-28 benefit comes from a synthetic case with 1,310,720 fallback iterations out of 1,769,472. Actual counts are unknown. Keep this as an optional specialization experiment.

## Two simultaneous sites and the equality trap

**Verified.** An [earlier branch](rt/scripts/coeff_early.py) of the same program enters b498 in addition to b1134. It uses the same 512-byte records but a different computation before the loop. Step one and steps after seven take the default for that site, row one. Its comparison tests equality, so once a lane reaches its exit count, its next comparison can be false. Simply using the previous comparison to suppress the next update loses the exit on counts 2, 3, 5, 6 and 7 for the middle schedule. Retain an OR of all completion predicates since the last real branch. The corrected [control-only differential](rt/raw/coeff/exits.csv) passed 2,048 tests, covering all byte counts, including artificial entries at counts zero and one. The [refusal tests](rt/raw/coeff/refused.csv) reject 34 structural changes. The [extended guard](rt/raw/coeff/eligible-eq.csv) conditionally covers all 187 signatures per backend in memory. Only two sites on one program were dispatched in these edits.

**Verified experiment.** Reuse the [nested selection fixture](NESTED.md) and its conditional paired ownership optimization. Neither the unsafe outer-only transformation nor the incorrect completion rule is used for GPU timing. Keep the original 154 handles, simultaneous width and selection checks, typed view addresses and texture proof. A constant 28 exceeded the CPU safety limit on the earlier branch and was excluded. All 13 other [host fixtures](rt/raw/coeff/early/visits.csv) passed in both ownership modes and group counts. All 208 one-group and 416 large [device comparisons](rt/scripts/coeff_two_sites.py) matched both typed buffers and texture. The uneven case executed 205,824 earlier steps and 124,928 later steps per dispatch at 8,192 lanes.

**Preliminary.** Microseconds per dispatch in the [two-site comparison](rt/raw/coeff/early/combined.csv). Five measured samples per order after warmup, each enclosing eight dispatches. The fifth column of measurements uses the existing nested ownership change alone. The last column applies full prefix predication at both sites in addition to that change.

| Count and backend | Original | Earlier only | Later only | Both sites | Ownership | Ownership and both sites |
|---|---:|---:|---:|---:|---:|---:|
| Disabled, MSC | 178.88 | 178.93 | 180.95 | 178.49 | 160.45 | 159.92 |
| 2, MSC | 201.56 | 200.90 | 204.20 | 201.34 | 169.11 | 169.61 |
| 8, MSC | 214.65 | 204.47 | 207.87 | 201.11 | 173.67 | 169.72 |
| 8, direct | 204.93 | 197.82 | 200.34 | 196.80 | 170.08 | 165.79 |
| Uneven 2–24, MSC | 221.51 | 209.42 | 214.07 | 202.99 | 179.02 | 171.58 |
| Uneven 2–24, direct | 211.93 | 202.06 | 205.75 | 198.72 | 174.02 | 167.21 |

The incremental paired reduction on uneven counts was 3.80% and 4.74% MSC and 3.93% and 3.70% direct by order. Effects at count two or with the flag disabled are close to noise. At count eight the incremental changes were about 2.09% and 2.50%. This justifies testing an isolated backend-independent implementation under the same assumptions. The full program still uses a large [private frame](rt/raw/coeff/early/native.csv), 1,600–1,664 bytes across variants. No inference about real counts, scene speed, occupancy or post-link bytes follows.
