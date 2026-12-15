# Moving the coefficient experiment into WinMac

[Motivation and AIR controls](COEFFICIENTS.md) · [Rust pass](msc/src/study_prefix.rs) · [Mutation tests](msc/src/prefix_checks.inc) · [Panel](msc/raw/coeff/panel/) · [Replay](msc/raw/coeff/gpu/) · [Commands](REPRODUCE.md#winmac-coefficient-specialization)

**Verified.** A private copy of WinMac can apply this rewrite before both serializers. The earlier AIR experiment selected two sites by hand. The Rust matcher uses no identifiers. The intact 9a6e program has five sites. A synthetic trace reaches only two. Alternative arms select those two or the remaining three to measure collateral effects. All observations below refer to existing local programs with synthetic inputs. No scene count distribution was available.

### Contract and checks

**Source.** [Installer](msc/scripts/prefix_build.py) copies the existing nested-mask study, calls the pass after the optional ownership edits and before the live export and DXIL writer. Its input is WinMac's cleaned `Module` and folded `Plan`. Inspection first checked physical edges against printed edges. The caller must have established stable, disjoint, valid inputs and must explicitly opt in. Annotation of an SRV alone cannot guarantee this. The implementation is a research hook.

- Require three live i32 phis, dedicated empty predecessor and exit, one self-edge, the unit trip and index increments from zero and one, an unsigned cap of 16,384, and an upper-byte bound. Accept the two exit predicates separately. Require four selections for each tested index, a pure arithmetic subset, the carried bitcast and a single outgoing result via a phi.
- A raw count read must be an aligned one-component annotated heap SRV, invariant in the loop. Issue it on actual entry. Never move it across the enclosing guard. Keep the original read in the bounded tail. Exclude additional loads and other effects.
- Generate seven predicated steps, substituting the true or false operand of each known row test. Carry the selected bits after the first completed step. Retain a sticky completion bit for equality. The unsigned comparison stays true as long as the index increases without wrapping. The original cap guarantees that property here. For remaining iterations all row tests are false. Keep both original counters, backedge and exit tests. Split the new edges and merge the result at the existing exit.
- [Independent checker](msc/scripts/prefix_proof.py) substitutes the original SSA operands for each fixed step. It compares expression trees, counted effects, guards, seeds, remaining tail for symbolic state, merge and every surrounding live definition and branch after block remapping. This checks the transformation relative to the original semantics. It assumes stable input reads and correct lowering of the arithmetic.

### Breadth and attribution

**Verified.** The independent [four-column scan](rt/scripts/coeff_scan.py) and the Rust matcher agree on 187 sites in 58 of 124 Resolve programs, zero in seven Gather. Eleven unrelated loops declined. All 131 layouts and roots match. The 73 untouched SSA and DXIL outputs are byte-identical. [Guard controls](msc/scripts/prefix_controls.py) rejected all 2,601 single-operation mutations before serialization. The tests keep the original plan fixed and then restore the instruction. Rebuilding all 58 controls and edited graphs matched prior hashes. See [checks](msc/raw/coeff/panel/checks.csv), [proof](msc/raw/coeff/panel/proof.csv) and [guard log](msc/raw/coeff/panel/guard.csv).

**Verified.** No four-column signature remains at any of the four IR boundaries. [Static IR](msc/raw/coeff/panel/ir.csv) gains 14 FMA and seven saturate calls per site in MSC AIR, 12 and six in direct AIR. The SSA integer-select count falls in all 58, but total DXIL selects rise in 20. The pass changes dynamic work by expanding static code. All 116 strict loads succeed with 32×1×1 and zero static threadgroup bytes. Each main differs. The observed f0 register proxy is unchanged throughout. Median frame change is zero. [Frame interpretation](PRESSURE.md) is empirical.

| Route | Archived main delta in B, min / median / max | Main grows | f14 lower / equal / higher |
|---|---:|---:|---:|
| MSC | −3,338 / +1,043 / +3,588 | 44/58 | 10 / 35 / 13 |
| Direct | −1,354 / +1,084 / +3,460 | 45/58 | 20 / 27 / 11 |

The [native table](msc/raw/coeff/panel/native.csv) checks each object against the archived body and preserves input, library and archive digests. Bytes refer to archived mains. The instruction stream after linking remains unverified.

### Intact focus dispatch

**Verified.** Reused [earlier fixtures](rt/scripts/coeff_early.py) and [counter host](rt/scripts/coeff_two_sites.py). Eight exported graphs across 13 cases and two group counts pass 208 interpreter comparisons with the ownership overrides off. The bit-for-bit comparisons include three full 128 KiB surfaces and the observed 154 handles. All 16 libraries pass one-group checks and 256-group forward and reverse tests, 624 comparisons. [Original main hashes](msc/raw/coeff/air_native.csv) match the precursor AIR study for all four parents. The 12 edits differ, including the single equality edits, so the extra three sites cannot explain every difference.

**Preliminary.** First paired run with 256 groups. Each timed observation encloses eight dispatches. Drop trial zero, pair the next five by trial, aggregate the two orders. The percentage is computed on paired samples and can differ slightly from the ratio of separately reported medians.

| Uneven counts | Parent µs | All sites µs | Paired difference |
|---|---:|---:|---:|
| MSC | 221.89 | 202.93 | −8.77% |
| Direct | 212.22 | 198.40 | −6.36% |
| MSC with ownership | 179.42 | 171.10 | −4.78% |
| Direct with ownership | 175.12 | 167.69 | −4.02% |

See [combined timings](msc/raw/coeff/combined.csv) and [original visits](msc/raw/coeff/visits.csv). The uneven case cycles counts 2, 3, 5, 6, 8, 11, 16, 24. The five-count stock MSC orders disagree (−3.04% and +14.58%). A fresh test below checks order sensitivity.

### Order and site controls

**Verified.** The static selector shape can cover loops this input never visits. One group's original uneven CPU trace selected blocks 498 and 1134, leaving 772, 794 and 811. The latter three were also unvisited across all 13 larger fixture inputs. The [trace driver](msc/scripts/prefix_controls.py) only uses block numbers for this diagnostic. It repeats the graph proof after checking the source. Another 104 whole host comparisons, 624 comparisons on the [placement panel](msc/raw/coeff/placement/) and 64 in the [duplicate controls](msc/raw/coeff/adjacent/) passed. Parent and joint bodies have identical digests between panels.

**Preliminary.** The eight-library placement run is noisy. On the uneven stock MSC case the baseline rose to 271.32 µs and the two paired changes were +1.55% and +2.33%. On count five they were +5.81% and −12.41%. The same set of binaries had previously given a different answer. The [four-way control](msc/scripts/prefix_adjacent.py) loads identical archives in the order parent, full, parent, full. A separate run loads parent, full, two visited, three dormant. Rotate the start index each trial. On the duplicate panel form a per-trial ratio of the two full samples' mean to the two parents' mean, then take the median over eleven trials after warm-up. On the split panel pair by trial. [Raw paired results](msc/raw/coeff/panel/adjacent.csv) and [unfiltered repeat](msc/raw/coeff/panel/placement-repeat.csv).

| Uneven, compared with the respective parent | Duplicated full | Full in split panel | Visited only | Dormant only |
|---|---:|---:|---:|---:|
| MSC | −9.00% | −9.15% | −9.13% | −0.52% |
| Direct | −7.07% | −7.10% | −7.02% | +1.94% |
| MSC with ownership | −4.94% | −4.81% | −4.32% | −0.55% |
| Direct with ownership | −3.56% | −4.38% | −5.65% | +0.49% |

On count five, stock MSC is −2.30% and −2.80% on these panels. The initial slowdown did not repeat consistently. A few long samples still spoil paired estimates. For example the five-count direct duplicate comparison gives −10.97% despite individual slot medians of 201.40, 194.58, 202.02 and 193.83 µs. The [raw trial sequence](msc/raw/coeff/adjacent/five-direct-stock-double/device.csv) includes a 336.56 µs parent observation. No samples were silently discarded.

**Interpretation.** The uneven case shows a recurring benefit when editing exercised sites. The magnitude depends on the run, and the test does not support a general rule for pruning dormant sites. Keep the stable-input requirement, the bounded tail, and the unmodified fallback. Check other programs and count distributions before considering deployment.
