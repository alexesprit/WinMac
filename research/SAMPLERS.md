# Where sampler choices enter native code

**Experimentally verified on this M5 Pro.** The interaction between a sampler loaded from memory and a texture read explains the common WinMac external symbol. Binding the same runtime sampler in a direct Metal slot eliminated that reference in controlled MSL kernels. This motivates a performance experiment with the existing replay. It does not establish a speedup.

[Which object ran](LIBRARY.md) · [Observing linked values](POSTLINK.md) · [Reproduction](REPRODUCE.md#library-selection-sampler-relocations-and-linked-values)

## Isolating the dependency

Each [fixture](agx/scripts/sampler_probe.py) dispatches 64 lanes on two independent 64×1 RGBA16Float patterns. Test normalized coordinate `(i + bias + 0.75)/64`, repeat, mirrored repeat, edge and zero addressing, nearest and linear. The independent CPU oracle uses modular integer indexing and exact weights 3/4 and 1/4. The [host](agx/src/library_sample.inc) returns both full output buffers including all guard words. Require strict execution at archive creation and a new-process strict reload. Use compiler-generated synthetic archives for every substitution.

| Experiment | What changed | Result |
|---|---|---|
| [Single](agx/raw/library/sampler/one.csv) and [pair](agx/raw/library/sampler/two.csv) | 8 single and 12 two-sampler choices | 20 distinct outputs. Within either group identical main, prefix and `__GPU_METADATA`. Zero text relocations. |
| [Loader substitution](agx/raw/library/sampler/loader.csv) | Transfer the compiler's entire `__GPU_LD_MD` from compatible donors | 92/92 produced the donor output. All [19 stats-only controls](agx/raw/library/sampler/stats.csv) kept the source. |
| [Texture access](agx/raw/library/sampler/class.csv) | 40 direct, constant-table or device-table textures, including lane-selected positions, explicit and implicit sampler reads | 160 image checks, zero text relocations. |
| [Offline targets](agx/raw/library/sampler/versions.csv) | Metal 3.2 targeting macOS 15 vs 26, plus Metal 4.0 targeting 26 | The first uses AIR 2.7 without a separate read sampler. Both newer targets use AIR 2.8 and `air.get_read_sampler` on reads. [12 native triples](agx/raw/library/sampler/versions-native.csv) retain identical text, main metadata, loader data and pixels. Whole objects differ. |
| [Introduce a runtime sampler](agx/raw/library/sampler/mixed.csv) | One additional live sample, using either a direct slot or a sampler ID in a 24-byte descriptor | 0/12 direct vs 24/24 indirect programs have a reference. All six indirect implicit reads use the exact WinMac symbol. |

In these mixed cases the ordinary sample still uses the same CPU-visible runtime state. Fixed and lane-selected table entries both trigger the change. An explicit sampler output argument is another trigger, as shown in the [typed output experiment](POSTLINK.md). The direct slot result applies to the stated access patterns.

## What the records mean

**Verified.** External `__text` relocations at section offsets have control byte `0xcc` in these objects. Record offsets include the constant program prefix. [The reader](agx/scripts/sampler_reloc.py) checks each symbol against the Mach-O string table before use. For the tested normalized sampler constants, use the first of the two AIR state words with bit 63 set in the external name. The tested second words are zero. The implicit read uses `_agc.const_sampler_heap_index_807bff0000002000_0000000000000000`.

- [48 two-state kernels](agx/raw/library/sampler/references.csv) and [48 with four through eight states](agx/raw/library/sampler/many.csv) exercise distinct and reused samplers. In 12 opposite-order pairs text stays identical. The order of referenced symbols reverses.
- [24 pairs in both directions combined](agx/raw/library/sampler/relocations.csv) give donor pixels for 24/24 relocation-only and 24/24 combined transfers. Loader-only changes keep 24/24 source outputs. The relocation-only case changes just two symbol index bytes.
- [96 one-byte, one-site tests](agx/raw/library/sampler/one-ref.csv) changed precisely the predicted read groups. Seventy-two affect one and 24 affect two. The other sample, runtime sampler and guards remain intact. Thus a record count cannot be interpreted as a sample count.

## Corpus and counterexamples

Use [770 MSC program inputs](CORPUS.md). Match library SHA-256 to 249 earlier native libraries covering 252 entries. Compile [515 additional PSOs](agx/raw/library/census/new.csv) using the DXIL threadgroup dimensions and a strict archive hit. No refusals and no dispatch of unfamiliar resources. [Combined data](agx/raw/library/census/combined.csv) cover 764 distinct libraries. All 4,016 text relocations on this population reference the same implicit read sampler. There are 445 positive inputs, or 443 positive libraries with 4,014 records after deduplication.

| Predict presence from a live runtime sample, comparison or gather plus… | Reused 252 | Additional 518 | Interpretation |
|---|---:|---:|---|
| Ordinary 2D, 2D array or 3D reads | 251 | 497 | [Frozen original rule](agx/raw/library/census/plan.csv) |
| Also accept texture atomic calls | 252 | 500 | [Revised](agx/raw/library/census/second.csv) on reused data before inspecting the additional set |
| Also accept texture buffer reads | 252 | 518 | Retrospective fit to both populations |

The final rule matches all observations in this specific MSC corpus. No bound on generalization. [Independent atomics](agx/raw/library/sampler/atomic.csv) gave 28/28 positives for an indirect sampler paired with a read or atomic OR, add, min, max, load or store. The 26 direct, empty and ordinary write controls were negative. [Buffer views](agx/raw/library/sampler/buffer.csv) gave exactly four positives for indirect samplers and buffer texture reads, zero for 20 controls including raw device pointer reads and texture writes. These 78 programs check the original and modified R32Uint memory contents as applicable, along with samples or gathers on two inputs.

The [per-site table](agx/raw/library/census/windows.csv) includes main offsets and decoder results. HairOnly has 13 records for 18 ordinary texture reads. NoHair has one for 19, Resolve `8c99…` has 67 for 18 and `9a6e…` has one for 18. Gather `776d…` has three for 17. Cloning, sharing and address formation may each matter. Use execution and measurement before drawing an optimization conclusion.
