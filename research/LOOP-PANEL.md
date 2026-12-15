# Apple loop reduction in 20 Resolve programs

[Commands](REPRODUCE.md#loop-reduction-panel) · [Initial two programs](ATTRIBUTES.md) · [Guarded prefix](PREFIX-PANEL.md) · [Local raw data](air/raw/loop/) · [Audit](air/scripts/loop_study.sh)

**Decision.** Keep Apple's explicit `loop-reduce` out of the default path. The two earlier positive trials did not transfer reliably. The guarded WinMac prefix specialization has a stronger signal on these synthetic inputs. Neither result predicts a frame time.

## Measured on M5 Pro

Each entry is the median of 40 within-panel changes, followed by the number of programs faster in both library orders. Each panel uses 11 paired observations after trial zero, 256 groups, one 32-lane SIMD group per group. Negative means faster. Timings are preliminary. Compare within a row. The new resources also change later lookup addresses.

| Input | Reduction on stock | Reduction on prefix | Prefix alone | Prefix + reduction vs stock |
|---|---:|---:|---:|---:|
| [Mixed](air/raw/loop/lit-uneven-pairs.csv) | −0.19% · 9 | −0.09% · 9 | −7.45% · 19 | −5.40% · 18 |
| [Late](air/raw/loop/late-uneven-pairs.csv) | −0.19% · 10 | −0.50% · 11 | −1.86% · 16 | −2.07% · 17 |
| [Mixed with active rows](air/raw/loop/reach/lit.fade.4-pairs.csv) | −0.26% · 11 | −0.38% · 12 | −5.75% · 20 | −6.48% · 19 |

**Verified.** 720 output checks across these panels, 144 additional checks at selected optimization cutoffs and 40 diagnostic checks passed on the device. One-group checks precede timed panels. The [four-way host](rt/scripts/nested_replay.py) reuses the same resources, binary archives with strict hits and CPU references. Trial CSVs, argument manifests, original typed dumps and native extracts are local. Input families and admissibility checks come from [the original series](PREFIX-PANEL.md).

## What changed

**Verified.** [Apple typed IR](air/raw/loop/build.csv) and [archives](air/raw/loop/native.csv) cover 20 programs twice, stock and guarded. The `loop-simplify,lcssa` control preserves all 40 native mains and prefixes relative to MSC. Reduction changes every main, with −2,508 to +904 bytes and a median of −493 bytes. Each prefix matches. The `f0` descriptor field stays fixed. The `f14` delta ranges from −32 to +32 and is zero on 22. These are archived fields, not measured bandwidth or elapsed cycles.

[Pass bisection](air/scripts/loop_slice.py) on 8c99 reproduces the exact two endpoint bitcodes. Of 81 loop visits, 27 emitted changes. [Visits 3, 9, 14, 16 and 28](air/raw/loop/slice/visits.csv) introduce five word counters starting at 401, 402, 403, 404 and 424 with step four. They replace one shift left by four, byte additions and five exact right shifts by two. Each edit retains five reads. Across the 20 programs the [corresponding SSA sites](air/raw/loop/reach/sites.csv) have five distinct raw load calls per block, including four adjacent words. The scalar access pattern is visible before MSC.

**Counterexample to local attribution.** None of the 99 backedge blocks per compiler form ran in [480 previous CPU walks](air/raw/loop/reach/previous.csv). Yet limiting the optimizer to visit 28 instead of 27 costs 2.62% and 2.26% on mixed input. With these blocks active, the same difference costs 2.23% and 2.39%. See the [old](air/raw/loop/slice/lit-uneven-pairs.csv) and [new](air/raw/loop/reach/slice/lit.fade.4-pairs.csv) pairs. These data fit a global code generation effect. Allocation, instruction layout and other causes remain unseparated.

## Making execution observable

**Verified.** [Input generation](air/scripts/loop_reach.py) sets the bound at word 460 of slot 65, with vectors starting at 397 and scalars at 420, both striding four words. A final x of 0.25 ends traversal after large predecessors. The `fade` fixtures use zero backing for the remaining components. The `tag` inputs set nonzero signed values and scale at the exact strides. Six zero-backed vectors can share a final zero word with the scalar table. Nonzero tags stop at four vectors.

All 99 stock sites and guarded counterparts ran under the CPU model. The old final buffers still matched on all 20 programs. A separate [WinMac observer](air/scripts/loop_observer.py) consumes the five live words on each executed backedge in 8c99. It folds the original block number and the words one at a time with 32-bit multiply by 16,777,619 and XOR, starting at `0x468f153e`. It replaces one R32Uint payload. A [separate read log](air/scripts/loop_reads.py) uses the unedited graph, checks actual addresses, data and per-lane ordering, and reproduces both observer graphs. Ten cases, 2,640 rows and ten distinct expected buffers [match all four GPU variants](air/raw/loop/reach/observer/gpu.csv). Digest collisions remain possible. This checks diagnostic libraries and does not reveal the exact instruction stream of the unmodified pipeline.

**Verified CPU traffic and static IR.** [Reconciliation](air/raw/loop/reach/observer/load-counts.csv) on mixed input shows 336 additional rows in 19 programs and 288 in one. The net extra raw reads per 32 lanes equal five times those rows plus 336 or 144 extra count reads. Five programs have five conditional count reads plus five further uses. Fifteen have two plus two. The same multiplicities appear in DXIL and typed AIR. Separately 1,024 existing reads per program (768 on 0d0e) move by 48 bytes, from 1428/1520 to 1476/1568. CPU counts describe the modeled accesses. Native load elimination remains an open question.
