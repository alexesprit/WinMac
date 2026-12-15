# Does the heap edit help after real GPU classification?

[Starting experiment](PLACEMENT.md) · [Original classifier study](CLASSIFICATION.md) · [Trial tables](rt/raw/placement/) · [Local libraries and streams](rt/artifacts/placement/) · [Ordered audit](rt/scripts/indirect_audit.sh)

**Decision.** Keep the original constant resource table. The earlier 8.7% improvement on repeated synthetic grids did not carry over reliably to a GPU-generated class list. The same edit can be expensive in a single command with multiple active classes. Prioritize work ordering and avoid combining this edit with the deferred volume pass.

## Fresh lists

**Verified on M5 Pro.** [The runner](rt/scripts/indirect_place.py) uses the existing indirect executable without changes. The intact classifier appends to GPU buffers, followed by optional column ordering and an indirect Gather using the selected counter. Each build gets a fresh permutation. The original control and the reassembled control have identical native code. Two further positions use the retagged heap. The heap variant changes only the address space of the outer read-only resource table at Metal index 0. There is no CPU intervention to select the group count inside the command.

All [ten full recipes](rt/raw/placement/full-check.csv) select the complete set of 1,024 tiles. [Ten sparse recipes](rt/raw/placement/part-check.csv) cover 2–560 groups and include both classifier implementations and both output lists. The [coverage table](rt/raw/placement/coverage.csv) counts 5,760 fresh commands and 3,408,768 selected entries, including the excluded first rounds. Every stream passed the set, payload, counter, bounds and sentinel tests. The 6,400 last-round image comparisons matched the expected active regions and untouched background. See [how the membership proof works](CLASSIFICATION.md). All inputs are synthetic.

**Preliminary.** Each entry below is the median of 20 paired changes, ten recipes and two orders. Average the two equivalent controls within each round, compare those averages over eight rotations, and keep the median per order. Negative means faster. The same-code column gives the two median absolute changes for controls within each program class. Separate classifier invocations still permit different permutations. See the [full summary](rt/raw/placement/summary.csv).

| Dispatch | Compiler | Order | End to end | Gather only | Wins | Same-code controls |
|---|---|---|---:|---:|---:|---:|
| Full | MSC | Atomic | +0.80% | +0.57% | 9/20 | 3.54 / 1.59% |
| Full | MSC | Column | −0.09% | +0.04% | 10/20 | 5.76 / 2.74% |
| Full | Direct | Atomic | +0.58% | +0.49% | 9/20 | 2.28 / 5.09% |
| Full | Direct | Column | −11.33% | −11.13% | 16/20 | 4.62 / 3.21% |
| Sparse | MSC | Atomic | +3.23% | +3.38% | 2/20 | 1.80 / 0.98% |
| Sparse | MSC | Column | +1.45% | +1.72% | 8/20 | 2.38 / 2.67% |
| Sparse | Direct | Atomic | +1.71% | +2.09% | 3/20 | 1.63 / 2.77% |
| Sparse | Direct | Column | +1.59% | +1.96% | 3/20 | 1.39 / 0.84% |

## Same list, different order

[The linked executable](rt/scripts/indirect_fixed.py) freezes one classification output within a panel. It uses the same buffer, a copy, row order and column order. The opposite build order starts from a new classification. [Results](rt/raw/placement/frozen.csv) include 3,200 additional exact image comparisons. Sorted lists and copies are checked against the expected payload including high bits and guards.

**Preliminary.** Relative to the original heap and frozen append order, row ordering including its helper saved 48.56% MSC and 47.96% direct. Column ordering saved 51.41% and 47.24%. Copying alone changed time by +1.92% and −0.03%. The heap edit on the frozen unsorted list saved 1.18% and 3.61%, winning only 11 of 20 for each compiler. Full-grid order matters more here than the heap address space. The sparse jobs do not justify unconditional sorting.

## One classifier feeding seven pipelines

The [paired experiment](rt/scripts/indirect_many.py) reuses the existing queue binary, CPU model, payload checks and seven compatible binding maps. It submits all seven indirect consumers with per-class roots and samplers, including zero-count dispatches. For the two-pass modes it checks the shared range stream and runs the existing single writer. Class count, order and storage assumptions come from [the prior queue study](CLASSIFICATION.md#one-classifier-and-seven-consumers). The synthetic class mapping is not verified in gameplay.

**Reading the raw files.** Each invocation uses one compiler throughout the consumers. The legacy host has two pipeline banks named `msc` and `direct`. In the first paired runs these mean original and heap edit, respectively. In the [crossover](rt/scripts/indirect_banks.py) the bank roles are reversed. Read `frontend` and `banks` in each run manifest and the per-library hashes. [MSC](rt/raw/placement/queue-msc/paired.csv) and [direct](rt/raw/placement/queue-direct/paired.csv) tables use the actual frontend. The classifier is unchanged within every comparison.

**Verified.** The initial 12 panels checked 1,872 commands and 2,880 bookend images. Twenty additional crossover panels checked 1,440 commands and 3,200 bookend images. These include the same PSOs in both banks, changes only to inactive classes, changes to every class and changes to each active class in isolation. Every expected output passed. [Queue contrasts](rt/raw/placement/queues.csv) give the individual changes.

| Active classes | Compiler | Pass | First change | Swapped | Identical | Only idle changed |
|---|---|---|---:|---:|---:|---:|
| One | MSC | Intact | −10.00% | −11.90% | −16.40% | −3.75% |
| One | Direct | Intact | −6.97% | −0.56% | −0.57% | +6.67% |
| Four | MSC | Intact | +20.92% | +9.86% | −2.01% | +1.98% |
| Four | Direct | Intact | +15.89% | +20.93% | −1.31% | −6.34% |
| One | MSC | Split | +19.97% | +18.41% | −1.65% | −0.14% |
| One | Direct | Split | +21.41% | +17.29% | −0.44% | −0.89% |
| Four | MSC | Split | +14.76% | +10.49% | +0.26% | −0.47% |
| Four | Direct | Split | +11.97% | +12.10% | −1.30% | +0.07% |

**Preliminary and corrected.** The one-class speedup fails the identical-program control. On the four-class input, retagging just class 2 (384 entries) adds 5.75% MSC and 3.99% direct. Class 18 (448 entries) adds 3.06% and 4.46%. Smaller classes are mixed. Those per-class changes do not add up linearly. The four-class and split losses persist when bank roles change. The evenly mixed seven-class recipe has less than 0.33% change on both intact routes. Neither instruction count nor any one class count predicts benefit.

**Hypothesis.** Descriptor setup, active work, memory ordering and private storage interact. These tests do not separate all four. A useful future measurement needs an owner-supplied dispatch trace with actual class sizes, resource lifetimes and tile order. Retain the baseline without it.

## Reproduce

Use `bash rt/scripts/indirect_audit.sh` from `research/` after the [classifier](CLASSIFICATION.md) and [AIR variants](PLACEMENT.md). It verifies the saved trials without a GPU. `bash rt/scripts/indirect_audit.sh run` on fresh placement output reuses the existing compiled hosts and needs about 20 GiB. To isolate a pilot on the saved files run `python3 rt/scripts/indirect_place.py audit full msc 0 5`. The per-program directories retain the actual payload orders, libraries, timings and output surfaces.
