# Post-processing an unmodified MSC library

**Verified.** Start from the [same input library](replay/artifacts/current.metallib) as path A. No emitter tags or special DXIL are needed for this route. [stock_demand.py](air/scripts/stock_demand.py) walks backward from a signed low or high packed half. It requires the exact subnormal, round-to-even, overflow, signed payload and value-sharing equations of the WinMac integer implementation. The optional integer-leaf mode materializes a bitcast pair. Unknown forms fail to match. The script converts matched nodes to a native narrowing plus sign and payload repair, then [follows uses](air/scripts/demand.py). The result still depends on the measured M5 Pro widening and nearest-even behavior. Restrict it to these semantics and this compiler.

The [recognizer test](air/scripts/stock_test.py) perturbs each of 37 equations, changes seven semantic details, checks six input programs including RTZ and checks four shift forms. A conservative first version retained all repairs passing through `lshr exact`. For a direct `shl i32 x,16` definition the discarded bits are zero. Normalizing only that edge in the proof admitted 64 more repairs for elimination. LLVM retains the original exact flags. See [initial log](air/raw/stock-demand.log) and [new log](air/raw/stock-exact.log). The 16 retained repairs include raw product uses.

## Equivalent dispatches

**Preliminary.** [72 samples per path and shape](replay/raw/stockFour/manifest.json), medians in GPU µs for complete offline dispatch sequences, including all K segments. All six sets of results agree with the CPU reference over all output and guard bytes. [Five stress comparisons](replay/raw/stockEdge/) also agree across the four GPU paths. They intentionally use placeholder expected bytes, so their aggregate CPU-check status is false. See [methods](REPORT.md#experimental-design) for the input revision and harness.

| M × K × N | A unmodified | B post-process | C direct AIR | D Metal |
|---|---:|---:|---:|---:|
|64 × 128 × 128|509.27|34.13|17.33|17.79|
|64 × 520 × 128|1444.00|78.00|43.13|43.25|
|64 × 1536 × 128|3783.63|190.48|121.04|121.50|
|128 × 256 × 64|656.83|37.27|23.46|23.63|
|8 × 32 × 8|189.54|16.13|5.10|5.38|
|80 × 264 × 72|841.13|45.38|22.19|22.19|

**Verified.** A and B retain the MSC top-level arguments, texture heap, threadgroup data exchange and 16 × 16 launch. C is separately written vector AIR and D uses the replay's Metal reference with their own buffer binding path. They illustrate available headroom. The general RDNA2 prototype does not generate C. [The earlier signed AIR experiment](REPORT.md#observable-fp16-payloads) and tagged WinMac have identical archived mains. This B also has 11,962 bytes but 2,561 byte positions differ from those two. The [reverse run](replay/raw/stockRev.log) measured 188.71 vs 188.77 µs. [Strict vs proven shifts](replay/raw/stockStrict.log) measured 293.60 vs 188.38 µs.

**Verified.** 17 further program/variant pairs from synthetic GFX10 streams match stock, each over 1,048,576 words, including escapes, feedback, mixed and raw outputs. [Floating inputs](air/raw/stock-graph-gpu.log) and [integer leaves](air/raw/stock-integer-gpu.log) include overlapping controls. Known failing bare narrowing variants are retained separately. The [25-library census](air/raw/stock-census.csv) matched 329 graphs in nine libraries. It proved 100 repairs unnecessary. All nine and two further guarded-texture combinations [compiled into archives](air/raw/stock-panel.csv). No correctness or speed claim for those unexecuted shaders. The census is selected, with no weighting by frame frequency.

## Isolating resource costs

**Source.** The upstream fixture binds three distinct, aligned RGBA16Float views over nonempty, resident buffers. The heap has 24-byte entries with a base address, view ID and flagged length. A separate stride word is 8. The following are isolated ablations on this input contract. Changing the bound format, aliasing, synchronization, length or view offset can invalidate them. These scripts must stay outside the runtime.

**Preliminary.** Paired K1536 measurements in µs. Tap the run name for the individual controls. The two workgroup barriers remain in every variant. Short cases show greater clock variation.

| Change | Before | After | After main bytes |
|---|---:|---:|---:|
| [Extra standard passes only](replay/raw/fmtControl.log) |189.63|189.46|11962|
| [Fold 16 stride sign tests](replay/raw/fmtTags.log) |189.33|186.54|10510|
| [Remove 48 redundant RTZ preparations](replay/raw/fmtHalf.log) |189.38|184.04|9914|
| [Both, all 12 texture fences](replay/raw/fmtReal.log) |188.88|180.71|8248|
| [Then return half texels and widen](replay/raw/viewHalf.log) |179.88|180.10|8248|
| [Instead use bounded pointer reads](replay/raw/viewBound.log) |179.81|175.10|8934|
| [Remove eight input fences from combined](replay/raw/viewRead.log) |179.90|168.04|8154|
| [Then use bounded pointer reads](replay/raw/viewBoundRead.log) |168.88|164.50|8806|

**Verified.** The pass-only control has an identical archived main. The half texture substitution also yields the same archived bytes as its float equivalent both with 12 and with four texture fences. Bounded reads guard the coordinate against the descriptor length in texels, use the valid first texel as a safe fallback address, and return zero for out-of-range coordinates. They keep explicit widening. Only the synthetic disjoint inputs justify trying this. A texture fence is insufficient evidence of ordering for unrelated pointer operations. [Combined format](replay/raw/fmtEdge/), [bounded](replay/raw/boundEdge/) and [relaxed](replay/raw/boundAll/) stress outputs agree across slots, including guards. [Fence ablations on unspecialized B](replay/raw/stockRead.log) also improved from 188.21 to 175.50 µs with just the four product fences.

**Verified counterexample.** [The texture test](air/src/texels.metal) reads every half encoding once per channel in fast and safe math modes. Raw and half texture loads preserve the payloads. Float texture reads agree with widening either. Explicit RTZ, direct narrowing of the widened read, and float texture write agree. All three differ from raw bits at 8,180 of 262,144 components per policy, exclusively NaNs. Keep a conversion boundary when raw bits can be observed. [Output](air/raw/texels.log) includes per-class errors. **Hypothesis.** A binding specialization guarded by concrete view metadata could handle the redundant RTZ case. The extra complexity of pointer substitution looks less compelling given the small additional gain.

[Commands](REPRODUCE.md#stock-msc-air-and-typed-resources) · [Audit](scripts/stock_audit.py) · [Raw replay summary](replay/raw/summary.csv)
