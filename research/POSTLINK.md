# Runtime sampler values and a G17S wide literal

**Verified outcome.** We can read the value of a linked constant sampler in a synthetic shader, change the relevant external symbol and verify exactly which value and pixels change. We can predict an eight-byte word that produces that number in a matching integer-store kernel. **Unverified** whether the driver writes exactly those eight bytes into any linked pipeline.

[Sampler controls](SAMPLERS.md) · [Selection order](LIBRARY.md) · [Reproduction](REPRODUCE.md#library-selection-sampler-relocations-and-linked-values)

## A useful local decoder correction

[Probes](agx/scripts/literal_probe.py) write constants to one, two or three positions per lane. The two large literals `0x24861357` and `0x7254bd08` differ in six scattered bytes in one eight-byte region. In XOR, add and select controls the archived text stayed identical across those values. Search beyond text in those cases. The [basis sweep](agx/raw/library/literal/mapping.csv) toggles every bit of the first value in the single-store program. Every input bit changed one distinct code bit, with all outputs and guards checked.

| Input bits, inclusive | Bits from the start of the little-endian window |
|---|---|
| 0–6 | 8–14 |
| 7–10 | 33–36 |
| 11–12 | 42–43 |
| 13–24 | 48–59 |
| 25–31 | 25–31 |

[Decoder and encoder](agx/scripts/literal_codec.py) take a known position and retain every bit outside this mask. Before compiling 12 additional constants in each of three contexts, save [predicted whole-main hashes](agx/raw/library/literal/predict.csv). All [36 matched](agx/raw/library/literal/predictions-checked.csv), including strict execution of the modified seed. [Comparison](agx/raw/library/literal/decoder.csv) at the same 74 anchored sites across pilots, basis and tests gave 70 two-byte `mov_imm` and four four-byte `get_sr` labels in the [pinned decoder](https://github.com/ADevWithAnIdea/agx-re/tree/c677ff970ca9d5ab98770100e790f8a62c60a2a0/tools/agx-isa-m5). Those interpretations omit bits that change the output. No G17g hardware comparison here. Treat this as a correction for these patterns, with no global resynchronization or register-field claim.

## What is selected at runtime

**Verified by intervention.** The [external symbols](SAMPLERS.md) point at windows resembling the wide literals. The candidate value ranges from zero through N−1 for N different live constants in the synthetic controls. On the 4,016 MSC sites there are 4,012 zeros and four ones. The latter four all have texture atomics without ordinary texture reads. That association alone is preliminary.

[Crossing 114 distinct combinations](agx/raw/library/sampler/link.csv) of fixed bits, source and target uses 15 fixed forms. Each changed number comes from another exact compiler word and an already live value. Compare a one-byte number edit, a one-byte symbol index edit and both. All 114 number edits retain the original pixels. All 228 other tests use the selected symbol's state at exactly the predicted reads. Other pixels and all guards agree.

**How to observe the value.** Metal 4.0 [rejects a bitcast](agx/raw/library/sampler/value-pilot.csv) of `sampler` to `ulong`. Assigning the sampler directly to a typed sampler member in a device argument buffer [compiles](agx/scripts/sampler_output.py). Read back the three typed entries from our dedicated buffer after completion. Compare the middle value to the actual dynamic sampler's [MTLSamplerState.gpuResourceID](https://developer.apple.com/documentation/metal/mtlsamplerstate/gpuresourceid), with the others checked by their effects on different pixel patterns. The host's new descriptors with matching address and filter choices gave different identities for the constants. Do not assume semantic equivalence implies ID equality.

[12 initial observations](agx/raw/library/sampler/report.csv) show the middle value agrees exactly with its host ID in both binding modes. The typed destination alone changes the slot case to two relocations. Creation yielded [2, 4, 1] and fresh strict reload [3, 4, 2] without padding. Allocate N distinct live sampler states at different points in the process, always using the same library and matched archive for that binding. [28 timing controls](agx/raw/library/sampler/phase.csv) bracket the effect for N = 9 and 126.

| When additional states are allocated | Edge nearest | Runtime repeat nearest | Repeat linear |
|---|---:|---:|---:|
| Before PSO creation, even after loading the archive | N + 3 | N + 4 | N + 2 |
| Immediately after PSO creation | 3 | N + 4 | 2 |
| After creating the runtime sampler | 3 | 4 | 2 |

This brackets observable state assignment on this host. It does not time an internal code write. [96 further strict runs](agx/raw/library/sampler/crossed.csv) cross duplicate and reversed references, provisional value edits and live counts 0, 9, 62, 124, 125, 126, 127 and 128. All ID triples and both guarded output patterns agree with the model. No promise of stable allocation order across systems or processes with other work.

## How far that gets us towards actual bytes

**Conditional prediction.** Insert each observed ID into the validated value positions and retain all other bits. At main +22, value 127 predicts `0c ff 02 00 00 00 00 00` and 128 predicts `0c 80 02 00 02 00 00 00`. [Modeled words](agx/raw/library/sampler/field-model.csv) include observed IDs and hypothesized code separately. The independent multi-store test [changes only the intended component](agx/raw/library/literal/component.csv) at all 66 candidates. All 24 distinct modeled words then produced the right small integers at component 0 or 4 of the five-value program. These tests use regular uint stores with matching fixed bits. They do not expose a GPU code buffer.

**Negative trace result.** The earlier attempt to capture before PSO creation missed the archive. [Starting capture afterwards](agx/scripts/sampler_trace.py) permits strict loading while recording the two dispatches. Reversing two symbols produces [2, 4, 3] in place of [3, 4, 2] at zero padding and [128, 130, 129] in place of [129, 130, 128] at 126. The output checks establish which version ran.

[Search results](agx/raw/library/traces/hits.csv) and [coverage](agx/raw/library/traces/blocks.csv) cover all 40 files and all 380 consecutive zlib streams spanning the four `store0` files exactly. The exact library, runtime sampler table and both 512-byte images occur in each trace. No archive, complete original main or modeled main, nor a 16-byte fragment starting at any two-byte boundary in either 276-byte main occurs in the files or the individually inflated blocks. Other encodings or data outside those blocks remain possible. Keep arbitrary WinMac executable bytes unresolved.
