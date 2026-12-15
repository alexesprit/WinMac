# WinMac shader research on M5 Pro

[Main report](REPORT.md) · [Reproduction guide](REPRODUCE.md) · [Chronological log](PROGRESS.md) · [Evidence by checkpoint](FINDINGS.md) · [Resume](RESUME.md)

All experiments are isolated here. No game launch or runtime edits. Scripts, authored fixtures and notes are tracked locally. Each direction has its own ignored `raw/` and `artifacts/` for runs, captures, generated code and binaries. For compacted per-run outputs, [restore just the required paths](STORAGE.md) before following older links or rechecking a run.

| Direction | Current result | Evidence |
|---|---|---|
| Native AGX | Execution-checked fields in arithmetic, SIMD operations, divergence and threadgroup addressing. Exact post-link bytes of arbitrary pipelines remain unverified. | [Native report](agx/README.md) · [Uniform inputs](UNIFORM.md) · [Indexed reads](DEVICE-READS.md) · [Resource selection](RESOURCE-BASE.md) · [Read-only placement](BANK.md) · [Narrow fields](SUBWORD.md) · [Pressure](PRESSURE.md) · [Offline controls](OFFLINE-ARCHIVES.md) · [Archive selection](LIBRARY.md) · [Direct sampling fields](SELECTOR.md) · [Sampler relocations](SAMPLERS.md) · [Linked values](POSTLINK.md) · [Image stores](IMAGE.md) · [Signed fields](MODIFIERS.md) · [Unary fields](UNARY.md) · [Cross-stage mapping](NATIVE-FMA.md) · [Branch fields](BRANCHES.md) · [Feasibility bundle](agx/artifacts/study/Report.md) · [Runs](agx/raw/) |
| AIR | Typed MSC bitcode round trips to device execution. Targeted FP16, loop and barrier edits work. General cleanup gave mixed results. | [Remaining FP16 repairs](RESIDUAL.md) · [Optional function constants](SPECIALIZATION.md) · [Format choices](VIEW-FORMAT.md) · [R32Uint controls](WORD-READS.md) · [Lighting sampler bindings](SLOTS.md) · [Descriptor placement](PLACEMENT.md) · [Immutable fields](INVARIANT.md) · [770-library census](CORPUS.md) · [Loop reduction](LOOP-PANEL.md) · [Native row map](ROW-MAP.md) · [Upper-half AIR](UPPER.md) · [Gather loops](VOLUME-LOOP.md) · [Widening control](WIDEN.md) · [MatMul](AIR-MATMUL.md) · [LDS proof](LDS.md) · [Loop and barrier tests](SYNC.md) · [Scripts](air/scripts/) |
| Direct backend | LLVM 23 passes 262 strict RT archive checks and five fresh graph tests. Matched lowering gave similar MatMul times and a small HairOnly gain. | [Pass isolation](ATTRIBUTES.md) · [LLVM writer](LLVM-WRITER.md) · [Lighting](LIGHT-AIR.md) · [Direct SSA](SSA-AIR.md) · [Architecture and LLVM fork](ARCHITECTURE.md) · [Probes](direct/raw/) |
| WinMac and MSC | Analyses for observable half bits, participation and guarded resource selection. The LDS range proof changes 41 archived mains in 770 inputs. Two-slot votes improved HairOnly by about 8% in offline replay. | [Guarded formats](SIGN-KEY.md) · [Mixed bindings](MIXED.md) · [Gather keys](GATHER-KEY.md) · [Internal values](EXIT-VALUES.md) · [20-program lookup panel](PREFIX-PANEL.md) · [WinMac prefix](PREFIX.md) · [Intact coefficient loops](COEFFICIENTS.md) · [Selector controls](SELECTORS.md) · [DXIL loop hints](DXIL-LOOPS.md) · [Source modifier transfer](MODIFIERS.md#end-to-end-attribution-from-wave64-source) · [Ballot reuse](VOTES.md) · [Wave64](WAVE64.md) · [Wave32](WAVE32.md) · [Textures](TEXTURES.md) · [Typed readers](READERS.md) · [Bounds](LDS.md) · [Emitter coverage](msc/raw/demand-summary.txt) |
| Offline replay | Four matched matrix paths and paired lighting trials. At 64 × 1536 × 128 the half-use prototype measured about 189 µs vs 3,783 µs baseline. | [Guarded MatMul](GUARDED.md) · [68 recorded shapes](SHAPES.md) · [Per-run summary](replay/raw/summary.csv) · [Scripts](replay/scripts/) · [Audit](scripts/verify.py) |
| Classification | All 32 Gather pipelines and one compatible atomic writer. Full indirect classification and consumer tests on synthetic resources. Strong order sensitivity at large counts. | [Producer, proofs and paired runs](CLASSIFICATION.md) · [Descriptor transfer](INDIRECT-PLACEMENT.md) · [Fresh command timings](rt/raw/classification/indirect/results.csv) |
| Resolve and Gather | 131 retained graphs now compile via both MSC and direct AIR. 85 ordinary and 19 conditional nested loop candidates. The width proof changes all 124 Resolve programs. 22 intact Resolve programs and all seven Gather programs run on synthetic bindings. The combined changes save about 17% on the later, high-diversity Resolve path. | [Sparse prefixes](SPARSE.md) · [Complete Gather family](FAMILY.md) · [Two-pass Gather](INTERVALS.md) · [Gather volume stores](VOLUME.md) · [Word cost model](WORDS.md) · [Nested reads](NESTED.md) · [22-program test](RESOLVE-PANEL.md) · [Texture width](WIDTH.md) · [Pre-DXIL pass](SSA-MASK.md) · [Whole mask traversal](WHOLE-MASK.md) · [Full Resolve](WHOLE-RESOLVE.md) · [Full Gather](WHOLE-GATHER.md) · [Exponential sensitivity](EXP.md) · [Direct compilation and probes](RT-SSA.md) · [Loop screen](TRAVERSAL.md) · [Resolve slice](SLICE.md) · [Gather samples](GATHER.md) · [Stage hashes](rt/raw/series.csv) |

Timings are exploratory. The reports distinguish device evidence, source analysis, preliminary timings and hypotheses. The full log preserves earlier approaches and corrections.

## Latest checkpoints by direction

- 2026-12-15 23:05:32 · air — Residual study audited before the WinMac prototype
- 2026-12-15 22:48:50 · msc — Trace census of all remaining FP16 repairs
- 2026-12-15 22:42:03 · replay — Upstream refresh at 22:40 UTC
- 2026-12-15 22:23:41 · audit — Worktree cleanup complete with verified recovery
- 2026-12-15 21:05:57 · rt — All 16650 synthetic Gather planes reverified after APFS sharing
- 2026-12-15 20:45:14 · direct — Direct sender and binding controls audited
- 2026-12-15 20:39:41 · agx — Selector study audited before returning to direct AIR
- 2026-12-14 23:14:08 · report — Performance and ABI comparison recorded
- 2026-12-14 23:11:18 · inventory — Local decoder and input backups checked
- 2026-12-14 23:09:14 · architecture — Frontend reuse boundary and upstream comparison
