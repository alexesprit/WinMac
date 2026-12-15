# What a strict Metal archive hit establishes

**Verified on M5 Pro.** A single-file G17S output from `metal-nt` worked directly as an `MTLBinaryArchive`. A scripted `metal-tt` package did too. A file that opens can still miss, and multiple strict hits can still produce the first loaded body. For experiments that deliberately vary native code while preserving the function key, put each test in a fresh process and include a synthetic output-changing control.

## Offline targets vs device archives

The [initial 123-pair study](agx/README.md) contained few large Resolve programs. This extension reuses four original observations, adds all remaining members of the [retained family](RT-SSA.md), three library controls, and a second frontend. All comparisons use the same AIR input for each pair. The device observation is an extracted archive, with unresolved external symbols.

| Library | Pairs | Same offline G17g and G17S text | Device matches offline G17S main |
|---|---:|---:|---:|
| MSC Gather | 7 | 7 | 7 |
| MSC Resolve | 124 | 124 | 67 |
| Direct AIR, both families | 131 | 131 | 130 |
| Resolve 9a6e copy, reprint and early pass | 3 | 3 | 0 |

**Verified.** [Originals and reprints](agx/raw/cohort/extra-objects.csv) and [direct](agx/raw/cohort/direct-objects.csv) have Mach-O subtypes 339 and 355 as requested. The offline pairs also match on prefix, relocations and all four compared GPU sections. Whole files can have different headers. All 265 device prefixes match. Device stats sections differ from offline. The single direct exception, ad87, differs in nine same-size windows, with MSC also differing on that program. Agreement counts give no speed ranking or hardware comparison.

**Verified.** [Every paired relocation](agx/raw/cohort/relocs.csv) references a constant sampler. All 1,556 match on symbol, type and eight bytes starting at the relocation, even where 246 offsets move in eight pairs. The only `__GPU_METADATA` difference was d013 at two byte positions. On 9a6e exactly 66 bytes in one 86-byte region of a 288,446-byte main differ across the device and offline compilers. The sampler relocation is elsewhere. The copy and two transformations preserve this distinction.

**Preliminary localization.** In 38 of 57 MSC mismatches length does not change. [Distance landmarks](BRANCHES.md) pair 55 of 57 by ordered non-displacement bits. Cropping common ends leaves [one changed interval](agx/raw/cohort/extra-spans.csv) in 49. All 73 changed displacements reach the same next landmark ordinal and [68 target neighborhoods](agx/raw/cohort/extra-edges.csv) match for 16 bytes. For 9dc1 and d013, the device main has one extra candidate each. Dropping one still leaves [five and two possible alignments](agx/raw/cohort/candidates.csv) if target ordinal is preserved. A distance tie-breaker favors zero-based indices 273 and 218. Do not turn those choices into decoded instructions.

**Verified negatives.** [Five test inputs](agx/raw/cohort/platform.csv) retained the original offline main when changing 26.6/27.0 minimum/SDK to 26.6.2/27.3, removing the max-32 field, or printing late IR. Minimums 27.0 and 27.3 produced different mains on all five. Max 64 was rejected on these kernels. The synthetic [compiler flags](agx/raw/cohort/diagnostics.csv) exposed 56 intermediate IR dumps, no machine listing with `-mllvm -print-after-isel` and no counts with `-mllvm -stats`.

## How to recover a compatible archive

[Apple's device archive instructions](https://developer.apple.com/documentation/metal/creating-binary-archives-from-device-built-pipeline-state-objects) and [script workflow](https://developer.apple.com/documentation/metal/compiling-binary-archives-from-a-custom-configuration-script) describe export and rebuild. **Verified limitation here.** `metal-source --extract=metal-scripts --flatbuffers=json` emitted one descriptor from each device archive. After normalizing aliases and source paths the fixed and unrestricted exports were identical. Neither recorded `required_threads_per_threadgroup`. The installed `metal4-pipelines-script(5)` lists this field. Adding `[32,1,1]` repaired lookup with the original shape. Both compiled bodies were identical to the original offline output. No script was found in the two standalone offline outputs by this invocation.

| [Strict lookup](agx/raw/tt/controls.csv) on 9a6e | Only descriptor that hit |
|---|---|
| Original device, minimal fixed script, repaired export | Max 32 with 32×1×1 required |
| Device without required shape, G17S thin or packaged, unedited export | Max 32 |
| G17S with neither field | Default |
| Wrong function or G17g with identical main | None |

All 30 attempts opened. Eight hit. The 22 errors and 18 additional [synthetic misses](agx/raw/tt/shape-hits.csv) included a function digest equal to the `HASH` record in the metallib. Adding a maximum changed the diagnostic `air-nt plugin` value. Adding required dimensions changed `air-nt`. This identifies what to record for this setup.

## Native variant controls

**Verified experimentally.** [The reduction harness](agx/scripts/tt_identity.py) uses only a known compiler-generated sum, min or max. Exactly one byte at main offset 46 differs. Keep the same source function, create nine strict PSOs from three archive formats, then dispatch twice in opposite orders. In three creation orders **54/54 results followed the first body**, 18 followed the intended individual body. A fresh process per archive gave all 18 correct results. The model checks every lane and all seven intervening guard words.

| Additional [identity](agx/raw/tt/cache.csv) and [lifetime](agx/raw/tt/lifetime.csv) controls | Observed outcome |
|---|---|
| New descriptor, new function request, recompile identical source | 162/162 first |
| Retain function, reopen same file, fresh or reused data, or use one loaded library | 216/216 first |
| Keep only PSOs, repeat source compilation | 54/54 first |
| Distinct equal file copies with functions retained | 54/54 intended |
| Keep only PSOs and reopen same URL or equal copies | 108/108 intended |
| Three original, distinct function hashes | 18/18 intended |

The first-body cases coincided with identical function objects even when the returned PSO objects differed. Equal GPU resource IDs also occurred across controls. They do not discriminate these cases. With one function and default, max-64, or max-64 plus required shape, all 27 strict controls respected the lookup descriptors but [54/54 dispatches](agx/raw/tt/shapes.csv) grouped by the first body for each maximum. **Hypothesis.** Some reuse happens at a different granularity than archive lookup. The internal mechanism is unknown.

**Verified negative.** With untouched kernels querying threadgroup sizes and dependent indices, [288 1D](agx/raw/tt/ts.csv) and [288 2D](agx/raw/tt/xy.csv) dispatches matched the CPU. Four byte-identical mains within each panel. A required 16×1×1 plus max 64 failed at offline compile time, so use consistent totals. These tests found no ordinary shader correctness failure.

**Resolve.** [The real load sequence](agx/raw/tt/observe.csv) opens distinct files and retains PSOs. All ten later creations saw the first library and function released. Treat [49 in-process final arrays](agx/raw/tt/device.csv) as consistency checks and avoid attributing timing to body identity. [35 fresh-process runs](agx/raw/tt/isolated.csv) independently reproduced every CPU output and guard on five [admitted synthetic fixtures](WHOLE-RESOLVE.md). All seven unmodified archives used the same metallib, 256 groups of 32, the original heap ABI, one warmup and ten samples. Timings were unpaired. No demonstrated speed difference, proof that the changed region executed, or readback of exact post-link code.

[Reproduction and audit](REPRODUCE.md#offline-native-cohort-and-strict-hits) · [Offline logs](agx/raw/cohort/) · [Lookup and dispatch logs](agx/raw/tt/) · [Local builds](agx/artifacts/tt/)
