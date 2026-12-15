# Narrow private accesses on M5 Pro

[Commands](REPRODUCE.md#narrow-private-storage) · [Earlier uint controls](PRESSURE.md) · [Saved results](agx/raw/meta/subword/) · [Summary assertions](agx/scripts/subword_report.py)

**Verified limitation.** The earlier uint recognizer missed all 14 positive ushort controls. A separate set of address fields explains those misses in these layouts. A large upper-half counterexample also shows why a narrow value range gives insufficient evidence about the native storage choice.

## Array fields

[The original private-array generator](agx/scripts/private.py) rotates 1,024 initial writes by a data-dependent offset. Change one constant index k in a final read or write. The host predicts all 64 lanes, including a hash of the entire local array after a write. [116 builds](agx/raw/meta/subword/probes.log) calibrate these tests. Bytes are relative to the isolated window, bits little endian.

| Access | Window | Encoded value | Bit positions, low to high |
|---|---:|---|---|
| ushort read | 8 bytes | k + 2 | 8, 9, 27, 28, 25, 30, 31, 29, 49, 62, 36 |
| ushort write | 8 bytes | k + 2 | 24, 4, 59, 60, 7, 61, 23, 19, 20, 62, 35 |
| uchar, read or write | 4 bytes | k from 1 to 255 | 5–12 |
| uchar, read or write | 8 bytes | k from 256 to 1,023 | 5–12, 56, 57. Bit 16 also changes with length |

**Verified.** The [frozen predictions](agx/raw/meta/subword/forecast.csv) include 114 calibration builds and 206 reserved builds. All 206 previously unseen bodies matched in full. The two byte-zero cases have different surrounding code and were excluded. The exact window templates, including the fixed registers, are in [subword_fields.py](agx/scripts/subword_fields.py). A separate [donor substitution](agx/scripts/subword_swap.py) kept the original Metal function, metadata and surrounding bytes in a fresh process with strict archive lookup. All [206 changes](agx/raw/meta/subword/swaps.csv) reproduced the donor and host. 196 changed all 64 words, ten changed 63. All guards passed. The byte examples alone cannot distinguish a local address operand from shared address arithmetic.

## Automatic spills

**Verified for these templates.** [Live ushort inputs](agx/scripts/subword_live.py) have a known ascending load order, one barrier and a reverse hash. There is no local array in the source. The long forms use slot v starting at zero instead of k + 2. Four-byte candidate reads use positions 8–14 and compact writes use 24, 4, 5, 6, 7, 22, 23. One compact read was separated from its apparent consumption by many hash steps. Aligning the repeated multiplies located it. A first model missed one read on four of 14 prior positives and missed more above 256 slots. The initial suffix check had accidentally treated bit 49 as fixed. [Clearing the slot first](agx/scripts/subword_template.py) and recording only actual operand contexts gave 63 contexts and 4,488 complete slot pairs across 80 calibration programs.

- [12 initial permutations](agx/raw/meta/subword/pilot-pairs.csv) checked the operand mapping. [Six short and long exchanges](agx/raw/meta/subword/cross-pilot.csv) used compiler-emitted replacement windows with the same surrounding register fields, sometimes from another pressure level.
- [24 more triplets](agx/raw/meta/subword/cross-extended.csv) exercise all seven low positions in the compact forms and nine in the longer ones. [Selection](agx/raw/meta/subword/coverage.csv) covers 50 of the 63 contexts. All 90 tests matched the predicted 64-lane hash. Swapping the reads or writes permutes the inputs. Exchanging both sides restores the result. The tests change several bits together. Individual bits still need separate validation in other contexts.

## The upper-half counterexample

**Verified.** [106 reserved builds](agx/raw/meta/subword/holding.csv) hold the same reverse dependency structure. All outputs match their own CPU models and guards. The source modes in this table read different data. A matched performance experiment is a separate step. Each load here is volatile.

| Source | Programs | Archived AIR before the barrier | Measured private frame rule |
|---|---:|---|---|
| Low half of uint | 50 | Full-width load, mask after barrier | align16(2 × max(N − 248, 0)) |
| Direct ushort | 28 | Narrow load, extension after barrier | Same |
| High half of uint | 28 | Full-width load and unsigned right shift by 16 | align16(4 × (N − 124) + 4) for tested N ≥ 224 |

All 64 positives in the first two sets have a predicted pair at every slot. The 14 negatives are clear. At 248 high-half values the frame is 512 bytes and at 320 it is 800. The new exact patterns give zero hits on all 28 upper-half cases. The earlier uint recognizer finds slot pairs in every case. [Two pilots](agx/raw/meta/subword/upper-pilot.csv) and [26 replications](agx/raw/meta/subword/upper-rest.csv) with the original uint forms all pass the three-way exchange test. This demonstrates the mapping for the observable upper 16 bits. The low bits are unobserved. The precise native representation and the pass responsible are unresolved.

**Verified negative.** [The transfer test](agx/scripts/subword_scan.py) locates 20 of 20 positive narrow stress controls without a hit in the 1,510 zero-frame controls. It also checks the earlier broad classifier against the new upper-half cases. That classifier produced 4,392 excess candidates. Use the exact contexts. Even these have [isolated hits in 358 of 1,905 distinct retained mains](agx/raw/meta/subword/transfer-retained.csv), including 16 zero-frame cases. In four original Resolve pipelines the same compact-write context for supposed slot 84 matches bytes despite a zero-length frame. **None** of the 1,905 contains an exact matched pair. This prevents a claim about narrow spill traffic on the retained programs in either direction.
