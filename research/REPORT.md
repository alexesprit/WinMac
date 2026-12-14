# WinMac shader translation on Apple M5 Pro

**Recommendation.** Carry the gated, signed NaN selection experiment forward in WinMac's FP16 lowering. On an aligned MatMul replay this retained the result bits tested and reduced GPU time by another **11–13%** versus the previous local native guard. Keep the existing path as fallback. Test vote scratch allocation next. The evidence for a generic direct AIR backend is weaker. The fastest matrix paths change the algorithm, memory traffic and arithmetic representation together.

[Commands and input provenance](REPRODUCE.md) · [Backend architecture](ARCHITECTURE.md) · [Native evidence](agx/README.md) · [Raw replay index](replay/raw/summary.csv) · [Chronology](PROGRESS.md)

**Evidence labels.** Verified means an executed test or artifact check. Source identifies a code path by inspection. Preliminary means short paired measurements on this device. Hypothesis means a mechanism, generalization or proposal that still needs a test. All times below are **median GPU microseconds**. No game execution or FPS estimate. The post-link bytes of arbitrary game pipelines remain unknown.

## Experimental design

**Source.** The disposable replay build uses babyjiang7's [PR 56](https://github.com/sahib453/WinMac/pull/56) and [PR 58](https://github.com/sahib453/WinMac/pull/58) lineage, [lighting PR 68](https://github.com/sahib453/WinMac/pull/68) and [multi-light PR 71](https://github.com/sahib453/WinMac/pull/71) through local 8d32b8d. It includes 13609fb and 5164453 and later alternate-input work. [Local instrumentation](replay/scripts/build.py) adds dual library inputs, per-trial samples and serialized archive reloads with fail-on-miss. No bridge, runtime or original replay source was changed. The old VSH2 with the exact PR58 fingerprint was unavailable. The reconstructed baseline from the local MatMul container is 90,564 bytes of rooted DXIL, FNV 428010019af0ee3a. The original fixture expected e78e489732c0cf68. The runner labels this difference.

**Source.** Earlier [exchange](https://github.com/sahib453/WinMac/pull/62), [ballot reuse](https://github.com/sahib453/WinMac/pull/66), [light-list](https://github.com/sahib453/WinMac/pull/69), sampler and [mixed-precision](https://github.com/sahib453/WinMac/pull/59) experiments address different operations or specialized kernels. [PR 75](https://github.com/sahib453/WinMac/pull/75) handles FP classification, normalization and med3. [PR 95](https://github.com/sahib453/WinMac/pull/95) measures bridge latency and [PR 119](https://github.com/sahib453/WinMac/pull/119) separates mixed encoders. [Strand reuse](https://github.com/sahib453/WinMac/pull/114) and [ambient dispatch](https://github.com/sahib453/WinMac/pull/109) have separate guards. We reused the replay machinery, the prior native RNE implementation from 5ba47ffb, the RT mask study from 174dd03 and the [AGX feasibility bundle](agx/artifacts/study/Report.md). There is no dependency on PR31.

**Verified.** All matrix paths start with the same product bytes, use the same shapes, threadgroups and segment order, and are compared over the complete output including guards. The upstream MatMul runner rotates trial order, warms three times and times one command buffer containing all K segments. The comparison uses CPU-reference fixtures plus a separate differential-only stress set. HairOnly uses the existing resolved-mask comparisons. [The audit](scripts/verify.py) recomputes medians from the raw samples and verifies output equality, reported guards and expected exceptions. Initial runs overlapped LLVM compilation. Later reverse-order checks reduce that confound. Only timestamp counters were exposed through the queried Metal counter sets. Register pressure, occupancy and cache stalls are unmeasured.

## 1. MatMul isolates a translation cost

**Verified and preliminary.** All six [four-way cases](replay/raw/four/) match CPU bits and each other. Selected medians, 72 samples per path. Input format is M × K × N.

| Shape | A WinMac / MSC | B edited AIR | C hand-authored AIR | D Metal reference |
|---|---:|---:|---:|---:|
| 64 × 128 × 128 | 683.96 | 190.19 | 22.46 | 22.98 |
| 64 × 520 × 128 | 1,444.83 | 392.23 | 43.00 | 43.13 |
| 64 × 1536 × 128 | 3,791.19 | 1,018.58 | 119.62 | 120.00 |
| 128 × 256 × 64 | 656.06 | 177.98 | 23.25 | 23.62 |
| 8 × 32 × 8 | 188.96 | 55.19 | 5.08 | 5.38 |
| 80 × 264 × 72 | 840.90 | 223.27 | 22.12 | 21.88 |
| Archived main bytes | 78,554 | 26,838 | 1,412 | 1,368 |

**Source.** A/B keep WinMac's wave and memory semantics. They bind a descriptor heap at 0, sampler buffer at 1 and root bytes at 2. Root dword 4 indexes 24-byte descriptors after a shift by five. The segment order is right, product, left, params. C/D use left, right, product, params directly. C/D compute 4×4 outputs per lane with half4 vectors, an FP32 FMA and explicit rounding points. They reproduce the reference's odd product, paired sum and half accumulation sequence. Their 16×16 groups cover 64×64 tiles. The aligned replay splits K at 256 and preserves the barrier between segments. C assumes the replay's aligned shape contract and valid bounds. Its manual vector algorithm bypasses the cooperative LDS tile and the emulated register packing.

**Source and verified.** [Lower::narrow16](../crates/winmac-shader/src/emit/lower.rs#L3048) builds integer conversion logic before MSC. The MSC AIR retains 208 arithmetic narrowing chains here. The previous local 5ba47ffb guard uses native fptrunc for known nearest-even modes and reconstructs the sign from the FP32 bits on every result. [The AIR experiment](air/scripts/narrow.py) selects the native bits for every non-NaN, including negative zero and infinities. On NaN it returns the input sign, quiet bit and high payload bits. The original FP32 producer remains. The AIR text edit recognizes one observed form and is a diagnostic. [The isolated Rust variant](msc/scripts/lowering.py) makes the decision at the semantic site with the earlier mode test and fallback, before emitting DXIL.

| Paired K1536 comparison | Guard | Signed NaN selection | Median reduction |
|---|---:|---:|---:|
| [Post-MSC AIR, reversed](replay/raw/reverse/) | 1160.21 | 1018.35 | 12.2% |
| [WinMac DXIL, 72 samples](replay/raw/dxsign/) | 1171.02 | 1026.88 | 12.3% |
| [WinMac DXIL, reversed, 84 samples](replay/raw/dxsignBack/) | 1165.88 | 1034.69 | 11.3% |

**Preliminary.** The stock-to-B change includes the much larger gain from earlier native narrowing work. The incremental result is the comparison against the guard. At K520 the DXIL variant took 398.44 vs 449.62. In a [paired run](replay/raw/dxsignAIR/) at K1536 the DXIL selection took 1034.60 vs 1015.75 for the AIR selection. Their archived bodies differ. DXIL is the maintainable place to try this change because rounding mode is known there and the second container rewrite disappears.

**Verified negatives.** Ten targeted Rust tests passed. Five matrices with exceptional half encodings match the baseline with both paths, but even a knowingly incomplete conversion passes this matrix check. In [1,048,576 direct conversion tests](air/raw/edge.csv), bare fptrunc produced **11,176 wrong words**. For 0x7fc02000 the expected 0x7e01 became 0x7e00. Guard, signed selection and an unordered FP compare produced zero errors here. The unordered compare did not give a consistent timing gain. The optional upstream half4 shortcut has a separate one-element error at K1536 (0.001953125) and differences on random exceptional inputs. D above is the reference kernel. Edge cases use an initial-value sentinel in the expected slot. Their aggregate failure is intentional. Check full buffers and guards.

**Limit.** The eligibility proof is local to this compiler and target assumption. Require nearest-even conversion with signed zero, half subnormal, overflow and NaN tests on each target. Keep existing behavior for unknown and non-nearest modes. FP contraction, different optimizer flags and other producer contexts still need differential coverage. The manually written vector kernel is an upper-bound experiment for this matrix layout only.

### Controlling for heap and texture overhead

**Verified and preliminary.** Each pair uses the same vector algorithm and all five ordinary shapes matched. The K1536 numbers come from separate paired runs, so compare across each row.

| Change | Control | Variant | Result |
|---|---:|---:|---|
| [Direct buffers → addresses in PR58 heap](replay/raw/abi/) | 119.96 | 122.00 | Small cost here |
| [Heap addresses → RGBA16Float texture views](replay/raw/view/) | 121.50 | 135.25 | Includes the view conversion |
| [Fence every vector texture read](replay/raw/viewf/) | 135.65 | 842.96 | Large penalty |
| [Fence eight inputs in loop](replay/raw/view-inputs/) | 136.21 | 836.13 | Reproduces most of it |
| [Fence four product reads](replay/raw/view-product/) | 136.77 | 145.38 | Much smaller |
| [Two input fences before loop](replay/raw/view-before/) | 137.25 | 135.85 | Within noise |
| [B with eight input fences → removed](replay/raw/fenceread/) | 1017.98 | 992.71 | Small improvement |
| [B with 12 fences → removed](replay/raw/fenceall/) | 1018.27 | 988.29 | Still far from C |

**Source.** B processes 64 K values per cooperative outer loop using threadgroup memory. C processes four. That multiplies the dynamic exposure to a per-read fence by 16 for a full segment. Both use eight static reads in the input loop. In B there are bounds, format checks and LDS exchanges. In C all lanes use the aligned vector layout. Heap indexing alone cannot explain the large gap in these controls.

**Hypothesis.** Read-only, non-aliasing texture views with a known layout may be eligible for an earlier resource classification change. The disjoint allocations in this experiment satisfy a much stronger contract than an arbitrary bound UAV. Never strip texture fences based only on a syntactic absence of writes through one handle. Test aliases, inter-dispatch writes and ordering first.

## 2. Wave64 vote scratch

**Source.** The HairOnly baseline already has 463 barrier and 197 ballot calls in DXIL. The same counts survive in AIR. [lockstep_stay](../crates/winmac-shader/src/emit/lower/exchange.rs#L685) exchanges conditions between host SIMD-groups through threadgroup scratch. [The prototype](air/scripts/scratch.py) identifies a private store, rendezvous, two reads and a trailing rendezvous. It walks control flow from each read to the next possible scratch write before another retained barrier. Sites connected by such an edge receive different storage. A loop that can reach itself keeps its trailing barrier. It recognizes one emitted shape and requires the original convergence guarantees.

**Verified.** 145 sites and 175 possible next-write edges used four scratch slots and retained one trailing self-edge barrier. AIR barriers fell from 463 to 319. A narrow native signature fell from 459 to 316 candidates. The archived main changed from 151,514 to 150,382 bytes. Static counts do not measure executed barriers. In the six reversed cases the resolved images matched the original bytes.

| Synthetic input | Stock | Colored | Change |
|---|---:|---:|---:|
| Full | 635.88 | 601.54 | −5.4% |
| Center | 93.90 | 91.90 | −2.1% |
| Scattered | 79.25 | 75.00 | −5.4% |
| Two lights, four planes | 138.60 | 132.27 | −4.6% |
| Corner | 43.85 | 42.29 | −3.6% |
| Edge | 47.00 | 45.50 | −3.2% |

**Preliminary.** The [160-sample forward](replay/raw/scratch-color/) and [320-sample reverse](replay/raw/scratch-back/) runs agree in direction. [Storage alone](replay/raw/scratch-storage/), [one slot](replay/raw/scratch-single/) and [one allocation per site](replay/raw/scratch-unique/) do not reliably reproduce the gain. The [storage control](replay/raw/scratch-control/) also isolates barrier removal. **Hypothesis.** A small interference graph in WinMac could reuse the allocation across proven exchange regions. It must prove that the trailing rendezvous has no other memory-order or execution obligation, preserve convergent entry and handle every loop backedge. Image equality alone cannot exclude a race.

## 3. AIR round trip, converter and backend

**Verified.** Extract the wrapped bitcode from one MSC-produced compute entry. Preserve unrelated metadata and the resource ABI. Reassemble typed LLVM with llvmlite 0.43 or Apple's metal-opt, restore the 20-byte wrapper and 16-byte padding, update section sizes, MDSZ, HASH over the wrapped section, UUID and trailing reflection offset when present. Load through Metal, save the descriptor to an archive and reopen it with strict lookup. A controlled high-word scale edit changed UINT_MAX output from 0x4f800000 to the predicted 0x4f000080. The archived main changed at four zero-based byte offsets, 151, 157, 163 and 169. Identity reserialization produced identical archived mains on all seven controls below.

**Limits.** This writer assumes a single wrapped entry, leaves existing reflection and entry signatures intact and checks the original hash. No general reflection regeneration or arbitrary multi-function editing. The Homebrew LLVM 23.1.7 opaque rewrite caused an XPC interruption during archive creation. Its root cause remains unresolved. Apple's typed cleanup passes were accepted but their size changes did not translate to a consistent speedup. HairOnly's library shrank from 228,232 to 185,384 bytes, its main from 151,514 to 151,378, and paired times stayed within roughly 2% in that experiment. MatMul's main grew slightly. See [stage table](msc/raw/stages.csv).

| Entry | Rooted DXIL bytes | MTLB bytes | Main bytes | Main after cleanup | Text relocations |
|---|---:|---:|---:|---:|---:|
| Unsigned probe | 2,588 | 4,772 | 186 | — | 0 |
| MatMul | 90,564 | 67,028 | 78,554 | 78,658 | 0 |
| HairOnly | 281,460 | 228,232 | 151,514 | 151,378 | 13 |
| Gather 776d | 71,864 | 77,840 | 48,042 | 48,290 | 3 |
| Gather 87df | 108,024 | 96,836 | 54,922 | 55,282 | 3 |
| Gather 8bbc | 71,856 | 77,840 | 48,030 | 48,278 | 3 |
| Resolve 9a6e | 519,228 | 415,888 | 288,446 | 289,016 | 1 |

**Verified and source.** For unsigned-to-float, [WinMac](../crates/winmac-shader/src/emit/lower.rs#L7509) decomposes the input into two exact 16-bit pieces for WARP. MSC preserves the arithmetic. [Folded AIR](air/scripts/fold.py), a [WinMac SSA to AIR probe](direct/src/main.rs) and handwritten MSL all matched the independent CPU reference. The four archived mains were 186 / 122 / 84 / 166 bytes. The reversed streaming medians were 17.69 / 17.83 / 17.58 / 19.59 µs, with 16 dispatches per measurement. This is a useful control for semantic equivalence. There is no demonstrated speedup from that fold.

**Verified.** The [experimental LLVM AIR backend](https://github.com/imperatormk/llvm-project/tree/metal-target-poc) emitted loadable libraries for the conversion and the independent vector algorithm. The latter matched the three tested CPU shapes. Its main was 1,378 bytes vs 1,412 via the separate typed writer. Nested heap and texture recovery exposed failures. [Architecture and limitations](ARCHITECTURE.md) explains the distinction between the small translated slice and the manually generated AIR control.
