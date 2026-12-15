# Guarded integer view branches in intact Resolve programs

## What is changing

**Source.** WinMac intentionally handles runtime formats. [The typed reader](../crates/winmac-shader/src/emit/lower/buffer.rs) emits mutually exclusive integer and floating-point operations because selecting after two incompatible loads would be wrong. [The view test](../crates/winmac-shader/src/emit/lower.rs) reads the descriptor's own word. [Bit 31](../crates/winmac-shader/src/emit/shader.rs) means integer, bit 30 adds signedness. MSC retains these choices as AIR branches. The same choices survive the experimental direct path. The duplication begins in WinMac. Dynamic bindings require a fallback.

**Verified here.** [view_guard.cpp](air/src/view_guard.cpp) uses the exact private fixture constructor, layout and command inputs of [the earlier panel](PREFIX-PANEL.md). For all six configurations per program the actual 32-bit root words at 16 and 20 bytes are `16*32` and `272*32`. The argument at Metal index 2 also supplies the view table pointer at byte 32. Fourteen bound views have nonempty R32Uint backing and the integer bit set. The existing host builds 24-byte records at index 0 with GPU address, texture ID and byte length. The texture ID lives at +8. Writes are to slots 290 and 292. Texture 294 checks unwanted effects. See [inputs](air/raw/views/8c9910d177e922b6/views.csv) and [dispatch witnesses](air/raw/views/8c9910d177e922b6/commands.csv).

[The matcher](air/scripts/view_proof.py) traces the exact sign test, table address and unsigned clamped descriptor index to a root and constant byte bias in both access arms. It requires the same access, coordinate and mode with one float and one integer operation. [Guard selection](air/scripts/view_inputs.py) requires membership in the fixture bindings. [Editing](air/scripts/view_build.py) changes one edge decision at a time, preserving other uses of a condition and all address, gap and sign calculations. It never speculates an extra access. This matcher only admits the known library layouts. It is a fixture experiment with snapshot assumptions, not a production proof of table lifetime.

Across 20 complete programs, 19 have 41 reads and two writes matched, one has 37 reads and two writes. That is 856 decisions per backend, using 13 slots per program. Three other read choices per program stay dynamic. The edits remove exactly the corresponding floating operations after cleanup. [Twenty-six deliberately inconsistent records](air/raw/views/negative.csv) fail closed on both paths combined. These malformed cases run only in memory.

## Controls and protocol

**Verified.** The `orig` arm loads retained libraries unchanged. `clean` applies the same serialization and cleanup as the test. MSC uses Apple's `metal-opt -passes=function(simplifycfg,dce),verify` and the original container metadata. [Direct](air/scripts/view_direct.py) checks retained LLVM 14 bitcode against its text, applies CFG simplification and DCE, verifies and rewrites the direct library. `all` selects integer on the proven edges. `read` and `write` independently isolate those operations. All 80 clean/all libraries and eight split libraries passed strict archive reload with width 32. The cleaned MSC main changed in every program. Direct cleanup reproduced all 20 original mains.

The existing Resolve runner uses synthetic inputs and intact, locally held shader bodies. Use one group for a check, then 256 groups in both orders for each of `lit-uneven`, `late-uneven` and `lit.fade.4`. Each trial rotates four libraries. Metal timestamp differences cover eight independent copies per arm, divided by eight. Discard trial zero, use 11 within-trial percentage changes per order. The reported median weights each program, case and order equally. A win in both orders requires two negative medians. The ratio column separately uses the medians of durations in each order. The two summaries can disagree during timing excursions. These are exploratory timings on synthetic resources, with no frame-rate interpretation.

### Archived code on 8c99

| Arm | MSC main bytes | MSC f14 | MSC relocations | Direct bytes | Direct f14 | Direct relocations |
|---|---:|---:|---:|---:|---:|---:|
| Clean | 293540 | 1584 | 67 | 283724 | 1648 | 1 |
| Read | 283456 | 1584 | 1 | 273290 | 1616 | 1 |
| Write | 288098 | 1584 | 67 | 283312 | 1648 | 1 |
| Both | 287160 | 1600 | 1 | 277662 | 1616 | 1 |

[Clean and both](air/raw/views/8c9910d177e922b6/native-clean-all.csv) · [Read and write](air/raw/views/8c9910d177e922b6/native-read-write.csv) · [AIR changes](air/raw/views/8c9910d177e922b6/build-clean-all.csv). The private frame field f14 is described in [Pressure](PRESSURE.md). Shrinking the static text, reducing relocations and improving time are different observations. Even the byte changes do not add. No arbitrary post-link instruction equivalence is assumed.

## Device results

**Verified.** All 1,512 arm checks across the two full panels and the split pilot matched on all 4,536 saved planes, including guard and untouched bytes. [The summary](air/scripts/view_summary.py) joins each arm back to its actual input source and rechecks every plane. Raw samples include initial trial, position, index, microseconds, beginning and ending timestamps. [One example](air/raw/views/8c9910d177e922b6/clean-all/series-8c99-lit-uneven-256-b/device.csv).

**Preliminary.** Negative is faster. Each row has 120 ordered comparisons, 60 program/case pairs, 20 program medians.

| Compared with | Route | Median paired | Median ratio | Wins | Both orders | Order flips | Programs faster |
|---|---|---:|---:|---:|---:|---:|---:|
| Matched cleanup | MSC | −1.62% | −1.71% | 103 | 49 | 5 | 17 |
| Matched cleanup | Direct | −2.08% | −1.99% | 116 | 57 | 2 | 20 |
| Original | MSC | −1.52% | −1.89% | 86 | 34 | 18 | 16 |
| Original | Direct | −1.78% | −1.84% | 95 | 41 | 13 | 19 |

[Summary with extrema, trial counts and per-case breakdown](air/raw/views/summary.csv) · [Full log](air/raw/views/aggregate.log). In the original comparison single-order changes range from −14.26% to +21.44% on MSC and −15.86% to +9.77% on direct. The second run is noisier even on the direct path where cleanup leaves main bytes identical. Direct relative to MSC after the edit was +0.13% and −0.03% on the two panels. There is no consistent backend winner. Against matched cleanup the median static change was −4,309 and −4,776 main bytes, with 16 and 20 decreases. Relocations decreased in just three and one programs. Both routes have some f14 increases.

On 8c99 the read edit alone gave a paired median of −2.63% MSC and −4.86% direct, winning 4/6 and 5/6. The write edit alone gave +2.39% and −1.62%. On direct, the ratio of medians for writes was +0.44%. Even both edits together varied from −13.56% to +3.88% on direct here. This run cannot isolate a reliable write benefit.

**Hypothesis.** A small number of frequently reused combinations of tag bits might justify a cached conditional variant. Do not infer the sign from a program identifier. Establish validated per-dispatch provenance and immutability of table contents and bindings, guard only the decisions specialized, and keep the unmodified route for misses. Check incremental value over the [larger prefix gain](PREFIX-PANEL.md) and measure variant reuse before considering compiler integration. No claim is made about live view distributions.

## Reproduce

Use the private [Resolve dependencies](PREFIX-PANEL.md), the same fixture constructor and [direct AIR tooling](SSA-AIR.md), from `research/`. Existing data is audited in place. The run mode submits only missing cohorts and needs Metal access.

```bash
bash air/scripts/view_audit.sh audit
# In a fresh study directory with its local inputs and dependencies
bash air/scripts/view_audit.sh run
```

[Ordered script](air/scripts/view_audit.sh) · [Guard and proofs](air/scripts/view_inputs.py) · [Negative tests](air/scripts/view_negative.py) · [Build](air/scripts/view_build.py) · [Native check](air/scripts/view_native.py) · [Matched replay](air/scripts/view_device.py) · [Split pilot](air/scripts/view_split.py). `pilot` selects the first program, `rest` the other 19, `panel` all 20. Individual hashes in the panel are also valid. Keep exact shader bodies, libraries, archives, command inputs and outputs in the ignored [local results](air/raw/views/) and [local artifacts](air/artifacts/views/).
