# R32Uint buffer reads on M5 Pro

## Isolated control

**Verified.** [Handwritten MSL](air/src/word.metal) for `texture_buffer<uint,access::read>` becomes a call to `air.read_texture_buffer_1d.u.v4i32` with final integer 1. The [Resolve inputs](VIEW-FORMAT.md) instead use `s.v4i32` with 0 on mode-0 reads. [The experiment](air/scripts/word_probe.py) keeps the original MSL library and crosses both spellings with both integers in a controlled single-function repack. Only those call/declaration tokens change. All five pipelines pass strict reload. They produce identical 158-byte archived main regions and identical complete results.

[The host](air/src/word.m) uses separate immutable texture and pointer inputs with the same bytes, respecting handwritten buffer no-alias attributes. Nine widths from one through 65,536 cover every element, repeat first and last, then test ten out-of-range coordinates each, including the unsigned high bit and all ones. Pointer indexing always selects a valid word before loading. The GPU stores the entire four-component texture result and the index, validity, pointer value and width. The CPU checks every word. The [MSL specification on texture buffers](https://developer.apple.com/metal/Metal-Shading-Language-Specification.pdf?changes=_6#page=45) specifies zero RGB and one alpha on an out-of-bounds read for a format without alpha.

All 514,220 rows matched, including 450 out-of-range rows. X equals the bounded load or zero. Y and Z are zero, W is one. There is no evidence of a speed difference from changing these two tokens on this fixture. The test does not establish a general meaning for the final argument or interchangeability on other bindings. [Per-width rows](air/raw/word/checks.csv) · [Native identities](air/raw/word/native.csv) · [Local libraries](air/artifacts/word/).

From `research/`, using the Apple Metal toolchain on PATH, run these commands. Replace `audit` with `run` to produce missing results.

```bash
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
python3 air/scripts/word_probe.py audit build
python3 air/scripts/word_probe.py audit device
```

## Whole Resolve read study

**Verified setup.** The host [reuses the integer-format proof](VIEW-FORMAT.md). Its Metal runner makes nonempty R32Uint texture buffers with origin zero, the same GPU buffer address in descriptor field 0 and an exact byte count in field 16. Both views and buffers remain resident. All bound inputs are immutable for these commands. This stronger contract is specific to the fixtures. A format sign bit or read-only access qualifier on its own cannot establish it.

[The matcher](air/scripts/word_ir.py) additionally requires that the integer aggregate has one user, that the status field is unobserved and that only component X of the extracted vector is read. In the 20 programs each compiler route has 736 accepted reads, 80 multicomponent exclusions and 60 previously unresolved choices. Writes, shared raw/typed slot 302 and any dynamic choices stay unchanged. The first program has 37 accepted reads. In the [256-group CPU witness](msc/raw/coeff/transfer/8c99-lit-uneven-256-split-stock/cpu.log), slots 67 and 95 have 143,360 and 77,824 reported reads within the first 32 bytes each. These host counts motivate the partition. Hardware transaction counts are unknown.

[The experiment](air/scripts/word_build.py) changes the integer call only after confirming that the input is byte-identical to the format-only experiment. It loads the address and the 64-bit byte length, divides the length by four and bounds-checks a zero-extended 32-bit element. For an invalid coordinate it loads valid element zero and selects zero as the result. There is no out-of-range raw pointer. This depends on the nonempty immutable backing and checks the whole width before loading. The byte length is **not** assumed to have this meaning in arbitrary runtime descriptors. Compare the same verified format-only cleanup against just the repeated pair, other admitted views, or both together.

[Static census](air/raw/word/plan.log) · [Pilot AIR](air/raw/word/8c9910d177e922b6/build.csv) · [Pilot archive](air/raw/word/8c9910d177e922b6/native-repeated-other-both.csv). The pilot reduces integer texture operations from 44 to seven on both routes. Overall AIR load count increases by 101. The MSC main grows for either isolated subset yet shrinks by 2,136 bytes together. The direct main shrinks in all three builds.

**Verified.** [Sixteen malformed records or uses](air/raw/word/negative.csv) reject. All four private replay hosts match the recorded descriptor contract. The four libraries per backend reloaded strictly. All 216 saved planes in the [initial 8c99 replay](air/raw/word/pilot-summary.log) match, including the untouched guard surface. As in [the format experiment](VIEW-FORMAT.md#controls-and-protocol), use two orders, rotated per trial, a warm-up and eleven timed trials. Three inputs in this pilot, first two in the transfer test.

**Preliminary.** On 8c99 alone the two frequently read views in isolation cost +1.31% MSC, while the other scalar views alone cost +0.53%. Combined they saved 0.50%. Direct AIR gave −0.67%, −1.15% and −3.22% respectively. All 66 direct paired trials favored the combined edit. The two routes did not run in the same command, so the within-route deltas are more informative than cross-route time ratios.

[Audit](air/scripts/word_audit.sh) with `bash air/scripts/word_audit.sh audit pilot` after the format audit. This also covers the synthetic probe and matched host checks. No fixture edits or device launches occur in audit mode.

## Transfer to all twenty programs

**Verified.** In a four-arm run per compiler with `lit-uneven` and `late-uneven`, all 960 arm checks passed. All 2,880 saved planes matched the CPU. This total includes the first two conditions from the pilot, counted once. [The 120 new libraries](air/raw/word/native-rest.log) including the [pilot](air/raw/word/native-pilot.log) passed strict reload. One program has 33 eligible instead of 37. The CPU traces for all 40 cases bound both frequently read views to the first 32 bytes. For 19 programs, their combined read count rose from 221,184 to 278,528 on the late input. The remaining program used 155,648 and 147,456.

**Preliminary.** Median of 80 ordered effects per row. Both-order counts are out of 40 program/input pairs. Native size deltas refer to 20 programs, relative to the matched integer-format control.

| Path | Pointer reads | Median | Ordered wins | Both faster | Both slower | Median main bytes change |
|---|---|---:|---:|---:|---:|---:|
| MSC | Repeated | +1.37% | 11 | 5 | 34 | +3693 |
| MSC | Other | +0.34% | 33 | 15 | 22 | +1758 |
| MSC | All eligible | +1.33% | 18 | 8 | 30 | +3648 |
| Direct | Repeated | +0.21% | 34 | 16 | 22 | +361 |
| Direct | Other | −0.45% | 53 | 26 | 13 | −87 |
| Direct | All eligible | −0.53% | 54 | 23 | 9 | +434 |

[Aggregates](air/raw/word/summary-panel-lit-uneven-late-uneven.csv) · [Native and device join](air/raw/word/effects.csv) · [Breakdown](air/raw/word/analysis.log) · [Script](air/scripts/word_analysis.py). The pilot overestimated both gains. With the full change 13 of the 23 both-order direct wins have a larger main. Four of 30 both-order MSC losses have a smaller main. Neither a tiny observed footprint nor the reduced number of texture operations justified this intervention. Retain the original typed accesses. No general buffer rewrite was added.

From `research/` run `bash air/scripts/word_audit.sh audit` to include the full transfer. Replace `audit` with `run` to generate missing controls on a compatible machine with the same local dependencies.
