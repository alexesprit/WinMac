# A guarded loop transform before serialization

[Reproduce](REPRODUCE.md#mask-pass) · [Effect analysis](TRAVERSAL.md) · [Earlier whole-shader experiment](WHOLE-MASK.md) · [Results](rt/raw/ssa-mask/) · [Compiler products](rt/artifacts/ssa-mask/)

**Decision.** Prototype lane-local iteration in the existing symbolic module. Keep the runtime path unchanged. Only use the transformation when ownership, stable input memory and participation are established. On the most expensive retained Resolve hash it helps a distribution with few bits per lane and many across a wave. Shared work, long outlier lanes and input frequencies in actual scenes limit the case for a general switch.

## Placement and contract

**Source.** The [isolated build](rt/scripts/ssa_build.py) uses the retained WinMac compiler after its compute lowering. It queries the existing live layout, before either DXIL bitstream emission or [direct AIR](RT-SSA.md). The [selector](rt/scripts/ssa_plugin.py) works from the current module sent to a subprocess. The [Rust hook](rt/src/ssa_study.rs) checks returned instruction references and applies a plan immediately. No fixed shader IDs, call indices or descriptor numbers select edits. The subprocess simplifies experiments. It is unsuitable for latency-sensitive compilation.

**Source.** The [guard](rt/scripts/ssa_guard.py) restricts the prototype to 32 × 1 × 1 compute and zero LDS. It checks the paired bitwise ORs of a lane mask, a neutral select, the zero exit, the remaining-mask recurrence, first-lane operation, low-bit extraction and ownership branch. It verifies the empty and skip edges return the original payload, state use closure, the 16,384 cap and both split and combined latch forms. Body paths must lead back to the joint update. Inner cycles require a separate bounded form. The instruction allowlist includes arithmetic and raw reads on fixed handles with addresses derived from constants and the root. Raw data offsets may vary per lane. Other collectives, stores, samples, unknown calls and dynamic descriptor selection in the body fail the check.

**Conditional argument.** At most 32 positive iterations remove one distinct bit apiece, so the outer cap never fires. Each lane's payload changes only on bits it owns. For stable valid data, no side effects and lane-independent updates, deleting the other visits preserves the same ascending sequence of updates. The induction starts with each lane's own mask and can stop when that lane runs out of bits. The entry test skips zero masks. A second ablation folds membership to true. A third uses `x & (x - 1)` and compares the new mask with zero. These two extra steps apply only after switching to lane-local iteration. An earlier [counterexample](TRAVERSAL.md#tests-with-defined-ownership) shows why the original membership test matters.

**Unverified.** This proof assumes a well-formed lowered graph, valid shifts and addresses, no read/write aliasing with concurrent work and adequate reconvergence for later operations. Static handle origin alone cannot certify stable memory. The isolated runner sets `STUDY_STABLE_INPUTS=checked` for conditional compilation. That value is an explicit assumption. Only separately CPU-admitted fixtures go to the device for dispatch. Keep the reference for other cases.

## Compiler evidence

**Verified.** [457 used OR sites](rt/raw/ssa-mask/shapes.csv) in 131 graphs yielded [85 edits in 53 modules](rt/raw/ssa-mask/guards.csv). Their multiset of module, raw read count and root count agrees with the earlier AIR pass. [All 81 mutations](rt/scripts/ssa_negative.py) of three candidate shapes rejected that site. [All 78 declined modules and 53 disabled controls](rt/raw/ssa-mask/emitted.csv) regenerated exactly the original DXIL. A first attempt omitted the root signature, losing the RTS0 chunk and its framing. The corrected adapter uses WinMac's original wrapper. The full 519,228-byte 9a6e baseline and inspect-only output match stock. Both alternative libraries in off mode also match their originals.

**Verified.** [424 comparisons](rt/raw/ssa-mask/intrinsics.csv) cover the two local and compact variants of 53 modules at four stages. Each eligible loop loses exactly two OR reductions, one formerly dead, and one first-lane call in live SSA, DXIL and both AIR paths. All other counted named intrinsic frequencies are unchanged. In 9a6e, first-only changes 14 OR / 17 first to 14 / 16. Local yields 12 / 16.

**Verified.** [212 strict PSOs](rt/raw/ssa-mask/comparison.csv) all have changed archived main sections. All 53 local MSC bodies match the earlier post-MSC edit byte for byte. This is useful evidence that the relevant lowering choice can be made in WinMac. Apple still compiles and schedules the resulting code. This comparison says nothing about final runtime relocations.

| Route | Variant | Minimum / median / maximum change in bytes | Grew |
|---|---|---:|---:|
| MSC | Local | −750 / −46 / +1,474 | 15 |
| Direct | Local | −608 / −42 / +1,476 | 15 |
| MSC | Compact | −1,336 / −124 / +1,810 | 23 |
| Direct | Compact | −1,640 / −118 / +1,750 | 21 |

## Timing and correctness

**Verified.** On 9a6e, [ten libraries](rt/raw/ssa-mask/native.csv) match the eight-cell heterogeneous host fixture. [Timing](rt/raw/ssa-mask/time.csv) used 256 groups, eight distinct output pairs per interval and nine rotated samples per path, two orders. All 100 rows agree with the reference, including both typed outputs and guards. All 900 measured intervals pass clock ordering. [Runner](rt/scripts/ssa_device.py) and [validation](rt/scripts/typed_device.py).

**Preliminary.** Median GPU µs per complete 8,192-lane dispatch. First removes only the redundant broadcast, owned folds membership after switching to local. The extra compact cleanup has little reliable advantage. No estimate of real mask frequencies is available.

| Route, distribution, order | Stock | First | Local | Owned | Compact |
|---|---:|---:|---:|---:|---:|
| MSC, disjoint triples, forward | 118.70 | 117.86 | 103.16 | 103.46 | 102.92 |
| MSC, disjoint triples, reverse | 118.00 | 117.70 | 104.38 | 102.68 | 102.93 |
| Direct, disjoint triples, forward | 120.90 | 119.04 | 105.28 | 105.51 | 105.53 |
| Direct, disjoint triples, reverse | 120.01 | 120.28 | 106.52 | 105.75 | 104.67 |
| MSC, 24-bit outlier, forward | 118.97 | 118.56 | 116.96 | 117.27 | 116.20 |
| MSC, one shared record, forward | 102.40 | 102.42 | 102.02 | 102.12 | 101.29 |

## Participation

**Verified static evidence.** [Every exit](rt/raw/ssa-mask/future.csv) can reach its loop again. In the actual [rewritten graphs](rt/raw/ssa-mask/remaining.csv) 53 exit sites have only first-lane calls among the effects screened. The other 32 have paths to sampling, texture gather and other wave operations, including ballots in 31 cases. Reachability counts infeasible paths too. This motivates a separate participation check.

**Verified on instrumented programs.** The [diagnostic](rt/src/ssa_observe.rs) adds two ballots to the live module for 9a6e. One records the mask on the lane's final owned visit. The other intersects the eight per-iteration exit masks. XOR with the two original integer results at their store sites lets the [checker](rt/scripts/ssa_participation.py) recover these masks from independent reference bytes. Under union iteration a lane's last owner set contains everyone with its highest bit. Under local iteration it contains everyone with at least its number of bits. With disjoint triples, these are eight different four-lane groups and one full group respectively. [All 393,216 lane results](rt/raw/ssa-mask/participation.csv) agree across eight fixtures, both routes, and original, local and compact traversal. Every exit intersects to the full wave on these fixtures.

**Verified boundary cases.** A zero cell bypasses the entire outer loop before the live candidate. Setting its low presence bit and supplying a zero secondary word makes it participate in the outer loop while owning no bits. An initial all-lanes assumption failed host validation on this distinction. [Host tests](rt/scripts/ssa_holes.py) cover both encodings for five fixtures including a lane-zero hole, four participating lanes and an empty wave. [60 instrumented runs](rt/raw/ssa-mask/participation-holes.csv) match both predictions and [60 uninstrumented controls](rt/raw/ssa-mask/holes-stock.csv) match original output words, guards and archived code. With one occupied cell out of eight, the two encodings give the original loop 1,024 or 8,192 lane visits at identical outputs. Local visits 1,024 in each case.

**Limitation.** An inserted ballot may affect scheduling. These paths originally bypassed both downstream first-lane calls. They establish neither a general reconvergence theorem nor performance for unseen shaders.
