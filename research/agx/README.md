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
| Loop predicate | loop1 +42 42 → 82 or C2 | Changes the tested mask to 2 or 3. Branch target encoding remains unknown |

**Preliminary framing.** The rsum sequence at +40 is `27 00 04 0a 27 80 a3 02 00 02`. A 10-byte template covers the changing region and predicts controlled variants. [ADevWithAnIdea/agx-re](https://github.com/ADevWithAnIdea/agx-re) consumes 12 bytes here as an add, including `37 00` at the end, and reports zero leftover bytes for the whole kernel. That add label conflicts with the substitution tests. Consuming bytes does not establish a boundary. [dougallj/applegpu](https://github.com/dougallj/applegpu/tree/28dd80468d4a6c94fa4dac34ed488196f5fedc5f) and [metal-profiler](https://github.com/imperatormk/metal-profiler/tree/45decf505ccb469267a5872066f4b0ba1d863484) miss the first word. The [Mesa Asahi](https://docs.mesa3d.org/drivers/asahi.html) 26.2.8 ISA test reached the one-second timeout. [Local outputs](raw/decoder-copy/).

**Verified bounds on recognition.** The recognizer scans even offsets and reports only known templates. On the 115 controls its labels matched expected instances. The previous four collectives provide an extra check. `27 51 00 06 00 00` tracks 1, 2, 4 and 8 cross-SIMD rendezvous in the chain tests. The mem_none and mem_threadgroup controls by themselves compute the same arithmetic and cannot establish ordering. In a large program this signature is a candidate, subject to collisions, folding, alternative encodings and dead paths. No whole-function instruction totals or arbitrary operands are inferred.

## Targets and specialization

**Verified.** [cross.py](scripts/cross.py) targets applegpu_g17g and applegpu_g17s with the same input and pipeline script, checks the Mach-O subtypes 339 and 355 and hashes the main. [All 123 pairs](raw/cross.csv) match across offline targets. The M5 Pro runtime matches 122. A Resolve shader has 66 differences over offsets 53538–53623, both lengths 288,446. The relocation is at relative offset 0x1a (0x231a in the object, main at 0x2300). Dropping the required thread dimensions did not change the runtime result. [link.py](scripts/link.py) compared the saved translation and packaging stages with the embedded AIR slice, original library and alternate SDK version. All six successful comparisons preserved the main and the external sampler relocations. Two 15.0 minimum-target attempts exited with signal 5 and no diagnostic. They are disabled by default.

**Verified.** The specialization test executes both function-constant keys, obtains 26 and 30 byte mains and gets strict misses with the opposite archive. HairOnly has 13 external sampler index relocations. A packaged GPU_EXECUTE still contains a relocatable compute object. The earlier standalone trace search was inconclusive. No public tool tested here read the final driver-linked execution image.

**Unverified.** The unresolved Resolve region looks consistent with a local ordering difference. Its cause and scoring as instructions are open. No evidence here establishes a hardware ISA difference between G17g and G17S. Compare compiler inputs, flags, allocation and metadata before attributing decoder mismatches to hardware.
