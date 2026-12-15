# Indexed reads on G17S

[Uniform reads](UNIFORM.md) · [Reproduction](REPRODUCE.md#indexed-device-reads) · [Recognizer](agx/scripts/device_window.py) · [Results](agx/raw/memory/) · [Local archives](agx/artifacts/memory/)

**Decision.** A small set of memory operands can be identified and tested with device execution. Use these findings for comparisons in known contexts. The tests do not establish a general instruction encoding, dynamic transaction counts or post-link bytes.

## Which value supplies the index?

**Verified.** A kernel writes its grid coordinates and one loaded value, permuted across four output positions. The grid is 4 × 4 × 4. The first version let the compiler schedule the selected coordinate first. Adding either a guard (`i < 59`) or an earlier store and a device-memory threadgroup barrier kept all three coordinates live. In each pair, just one byte of the main changed. The experiments reuse the feasibility host, strict archive lookup and original extraction path. All modifications are confined to synthetic archives.

Read the following as adjacent byte windows from `pack-0-vxyz-y`. The second operation uses the loaded y component as the index for a scalar read. Replacing `04` at byte 3 of the second window with `06` selects z. The input includes complete permutations of the integers 0–16,383, so any number of dependent reads stays within the allocated 64 KiB.

```text
+04   1f 00 03 0a 78 2a 10 00
+12   0f 00 03 04 18 02 10 c0    41 20 80 00 00 00
```

In this family the first high nibble tracks the starting destination position. Byte 3 divided by two selects a previously written position. Here the first read produces positions 1–4, and y selects position 2. For the tested scalar and typed vectors a value of zero can select a varying input. A value of 4 or 6 can select an index for a scalar read. This conflicts with the simple disabled-index and vector-width interpretations.

| Selector substitution | Strict runs with two inputs each | What stays fixed |
|---|---:|---|
| [Coordinate to scalar](agx/raw/memory/grid-index-swaps.csv) | 48 | Suffix `41 00` |
| [Coordinate to typed read](agx/raw/memory/grid-typed-swaps.csv) | 34 | Width and stride. Exclude mode changes |
| [Three scalar producers](agx/raw/memory/grid-dependent-swaps.csv) | 48 | Suffix `41 00` after guard or barrier |
| [One vector producer](agx/raw/memory/grid-packed-swaps.csv) | 60 | Suffix `41 20` with immediate dependence |

We predicted the changed field from the producers before requiring equality to an independent complete donor. The store and all unselected results must stay intact. The same check covers a single varying operand in both directions. A source position that is also a destination and a source used only once can affect a second field. Its meaning is unresolved.

**Verified decoder comparison.** The pinned [agx-re](https://github.com/ADevWithAnIdea/agx-re) G17g table has SHA-256 `dd0b8520d5558792d180cdb8364d21d10331c7e65ee38b36a827d0a37bb95988`. We invoke `decode_one` at the field locations independently, including after the first miss. In [32 two-read examples](agx/raw/memory/grid-g17g.csv), it consumes 20 first regions through the first six bytes of the second one. The other 12 first load words and six second load words appear as `operand_word`. On 26 recognized second loads its `index_reg` stays at 32. That value alone cannot select the observed source. This comparison concerns one implementation on our G17S corpus. It provides no controlled hardware comparison with a G17g device.

The recognizer reports an eight-byte core and optional observed suffix. It accepts only tightly constrained slot-zero forms. Across the [681 new kernels](agx/raw/memory/grid-decoded.csv), 1,443 candidates match and 48 other regions are excluded. Field corruptions, odd offsets and truncation have negative checks. These are consistency tests on controlled data. An arbitrary match in a large shader remains preliminary.

## How many words travel together?

**Verified in the controlled family.** Decode the candidate width as 1 + bits 5–6 of byte 4. It gives 1, 2, 3 or 4 for `18`, `38`, `58` or `78`. A typed `uint4*` input can leave a four-word form even if the result uses just the first component. For simple adjacent scalar accesses `x[i * stride + start + j]` the following rule predicts the runs of contiguous output positions.

1. Work in unsigned 32-bit words and use a positive stride.
2. Let `m = stride & -stride`, the largest power of two dividing the stride.
3. Group adjacent j with equal `(start + j) // m`. Our largest result has four words.

For four scalars starting at 397, a stride of four gives `[3,1]`. At 398 it gives `[2,2]` and at 400, `[4]`. A stride of 32 at 397 gives `[4]`. [The initial rule](agx/raw/memory/grid-fit.csv) capped m at four and missed ten cases out of 178. Removing that cap fits those examples. [Predictions written before compiling](agx/raw/memory/grid-plan.csv) then matched [258/258 fresh cases](agx/raw/memory/grid-blind-result.csv), with strides 5–256. Scope is the small MSL family with a direct device pointer. No claim about loop-dependent addresses or alignment constraints on independent AIR.

**Verified ownership.** Compute table field 13 points to a byte vector in `__GPU_METADATA`. Interpreting it as an unordered list of nonzero little-endian 16-bit values matched the group starts ≥256 in [368/372 cases](agx/raw/memory/grid-literals.csv). Four examples have one halved value. This comparison includes kernels with no stored literal. At lower offsets the compiled form often has no pool. The experiment does not assign a general meaning to type 6 records.

[Shift one group](agx/scripts/lane_pool.py) checks each component of 64 lanes against a CPU model and the unmodified case. In 46 of 88 positive shifts, changing one literal exactly reproduced a compiled donor with all text fixed. [All 46](agx/raw/memory/grid-pool-swaps.csv) loaded and executed. The other 42 changed the main too. Moving the first group past a second group worked as a metadata-only edit in 0/14. Moving it earlier by the same amount worked in [14/14](agx/raw/memory/grid-order-comparison.csv). The two directions independently demonstrate the `[3,1]` grouping at 397 with stride four. A shift of the first literal by −64 changed the first three output words only. Shifting the second literal by +64 changed just the fourth output.

All 250 substitutions pass both full output checks. The [ordered audit](agx/scripts/lane_audit.sh) also verifies all 681 original kernels, including guarded writes and untouched sentinel bytes. These are correctness experiments. There is no GPU speed claim.
