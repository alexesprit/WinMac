# Connecting MatMul output coordinates to archived AGX

[Run these tests](REPRODUCE.md#native-conversions-and-fma-attribution) · [64-site map](agx/raw/fma-site-map.csv) · [All sign trials](agx/raw/sign-all.csv) · [Primary replay](agx/raw/fma-site-replay.csv) · [Held-out replay](agx/raw/fma-held-replay.csv)

**Verified on this M5 Pro.** The same annotated AIR can localize operations in a full WinMac compute archive. In the use-optimized MatMul main, each of the 64 FP32 FMA results immediately narrowed to half has one distinct archived bit controlling the sign of its addend. All 64 single-site differences are one bit. Flipping the indicated bits in memory for comparison reconstructs eight independently compiled whole main sections exactly. All dispatched MatMul libraries came from the compiler. We made no game archive substitutions. Nothing here reads the post-link driver image.

## Why precision alone failed

**Verified.** [A controlled AIR edit](agx/scripts/fma_map.py) exchanged selected FP32 FMA plus narrowing operations for explicitly half-precision FMA. Changing the declaration alone reproduced all 11,962 original bytes. Changing all 64 arithmetic operations yielded 11,942 bytes. Even a single change at site 63 disturbed 6,400 aligned byte positions with no size change. Reordering and register assignment remain possible contributors. This was a localization experiment with intentionally different semantics.

**Verified.** Instead, [complement the sign of one addend](agx/scripts/fma_sign.py) via fneg, retaining precision and rounding points. The bits land at offsets 5,742 to 7,946 in the archived main. Changing the first source of each FMA separately also probes the product sign. Relative to the local window starting four bytes before the addend change, the following hold in this module.

* Byte 4 bit 4 toggles the addend sign. Its unmodified value was 0x81 in 55 cases, 0xc1 in eight and 0x83 in one.
* At the 63 sites starting with 0x81 or 0xc1 in byte 4, changing the product sign gave 0x82 or 0xc2 respectively. The main grew by two bytes and 02 00 appeared at relative offset 8. Other changes elsewhere preclude treating the insertion as an isolated edit.
* Site 2 already had 0x83. There only bit 1 of byte 8 changed when negating the product.

These are local alignment anchors. They do not prove all instruction boundaries or a register namespace. The exact fields and offsets are specific to the saved input and toolchain.

## Connect each site to output values

**Verified.** [The PR58 replay adapter](agx/scripts/fma_replay.py) takes the original 16 × 16 group shape and the same three indirect bindings as the main study. Each probe activates exactly one K pair. The four 64 × 8 × 64 fixtures have one odd product equal to 1 per output, all others zero and C initially zero. The original gives +1 and changing its active FMA addend gives −1. Six compiled tag libraries invert signs for sites whose zero-based AIR ordinal has the corresponding bit set. Reading the six signs reconstructs the site ID at each output.

With p the zero-based K pair, r the row and c the column, the observed ordinal is

```text
site = (p & 1) + 2*(c & 3) + 8*(r & 3) + 32*((p >> 1) & 1)
```

For these matrices, each site affects precisely 256 coordinates across the four probes. [The checker](agx/scripts/fma_attribution.py) validates the formula against the six masks, an additional held-out subset, all-addend and all-product markers, single sites, even-only products and the precision controls. [The extension](agx/scripts/fma_extend.py) uses 80 × 264 × 72 with partial tiles and pairs 4, 37, 126, 129 and 131, spanning two K segments. All 100 original and 25 held-out replays matched the predicted complete buffers. The unchanged library, hand-authored AIR and Metal source also agree with the CPU fixture. The upstream report correctly calls changed controls mismatches. These outputs are intentionally segregated from the optimization benchmarks.

**Verified counterexample.** For the precision probe, evaluate 3072 × (1 + 1/1024) − 2⁻¹⁴ with normal inputs. The FP32 intermediate rounds to 3075 and then to 3076 in half. Rounding the exact sum once gives 3074. The measured difference at every affected coordinate is exactly two. Do not lower the translated packed operation to a native half FMA based solely on the input and output types.

## Follow the marker back to RDNA2

**Verified.** [An isolated decoder hook](msc/src/markers.rs) sign-tags the addend of either half of a packed FMA in a private in-memory code copy, before WinMac constructs the CFG. It decodes again and asserts the expected field change. The shader has 555 decoded instructions including 32 packed FMAs. Mask zero reproduces the tagged use-analysis build (`demand`) exactly. Its main and the AIR rewrite starting from signed narrowing (`packed2`) are equal. The rewrite starting directly from original MSC output (`stock-exact`) has the same size but 2,561 different bytes between offsets 8,238 and 11,729. All 64 sign anchors precede those differences.

[All 73 compilations](msc/raw/marker-proof.csv) passed the cross-stage check. DXIL negation by subtraction from negative zero feeds tertiary opcode 46. MSC expresses this as fneg on the addend of air.fma.f32. Removing just the marker negations and normalizing SSA numbers in each stage recovers its unmarked function body exactly. Each native main matches the prediction from the earlier AIR markers. At decoded PC 1,432 the low half maps to DXIL %1441, AIR %1132 and archived offset 5,742 bit 4. The high half gives %1456, %1143 and 6,726 bit 4. See the [joined site map](msc/raw/marker-map.csv). These are program-local IDs.

[60 further PR58 trials](msc/raw/marker-replays.csv) used the independently emitted RDNA2 marker variants. All actual buffers and guards matched the sign predictions, including the second segment. The saved `match` column compares against unchanged arithmetic. A false value is expected whenever the marked operation is active.

## Track both copies after a loop hint

**Verified.** In [six builds without unrolling](agx/raw/fma-layouts.csv) each all-addend change altered exactly 64 sign bits. A narrow template initially missed the baseline and signed variants. The low nibble in byte 0 is 9 there and 1 in the four versions that narrow immediately. **Preliminary.** It correlates with the observable precision of the result in these builds. It does not identify all FP32 or packed operations.

**Verified.** In `stock-exact-tile2`, the AIR still has 64 FMA calls. Changing one at a time identifies [128 archived copies](agx/raw/fma-mapped.csv). Of 64 perturbations, 58 change two bit-4 positions and one changes a bit 4 and a bit 6. At five sites the second change requires an extension. Byte 2 gains 0x04 and four bytes beginning with 0x91 appear after the first four. Each insertion changes three distinct [control-flow distances](BRANCHES.md). A complete comparison with these distances adjusted explains [all 13 combined trials](agx/raw/fma-distance.csv), including five lengths from +4 to +20. The earlier +2 product-sign trials also reconcile this way, including [all products together](agx/raw/distance-mul.csv) at +126 bytes. Tests compare data only. The experiment does not patch any game executable or pipeline archive.
