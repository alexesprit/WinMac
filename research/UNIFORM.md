# Uniform inputs on M5 Pro

[Commands](REPRODUCE.md#uniform-buffer-reads) · [Read-only field tests](agx/scripts/mem_fields.py) · [Substitutions](agx/scripts/mem_swap.py) · [Raw data](agx/raw/memory/) · [Prior texture controls](IMAGE.md) · [Placement and timing](BANK.md)

**Verified on device.** Two pipelines can have identical archived `__TEXT`, including both the main and the constant program, yet read different inputs. In synthetic constant-buffer probes a single byte in `__GPU_METADATA` selects the bound Metal buffer. Field-only substitutions changed the result in 25/25 pairs. Another 15 pairs changed only the input word base. Keep this metadata alongside program bytes, ABI, descriptor, function constants and relocations when comparing translations. This experiment does not reveal the post-link instruction bytes of arbitrary pipelines.

## How the data reaches the main

The [feasibility host adaptation](agx/scripts/mem_case.py) uses two independently initialized 64 KiB inputs. Each source is executed when the archive is built and again with strict reopen. Every output byte is checked against a CPU interpretation, including unchanged padding. The 307 distinct source cases include the word-8192 fixture reused in two panels. The additional 174 strict substitutions below use only self-authored shaders, check the complete predicted region against a compiled donor, then reopen the source with only the tested region replaced. All 348 readbacks changed and matched the independent expected and donor buffers. The saved [audit](agx/raw/memory/audit.log) checks these files without dispatching again.

| Isolated change | Tests | Interpretation bounded to these layouts |
|---|---:|---|
| [Constant metadata word base](agx/raw/memory/patched-metadata.csv) | 15 | Adjusts the source range with no text change |
| [Constant metadata binding](agx/raw/memory/patched-bindings.csv) | 25 | Slot 2 to 3, 5, 12, 21 or 29, all valid |
| [Device word displacement](agx/raw/memory/patched-prefix.csv) | 30 | 13 low bits encoded in the constant program |
| [Larger device displacement](agx/raw/memory/patched-far.csv) | 24 | Second form with alignment-dependent scale |
| [Four-value permutations](agx/raw/memory/patched-moves.csv) | 80 | 54 destination edits, 13 source edits, 13 constant-program edits |

**Verified in tested programs.** Follow field 0 of the metadata root and its field 2 vector using the [bounds-checked reader](agx/scripts/meta.py). In these type 5 records, field 1 selects the Metal binding. An omitted field represents zero in these controls. Field 4 is the even starting word. Field 2 counts the span including the unused initial word for the tested odd starts. In compact `Xb YY 01 08` moves, the high nibble selects the destination. For a requested word `w` in this window, `YY = 2 × (field3 + w − field4)`. Field 3 is consistent with a starting uniform slot. The tests exercise selectors and destination order. They do not independently change the span or allocation field.

The [agx-re table](https://github.com/ADevWithAnIdea/agx-re/blob/c677ff970ca9d5ab98770100e790f8a62c60a2a0/tools/agx-isa-m5/isadb.py#L3636-L3655) identifies this move and reports four-unit steps in its sample. Our 32-bit adjacent values step by two. Spaced inputs can use four or alternate between steps as several windows are packed. This explains why a fixed step is unsafe without implying a G17g/G17S difference. The [prediction script](agx/scripts/mem_move_test.py) reconstructs all 116 observed four-word pairs of prefixes and mains from each straight-order control.

**Verified in the narrow device form.** `nm -nm` labels `_agc.main.constant_program` before the main. For the tested direct device inputs at fixed indices, the 14-byte window begins at prefix offset 12. Below 8192 words the displacement is `(window[6] >> 7) | ((window[7] & 31) << 1) | (window[13] << 6)`. The width matches `(window[4] >> 5) − 3` for one through four words. At 8192 and above the [second recognizer](agx/scripts/mem_far.py) requires one of three scales and a canonical bit pattern. The two decoders cover the observed 64 KiB resource, including 24 new larger offsets. They do not establish the general instruction boundaries. The variable-index cases in [the initial panel](agx/raw/memory/panel.csv) use other layouts.

## WinMac implications

**Verified from [AIR](agx/raw/memory/rt-abi.csv) and [objects](agx/raw/memory/rt-stages.csv).** Every one of 131 matched pairs reads one address-space-1 pointer through buffer 2 at byte offset 32. Both backends emit that read. The type 5 record for binding 2, length 2, word 8 appears on both routes for 22 Resolve programs, direct only for 33 Resolve and seven Gather programs, and neither for 69 Resolve programs. The [pair table](agx/raw/memory/rt-pairs.csv) compares main and prefix lengths and selected fields. All 262 lists of these positional records match their own offline G17g and G17S copies. Other sections can differ.

**Source analysis.** The [Resolve host](rt/src/whole_device.mm) and [classification host](rt/src/class_gpu.hpp) bind the pointer to resource 999 at `root[4]` and the static table at `root[5]`. The controlled binding study used ordinary integers throughout. No game-derived pointer was changed.

**Preliminary.** All 138 read paths with `f1 = 256` lack the observed type 5 record. All 62 direct paths below that value have it, while 22 of the 62 MSC paths do. The remaining 40 are potential examples for testing uniform placement. Neither the absence of a record nor the presence of a preloaded word measures dynamic load count or speed.
