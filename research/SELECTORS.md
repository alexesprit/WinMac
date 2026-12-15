# Repeated coefficient selection in Resolve

[Commands](REPRODUCE.md#resolve-coefficients) · [Retained loop](SLICE.md) · [Native pressure controls](PRESSURE.md) · [Saved measurements](air/raw/rows/) · [Address proof](air/scripts/rows_model.py)

**Preliminary result.** In a 21-block region of one Resolve program, seven specialized steps with one early exit after the third step and a loop for the default row improved most active tests. A count of five can be slower. This is a candidate for full-program tests. The record types, resource contents, count distribution and masks here are synthetic. No full-program or frame-time speedup follows from these numbers.

## Why these loads

**Verified IR measurements.** [Count flags and calls](msc/scripts/memory_ir.py) over the three stages of 131 Resolve and Gather programs and the DXIL/MSC pairs of three replay programs. None of the 399 main functions contains a volatile token. The large forced-order penalty in [the pressure test](PRESSURE.md) has no direct analogue in these flags. The [census](msc/raw/lifetime/memory.csv) classifies typed address-space loads via SSA pointers separately from resource calls. Its atomic family includes two MatMul `air.atomic.fence` calls, also counted as fences. Loads without this address spelling go into the residual column.

**Source analysis.** [Backward liveness](msc/scripts/live_ir.py) assigns phi operands to incoming edges, iterates the live sets, then verifies an instruction walk against block boundaries. The [265 measured peaks](msc/raw/lifetime/peaks-all.csv) count SSA names. They give neither physical register allocation nor a cost model. A vector counts as one name, predicates may not need a general register, and the final compiler may reschedule or rematerialize values. The small-integer proof covers simple extends, masks, shifts, bitwise joins and merges. The columns below are separate medians. Load counts exclude values already classified as small.

| AIR | Functions | Peak names | Direct load results there | Proven to fit signed or unsigned 16 bits there |
|---|---:|---:|---:|---:|
| Resolve via MSC | 124 | 286 | 103 | 9 |
| Resolve direct | 124 | 309 | 84.5 | 8 |
| Gather via MSC | 7 | 226 | 84 | 1 |
| Gather direct | 7 | 249 | 81 | 2 |
| HairOnly via MSC | 1 | 207 | 44 | 21 |
| Other captured lighting via MSC | 1 | 197 | 41 | 11 |
| MatMul via MSC | 1 | 112 | 8 | 11 |

**Source analysis.** The 9a6e MSC peak has 289 names including 121 loads, near a set of synchronized selection chains. A related loop occurs in the earlier CPU-checked region. The first experiment uses that region, a distinct site from the peak.

## Exact changes and checks

**Verified.** The [model](air/scripts/rows_model.py) checks the [four chains](air/raw/rows/layout.csv) separately. Across 248 legal records, all 7,936 source addresses equal `record + 160 + 32*row + 4*column`. The result order differs from the physical column order. There is a first row calculation before entering the loop. Count zero skips it, count one skips the inner loop, count two executes one inner step. Index 1 through 7 selects the corresponding row. All later iterations use row zero. Exhaustive selection checks include the original 16,384 bound. The actual 8-bit count reaches at most 254 inner steps. In the fixture the count and coefficient regions are read-only.

* [Address selection](air/scripts/rows_build.py) uses an integer check before computing the address. Scalar and vector loads reduce 76 AIR load sites to 52 and 49 respectively. Both forms produce byte-identical archived main bodies on each traversal. The scalar change alone regressed union traversal by up to 21.63% on the primary mixed masks despite fewer native bytes.
* [Peeling](air/scripts/rows_build.py) preserves every loop-carried multiply, early-exit condition and hard guard. [Splitting](air/scripts/rows_tail.py) bounds the original selection loop at seven and branches to a separate default tail. Apple produced **identical archived mains** for these two lowerings in both traversal modes. Explicitly duplicating all seven steps in the input is unnecessary to obtain this result here.
* [Predication](air/scripts/rows_tail.py) replaces a prefix exit with a select on the carried bits of the next step. Speculative steps are pure arithmetic and reads of the same immutable count. This needs proof of safe speculation, convergence, immutable inputs and no observable side effects. [Window variants](air/scripts/rows_windows.py) retain chosen exits, with step seven always guarding the fallback. Calculating eight multipliers upfront and selecting one per iteration was another successful but usually slower alternative to full predication.
* Each [strict dispatch](air/scripts/rows_run.py) uses the old mask ABI, 64 threads per group, 32 per SIMD group. Output guards, IDs and full payloads are checked. The intentionally wrong default-only control differed in 1,680 words on nine of 12 probe masks for each traversal. All accepted changes matched the union baseline bit for bit. The independent linear host traversal shares the extracted arithmetic with host intrinsic implementations. It agreed to less than 2.39 × 10⁻⁶ maximum absolute difference divided by max(1, |host|). [Instrumented host counts](air/scripts/rows_hist.py) also reproduce each original CPU output byte and every step count.
* [Observed fields](air/raw/rows/windows-r9-native.csv) on the union parent and final candidate were f0 77 and 65, frame f14 zero on both. The native main grows from 8,636 to 9,006 bytes. The address-selected version has peak 62 names, 7,488 bytes and f0 66. Register pressure and code size alone do not predict the ordering.

## Measured tradeoff

**Preliminary.** The [runner](air/scripts/rows_check.py) pairs one-dispatch GPU times by trial against the corresponding parent, once with program order reversed. Each row uses 4,096 lanes, 12 trials, two orders and nine primary mask patterns. For each pattern and order take the median paired percentage, then the median of the 18 results. Controls 9–11 are empty, full and very sparse. Their results are saved separately in the same files. Union and lane are distinct pre-existing mask traversals. A negative change is faster.

The [schedule screen](air/raw/rows/windows-r9-times.csv) selected the third-step exit. At uniform count two, full predication had cost about 2–3%, while keeping that exit saved about 6–8%. In the 0–8 mix, no fallback iterations ran. In 0–63, about 79% of 25,352,412 inner steps were fallbacks. All candidate screen results are in `sweep*`, `tail*` and `windows*`. Freeze the split before changing branch assignments, coefficients and counts for the [held-out run](air/scripts/rows_hold.py).

| New count input | Inner steps on CPU over 12 masks | Union | Lane | Faster observations out of 36 |
|---|---:|---:|---:|---:|
| [0 or 1](air/raw/rows/hold-inactive-times.csv) | 0 | 0.0% | −0.3% | 21 |
| [3](air/raw/rows/hold-tiny-times.csv) | 1,686,224 | −9.0% | −11.9% | 36 |
| [5](air/raw/rows/hold-mid-times.csv) | 3,372,448 | −2.8% | −7.4% | 24 |
| [9](air/raw/rows/hold-past-times.csv) | 6,744,896 | −15.2% | −19.9% | 36 |
| [Mostly 0–2](air/raw/rows/hold-rare-times.csv) | 760,575 | −3.0% | −7.1% | 36 |
| [Uneven 2–24](air/raw/rows/hold-uneven-times.csv) | 6,420,410 | −16.6% | −24.8% | 36 |

The uneven, lane-varying dense mask (case 4) took 172.77 → 163.81 µs with the union and 230.80 → 147.24 µs with per-lane iteration, averaging the two order medians. Count five on that same mask went 160.48 → 166.31 µs with the union. On the inactive control, absolute case 4 times differed fourfold between orders while within-order paired changes were below 1%. Use the saved individual timings. Close differences may reflect clock or scheduling noise.

**Hypothesis.** A bounded prefix lets the final compiler consume each coefficient near first use, simplify constant selections, and avoid divergent early exits. The observations separate the repeated fallback and prefix effects, but they do not measure issue stalls or occupancy. A real optimization needs to transfer to an intact program under representative counts and leave other control flow unaffected.
