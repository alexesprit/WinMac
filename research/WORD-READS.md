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
