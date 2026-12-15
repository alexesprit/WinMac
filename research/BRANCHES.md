# Locating repeated work in M5 Pro archive mains

[Read-only recognizer](agx/scripts/distance.py) · [Controlled sources](agx/scripts/distance_test.py) · [Checks](agx/scripts/distance_audit.py) · [Reproduction](REPRODUCE.md#cross-stage-signs-and-loop-distances)

## Result and evidence

**Verified.** A masked 10-byte pattern predicts the signed distance in bytes from its own starting offset to the repeated block or exit in the tested M5 Pro loops. One way to find the encoding is to vary the length of live arithmetic in a loop while preserving everything else. When one [sign change](NATIVE-FMA.md#track-both-copies-after-a-loop-hint) increases the loop body by four bytes, two backward spans increase and a forward skip grows. The bit carries distinguish otherwise plausible contiguous fields.

With bytes numbered from zero, the [recognizer](agx/scripts/distance.py) requires fixed bits and one of two suffixes. It considers only even offsets. Set displacement bit 0 to zero. Read each field in increasing significance.

| Displacement bits | Source bits |
|---|---|
| 1 | byte 0 bit 7 |
| 2–4 | byte 1 bits 4–6 |
| 5, 6 | byte 2 bit 1 and bit 3 respectively |
| 7–9 | byte 2 bits 5–7 |
| 10–13 | byte 1 bits 0–3 |
| 14 | byte 3 bit 4 |
| 15–19 | byte 4 bits 0–4 |
| high part | suffix of five zero bytes adds 0. Suffix 00 ff c7 ff 7f subtracts 2²⁰ |

Only the exercised range is supported. In particular this parameterization does not establish a maximum branch distance, a hardware sign bit at a particular position or any semantics for unobserved suffixes. In the original loop1 archive at +58 this gives +118 to +176, and at +158 gives −78 to +80. The [public decoder output](agx/raw/decoder-copy/loop1.m5) stopped before these bytes. The pattern is different from the public 0f 00 54 layout. The trailing ff c7 ff 7f also appears adjacent to be 03 40 0e here. Looking only for a familiar call signature could misclassify a loop edge.

**Verified.** [Short](agx/raw/distance-short-edges.csv), [long](agx/raw/distance-long-edges.csv), [nested](agx/raw/distance-nested-edges.csv) and [larger held-out](agx/raw/distance-verylong-edges.csv) kernels perform dependent shifts, XOR and addition for 0–3 trips per loop. All 41 GPU outputs matched the CPU including untouched words. The 100 predicted targets match all independently located loop headers and exits. The two preceding header forms were 9e 60 00 0e and 9e 60 01 2e 00 20. The exit pattern was 3e 03 40 0e. Observed distances range from −171,172 to +235,898. We only ran compiler-generated control flow. The 240 single-bit corruptions were offline negative controls on the three moving records in the all-product MatMul, all rejected.

**Preliminary interpretation.** 0x3e in the low seven bits of byte 0 occurs here on forward edges, 0x5e on backward edges. In [131 complete Resolve and Gather archive mains](agx/raw/distance-rt.csv) all 41,442 forward candidates land at a similar control token. All 2,186 backward candidates land four or six bytes after 9e 60. These are correlations on the same device. Coverage, execution predicates, mask operations and general branch classification remain unknown. Other synthetic shader families have backward targets without that header. The scanner never advances through unrecognized instructions.

## What changes in MatMul

**Verified.** [Distances in bytes](agx/raw/distance-matmul.csv) from the repeated block start to the backward record. These exclude the record itself. The two inner iterations after unrolling share the loop control.

| Variant | Inner distance | Outer distance | Main bytes |
|---|---:|---:|---:|
| WinMac stock | 65,894 | 69,736 | 78,554 |
| Signed nearest-even | 18,226 | 21,886 | 26,826 |
| Use analysis | 3,232 | 7,018 | 11,962 |
| With narrower barriers | 3,232 | 6,982 | 11,926 |
| Two-way hint alone on use-optimized AIR | 5,104 | 8,866 | 13,810 |
| Bounded views and relaxed reads, local barriers | 3,230 | 5,316 | 8,770 |
| Same with two-way hint | 5,118 | 7,194 | 10,642 |

**Preliminary.** Conversion changes concentrate inside the inner loop. Narrowing barriers changes the surrounding region, as does much of the view optimization. The doubled FMA set occupies less than twice the original inner span. The [device trials](SYNC.md) provide separate evidence of timing. A byte span cannot measure dynamic instructions, stalls or occupancy.
