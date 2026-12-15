# Lighting through the live WinMac graph

[Graph front end](direct/scripts/light_graph.py) · [AIR selection](direct/scripts/light_air.py) · [Paired results](direct/raw/light-pairs.csv) · [Stages](direct/raw/light-pairs-stages.csv) · [Commands](REPRODUCE.md#direct-lighting-replay)

## Scope

**Verified.** The [matrix graph path](SSA-AIR.md) extends to HairOnly, the two-slot vote variant and the non-Hair companion, including full control flow, the two 32-lane halves, structured buffers and atomics. The three live graphs have 3,412, 3,298 and 3,171 dx.op calls. Each call multiset agrees with its DXIL reference. Emission uses the graph without DXIL serialization or MSC. It still inherits WinMac's DX-specific lowering and its semantic limitations. Device validation uses the retained PR68/71 harness, synthetic resources and existing checks. This is evidence about those inputs, with no claim that all branches were executed.

**Source.** [The host](replay/artifacts/tool/tools/metal/frame-replay/mask-lighting.h) binds the descriptor heap at 0, the sampler table at 1 and 48 bytes of top-level arguments at 2. The table bases occupy words 4 and 5. The formats pointer is at byte 32. Byte 40 points at four 24-byte sampler records. Resource addresses are at byte 0 and texture IDs at 8 in the heap records. Structured addresses multiply the element index by the annotated stride then add the field byte offset. The translator restricts typed access, scalar system values, explicit-level sampling, array rounding, depth comparison, global atomics and arithmetic to observed modes. It rejects unknown operations. The lighting host binds distinct views and controls dispatch order. A general backend would require an actual resource contract, not just type tags.

**Verified.** In 45 paired runs on seven fixture types, all resolved planes agreed byte for byte across all compared GPU paths. The [checker](direct/scripts/light_check.py) re-reads the raw binaries, timing arrays, manifests, allocation/disable counts, second-word and bounded results. The multi-light case resolves 1,056 tiles from 528 active tiles, with 50,688 and 42,240 shadow responses and both packed and patterned checks. The empty HairOnly mask activates all 6,032 tiles on the companion path. The three direct PSOs report execution width 32 and 1,520/1,520/16 bytes of static threadgroup storage. The host validates canonical planes after resolving allocation order. This comparison has no independent physical lighting oracle.

## Attribution

**Preliminary.** Median GPU µs on the M5 Pro. The first center run had only eight samples and both paths were unusually slow. The rows below use 112 or 120 per path in the existing runner. The reverse pair loaded the direct library first.

| Matched pair | Full mask | Two lights |
|---|---:|---:|
| Stock MSC → direct | 628.13 → 603.88 | 137.50 → 132.65 |
| Two-slot MSC → direct | 583.75 → 568.90 | 127.13 → 125.38 |
| Same, reverse order | 580.56 → 567.73 | 127.65 → 125.63 |
| Two-slot MSC → direct without LLVM cleanup | 581.13 → 571.23 | 127.73 → 125.90 |
| Two-slot MSC → same with LLVM cleanup | 580.19 → 594.19 | 127.92 → 129.81 |
| Both cleaned, MSC → direct | 595.00 → 567.50 | 130.38 → 126.21 |

**Verified.** The two-slot MSC and raw direct modules each have 2,815 AIR calls. The cleaned direct module has 2,393. All have 197 ballots, 349 group barriers, 1,075 FMA calls, 55 samples, 18 comparisons and four global atomics. Both MSC and direct archives have 349 matching group windows and five backward displacement candidates. The base MSC, direct before cleanup and direct after cleanup bodies measure 151,438, 148,312 and 148,540 bytes. The cleaned direct **library** is larger than MSC's. This evidence cannot identify instruction latency or post-link code. [Identity reserialization](direct/scripts/light_variants.py) preserved all 151,438 bytes. **Preliminary.** GVN plus DCE on MSC slowed full coverage from 580.96 to 590.48 µs. Instcombine, CFG simplification and DCE gave 581.56 → 583.40. There is a small gain from late direct selection here. It lacks a single proven cause.

**Negative.** The [sampler test](direct/scripts/light_sampler.py) keeps the rest of lowering fixed. It compares loading all four table entries at entry vs later in the body and the root's pointer vs the identical table bound at 1. These experiments require four valid immutable samplers. The existing [PR71](https://github.com/sahib453/WinMac/pull/71) intervention includes a light-word change. This test helps isolate placement alone. The eager form cuts 42 AIR sampler loads to four. All four resulting 148,540-byte mains had distinct hashes. Across eight pairs the full medians were 566–568 µs and multi 125.9–126.5. No useful sampler-only gain.

**Negative.** [Small controls](direct/raw/any-controls.csv) compared SIMD any/all with zero tests of ballot masks including groups with inactive lanes. A missing early exit in the first test harness caused 40 mismatches, confirmed in generated AIR and corrected. All four corrected controls passed. The runtime ballot bodies were 12 bytes smaller in each pair. The separate offline MSL compiler emitted 64-bit ballots. HairOnly uses 32-bit ballots and all 197 results feed shared stores. Local comparison replacement has no direct coverage. The [Wave64 study](WAVE64.md) explains the scratch and barrier requirements.

## Direct sampler arguments

**Verified.** The [private direct emitter](direct/scripts/light_slots.py) reproduces all three saved metallibs exactly, then swaps table access for four explicit arguments. This removes [41/41/37 sampler loads](direct/raw/slots/emit.csv) and [13/13/1 external references](air/raw/slots/direct-native.csv) without changing group storage. It reuses the [private PR71 host](SLOTS.md), which binds both interfaces to identical states in every trial. All [18 replay pairs](air/raw/slots/direct-pairs.csv) match the original canonical output planes. Six replay sidecars agree with the [separate strict controls](air/raw/slots/direct-last.csv) on main, prefix, relocations and GPU metadata. Stats vary. Three differ in loader serialization, retaining the same mask.

**Preliminary.** Forward and reversed pairs at 96 samples per path, normalized to table → direct arguments in GPU µs.

| Full case | Forward | Reverse |
|---|---:|---:|
| HairOnly | 608.29 → 610.75 | 616.71 → 620.21 |
| Two-slot votes | 569.90 → 570.00 | 578.65 → 578.90 |
| NoHair companion | 312.44 → 307.75 | 305.00 → 301.02 |

The small improvement on the companion does not extend to the full HairOnly cases. Multi-light absolute times vary strongly. Keep the existing table unless another workload justifies the extra ABI.

**Verified counterexample to an unconstrained scan.** Three [compile-only permutations](direct/scripts/light_slot_swap.py) change only the four location indices by XOR 1, 2 or 3. Every corresponding native main changes exactly the [73/73/95 bytes](direct/raw/slots/differential.csv) expected for the program, with identical offsets and XOR values. All [241 direct sites](direct/raw/slots/sites.csv) pass the [selector reader](SELECTOR.md) and agree with the AIR use multiset. A blind scan gives two [extra NoHair windows](direct/raw/slots/extras.csv), including an impossible rank 15. These permutations have intentionally different bindings and are never dispatched.

Use `bash direct/scripts/light_slots_audit.sh` from `research/` to re-render in a temporary folder and check the saved comparisons and [raw runs](air/raw/slots/runs/). Append `run` for a new experiment tree after the direct lighting graphs and [private PR71 runner](SLOTS.md#reproduce) are available.
