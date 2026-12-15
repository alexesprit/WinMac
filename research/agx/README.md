# M5 Pro archived instruction evidence

[Feasibility study](artifacts/study/Report.md) · [Probe source](src/probe.metal) · [Case generator and CPU oracles](scripts/corpus.py) · [Controlled substitutions](raw/swaps.log) · [Template recognizer](scripts/regions.py) · [Commands](../REPRODUCE.md)

**Verified.** The existing extractor separates the compute object from a Metal binary archive and the main body from the rest of the object. The adapted harness uses safe math and a 64-thread group. Each case checks every output word, including 448 untouched words around the 64 results. The first pass covered 103 kernels. Twelve more test unseen lane indices and chains of cross-SIMD reads separated by barriers. Each of 66 substitution tests copied the original synthetic archive, required a single occurrence of the donor body and an equal length, replaced only compiler-emitted differences, then loaded the original descriptor in another process with strict archive lookup. Selected differences below are zero-based offsets relative to the start of that kernel's main. All have a corresponding executed pair in the log.

| Pair or family | Changed bytes, in hex | Scope of validation |
|---|---|---|
| Unsigned sum → AND, OR, XOR, min, max | rsum +46 A3 → A0, A1, A2, A6, A7. gsum +22 same | Selectors with two distinct input preparations |
| Sum → exclusive prefix | rsum +49 and gsum +25 02 → 00 | Only this sum form. Inclusive has a different length |
| Fixed lane | rsh0 +48..49, gsh0 +24..25 | For these forms the low five bits of u16le shifted right six encode the lane |
| Lane XOR | rxor1 +52..53 and gxor1 +16..17 | Same immediate extraction inside a different template. The region may include an operation computing the index |
| Ballot predicate | rvote1 +48..49 | Predicate input mask changes. This does not prove which word implements ballot |
| FP32 add → subtract, FMA with negated addend | fadd +52 04 → 24. ffma +85 80 → C0 | Sign effect for these operands |
| FP16 add → multiply | hadd +70 18 → 19 | Same operands, checked half bits |
| FP32 min → max reduction | floatmin +36 AB → AF | This operand configuration |
| Integer AND → OR or XOR | iand +72 1A → 1C or 1B | Same registers and data |
| Read offset, store offset | load1 +17 01 → 02. store0 +41 00 → 01 or 02 | Shifts in 32-bit element units for this kernel only |
| Threadgroup neighbor | tg1 +41 01 → 02. tg1 +45 00 → 80 | Reads cross the 32-lane boundary, latter changes offset 1 to 33 |
| Loop predicate | loop1 +42 42 → 82 or C2 | Changes the tested mask to 2 or 3. [Later distance controls](../BRANCHES.md) identify both loop targets |

**Preliminary framing.** The rsum sequence at +40 is `27 00 04 0a 27 80 a3 02 00 02`. A 10-byte template covers the changing region and predicts controlled variants. [ADevWithAnIdea/agx-re](https://github.com/ADevWithAnIdea/agx-re) consumes 12 bytes here as an add, including `37 00` at the end, and reports zero leftover bytes for the whole kernel. That add label conflicts with the substitution tests. Consuming bytes does not establish a boundary. [dougallj/applegpu](https://github.com/dougallj/applegpu/tree/28dd80468d4a6c94fa4dac34ed488196f5fedc5f) and [metal-profiler](https://github.com/imperatormk/metal-profiler/tree/45decf505ccb469267a5872066f4b0ba1d863484) miss the first word. The [Mesa Asahi](https://docs.mesa3d.org/drivers/asahi.html) 26.2.8 ISA test reached the one-second timeout. [Local outputs](raw/decoder-copy/).

**Verified bounds on recognition.** The recognizer scans even offsets and reports only known templates. On the 115 controls its labels matched expected instances. The previous four collectives provide an extra check. `27 51 00 06 00 00` tracks 1, 2, 4 and 8 cross-SIMD rendezvous in the chain tests. The mem_none and mem_threadgroup controls by themselves compute the same arithmetic and cannot establish ordering. In a large program this signature is a candidate, subject to collisions, folding, alternative encodings and dead paths. No whole-function instruction totals or arbitrary operands are inferred.

## Uniform inputs

[Indexed read and metadata controls](../DEVICE-READS.md) isolate data-dependent operands, grouping and a G17g framing discrepancy.

[Constant program and input mappings](../UNIFORM.md) isolate constant-word displacement, binding metadata and uniform selector stride. Changing just a metadata byte redirects a valid synthetic buffer read without any difference in archived text.

## Image stores

[New image controls](../IMAGE.md) include 194 initial donor-checked edits, 41 heap-selector substitutions including a repeat and 560 complete cross-target comparisons. The constant program alone changes where a store lands in 90 cases.

## Targets and specialization

**Verified follow-up.** [Library and archive selection](../LIBRARY.md), [4,016 sampler references](../SAMPLERS.md) and [runtime IDs and wide literals](../POSTLINK.md) extend the feasibility controls.

**Expanded comparison.** [Offline controls](../OFFLINE-ARCHIVES.md) cover the full Resolve and Gather sets. The first 123 pairs below give a poor estimate of device agreement on large Resolve shaders. The new tests also demonstrate a first-loaded-body effect in synthetic strict archive lookups.

**Verified.** [cross.py](scripts/cross.py) targets applegpu_g17g and applegpu_g17s with the same input and pipeline script, checks the Mach-O subtypes 339 and 355 and hashes the main. [All 123 pairs](raw/cross.csv) match across offline targets. The M5 Pro runtime matches 122. A Resolve shader has 66 differences over offsets 53538–53623, both lengths 288,446. The relocation is at relative offset 0x1a (0x231a in the object, main at 0x2300). Dropping the required thread dimensions did not change the runtime result. [link.py](scripts/link.py) compared the saved translation and packaging stages with the embedded AIR slice, original library and alternate SDK version. All six successful comparisons preserved the main and the external sampler relocations. Two 15.0 minimum-target attempts exited with signal 5 and no diagnostic. They are disabled by default.

**Verified.** The specialization test executes both function-constant keys, obtains 26 and 30 byte mains and gets strict misses with the opposite archive. HairOnly has 13 external sampler index relocations. A packaged GPU_EXECUTE still contains a relocatable compute object. The earlier standalone trace search was inconclusive. No public tool tested here read the final driver-linked execution image.

**Unverified.** The unresolved Resolve region looks consistent with a local ordering difference. Its cause and scoring as instructions are open. No evidence here establishes a hardware ISA difference between G17g and G17S. Compare compiler inputs, flags, allocation and metadata before attributing decoder mismatches to hardware.

## Follow-up on operands and arithmetic framing

**Verified.** [The additional harness](scripts/operands.py) keeps the original safe-math compiler and strict archive extraction. It feeds signed integer-valued and fractional triplets via stdin. The 64 initial and 200 additional kernels permute operands, negate the product or addend, sometimes store all three source values, and sometimes repeat inputs. Every saved word and guard matched. [Cancellation inputs](raw/fused.csv) separated fused from separately rounded predictions for all 4,096 lanes on the 64 initial cases. Every lane chose the fused prediction. The input products are exact in the host oracle.

**Verified for these layouts only.** [First predictor](scripts/fma_fields.py) got all 100 held-out FP32 cases and 16 FP16 cases, rejecting the remaining 84. Repeated sources shortened the conversion prefix. [Revised recognizer](scripts/fpview.py) scans even offsets and tests the surrounding bytes without a kernel name. It now matches all 264 expressions up to commutation. The older 115 controls gave exactly the six expected FMA forms. These are constrained regions, with no assertion that the entire region is one instruction or that a slot number is a globally valid register.

| Form | Bytes used | Validated effect |
|---|---|---|
| FP32 region starting at +70 | p1 bit 1 and p3 upper nibble, p8 bit 7 and p9, p12 shifted right one | Three operand slots. The two tested allocations differ. p2 bit 5 negates the product, p15 bit 6 the addend. |
| Compact FP16 region | p2 = 1a or 1b | The implicit slot acts as addend or second multiplier. p1 and p3 are the explicit sources. |
| Extended FP16 region | p2 = 1e | Explicit operands at p1, p3, p5. In the 8-byte form p4 bit 4 changes addend sign and p7 bit 3 changes product sign. The short 6-byte case has weaker evidence. |
| Adjacent address region | low two bits at +1 plus bit 5 at +3 mapped to bit 2 | Store displacement in words, with all arithmetic bytes unchanged. |

[37 isolated field swaps](raw/fma-swaps.csv) and [24 more half changes](raw/fpview-swaps.csv) cover sources and signs. Input conversion selectors were confounded by load order and were excluded from isolated swaps. The fixed address anchor rejected 32/32 displaced controls. Allowing those two fields recovered all 32, then predicted [41 independent displacements](raw/fpview-extra.csv). [22 store swaps](raw/store-field.csv) confirmed the output address effect. Substitutions require an exact compiler-emitted donor body under the same ABI, strict archive hit and expected output in a fresh process. Use `python3 agx/scripts/fpview.py agx/artifacts/operands/{fs0120,hs1102}.bin` from research/. The FP32 interior sequence was absent from the translated MatMul sample. Generalization to arbitrary shader bodies remains open.

## Divergent masks

**Verified.** [The branch study](scripts/divergence.py) compares a software model of participating lanes with a full SIMD32 model. The [Metal language reference](https://developer.apple.com/metal/Metal-Shading-Language-Specification.pdf#page=156) describes active lanes for these operations. The experiment deliberately tests whether those lanes correspond to a source branch. Across 43 kernels × three input patterns, 31 of 129 results disagreed with the branch model on 523 words, no guard errors. In the simple one-sided branch ending in a value merge, active-mask, ballot(true), predicated ballot, first and leader matched the full group. All eight reductions and prefix operations and all four four-way joins matched participants. See [all rows](raw/mask-diagnostic.csv) and [first failure](raw/mask-first-failure.log).

**Verified.** The original archive contains AIR with a conditional branch and a convergent intrinsic inside it. A conditional store, an additional live reduction or a dynamic loop in the branch restored participant results. Making the complete predicate explicit before joining also worked. All [60 context trials](raw/mask-context.csv) passed. Separately, [18 divergent reduction pairs](raw/mask-swaps.csv) passed on two inputs each. Relative to the sum form, +78 selects min/max/and/or/xor and +81 switches to exclusive prefix. **Preliminary.** A late if-conversion could explain the full-group result. The experiment does not identify a specific pass or require MSC. WinMac already guards against related problems in [exec_ballot](../../crates/winmac-shader/src/emit/lower.rs#L3886).

## Threadgroup constant addressing

**Verified for the templates.** [A six-bit recognizer](scripts/tg_decode.py) fitted to 48 of [these controls](scripts/tg_fields.py) selected the right load or store and word for all 48 held-out cases, with no matches in 416 arithmetic and sync controls. The index is bits 55…60 of a little-endian window, starting at zero. The original 64 lanes either read one constant index or have one lane replace a word before opposite-half reads. In [72 strict archive substitutions](raw/tgo-swaps.csv) the saved output changed in 64 or two words respectively. All spare words retained their sentinels.

**Verified.** [Wider arrays](scripts/tg_wide.py) force the high displacement bits to matter. For instance the start of a write at index 0 was `1f00 0300 0305 1020`. At 64 it became `1f00 0300 0305 10a0 0100 0000 0001`, with six new bytes before the unchanged suffix. In the extended forms add `(byte[13] & 63) << 6` to the low displacement. Bit 63 by itself cannot distinguish reads and writes. The read form was extended even at index zero. With 20 training controls the [predictor](scripts/wide_decode.py) reconstructed full bodies for 60 additional trials including mixed indices through 4,095. [43](raw/wide64-swaps.csv) plus [31](raw/wide16-swaps.csv) same-length substitutions reproduced compiler donors, CPU answers and guard words. Cases spanning the size change used compiler output directly. Scope is constant uint indexing, the tested layouts and live values. These windows constrain framing locally. Dynamic addresses and operand registers remain open.

## Private storage

[Offset, spill and last-use fields](../PRESSURE.md) gives GPU substitutions, control groups, cautious archive interpretation, and the load-order timing counterexample.

## Synchronization controls

**Verified.** See [scope tests, native evidence, and unroll controls](../SYNC.md). [330 additional inputs](raw/sync-cross.csv) agreed across offline G17g, offline G17S, and local runtime archive main sections. This covers synchronization, addressing, loop controls and MatMul variants. No new evidence for exact in-memory post-link bytes or performance on G17g.

## Conversions and packed arithmetic

**Verified.** [The scalar predictor](scripts/cv_view.py) recovers the operation, modifier and slot for 96 controls and [96 shifted outputs](raw/cv-predictions.csv). [57 substitutions](raw/cv-edits.csv) isolate high vs low half, negation, absolute value and a negate-vs-absolute choice. In these widening templates byte 1 bit 0 chooses the half, byte 9 bit 7 controls absolute value and byte 11 bit 2 controls negation. In scalar cases changing the source can also rearrange the loads.

**Verified.** [A live vector echo](scripts/cv_vector.py) fixes that confound in two distinct store orders. Across 128 programs the component is byte 1 bit 1 as its low bit and either byte 3 bit 4 or byte 5 bit 6 as its high bit. [All 96 component changes](raw/cv-vec-edits.csv) reproduce the entire donor, then execute under the original descriptor with matching outputs and guards. The [edge suite](raw/cv-edge.csv) has 4,800 exact numeric results and 1,344 positive canonical NaN results. This applies to the tested input values and paths. The scalar recognition templates miss all 128 vector programs. Inferring lost conversions from a missing template would be wrong.

**Verified.** [Normal halfway cases](scripts/mixed_fma.py) distinguish FP32 then half from direct half rounding on every lane. On nine plain half multiply-plus-add expressions `MTLMathModeSafe` still left `llvm.fmuladd.f16` in the embedded AIR. The corresponding archived main matched explicit half FMA. [Disabling contraction](scripts/mixed_contract.py) gave fmul and fadd, added four bytes and restored separate rounding on all 576 lanes. Among [48 sign and permutation pairs](raw/mixed-pairs.csv), ten used only bit 0 of the existing four- or eight-byte half arithmetic region for the difference between explicit half FMA and FP32 FMA then narrowing. Executing those ten synthetic compiler-donor substitutions changed all 640 result lanes as predicted. The other 38 changed additional fields or length. The [MatMul study](../NATIVE-FMA.md) explains how operand markers localize the real operations where scalar and FMA templates alone failed.

## Exponentials and reciprocal forms

[Unary field study](../UNARY.md) extends the signed-operand probe to 186 controls, 168 synthetic donor-checked substitutions and six more PSOs, followed by compile-only AIR attribution in both full RT shader families.

[Signed operand tests](../MODIFIERS.md) extend this to 372 strict substitutions, including independent sign and magnitude masks. The separate static selector evaluation documents shared and replicated native sites.

## Narrow forms

[Private byte and ushort fields](../SUBWORD.md) covers exact predictions, execution-tested short and long forms, a width counterexample and the negative search for matched narrow slots in retained shaders.

**Verified follow-up.** [Filtered 2D operands and sampler positions](../SELECTOR.md) extends the earlier resource-vector analysis through controlled GPU sampling.
