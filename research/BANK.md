# Read-only data placement on M5 Pro

[Intact and two-pass trials](PLACEMENT.md) · [Uniform metadata evidence](UNIFORM.md) · [Audit and ordered commands](agx/scripts/bank_audit.sh) · [Sources](agx/scripts/) · [Tables and logs](agx/raw/memory/) · [Libraries and archives](agx/artifacts/memory/)

**Verified.** One extra statically indexed word can change Apple's placement of an entire input table. The boundary moves with the layout. **Preliminary.** In one flat 250-word workload the new placement costs about 7% relative to an equivalent device input. In the indirect experiment even the sign depends on packing. These results support testing alternatives on intact programs. They do not justify a global address-space substitution.

## Controls

The [synthetic kernel](agx/scripts/bank_case.py) runs one rolling multiply and XOR per input word, with two additional words read from a different part of memory before and after the fold. Every output depends on the thread ID. Two 64 KiB input patterns, independent CPU arithmetic and full output comparisons check the small dispatches. The following numbers refer to the [flat MSL runs](agx/raw/memory/split-pilot-view.csv). F0, F1 and F14 are measured metadata fields. F0 tracks register demand in prior [stress tests](PRESSURE.md). Their hardware definitions remain open.

| Inline words | Address space | Words in type 5 for input 0 | F0 | F1 | F14 | Prefix bytes | Main bytes |
|---:|---|---:|---:|---:|---:|---:|---:|
| 249 | constant | 248 | 3 | 256 | 0 | 64 | 6,010 |
| 250 | constant | 0 | 70 | 12 | 0 | 64 | 5,782 |
| 250 | device | 0 | 11 | 256 | 0 | 2,752 | 6,064 |

**Verified controls.** The [40-size scan](agx/raw/memory/bank-first-view.csv) fixes the start at word 512. Splitting the last eight words onto a further binding at 250 preserves a type 5 span of 242 with F0 of 8. [Timing](agx/raw/memory/ordered/common-4096.csv) does not favor this split consistently. The exploratory split uses read-only views of one allocation. Keep that ABI separate from the disjoint test below.

[Changing only the load definitions](agx/raw/memory/bank-shape.csv) to reverse order loses the span by 249. With the same arithmetic, `uint4` grouping at 256 reduces 258 AIR loads to 66 and leaves both pieces of executable text unchanged. The same text equality holds on all seven sizes for this grouping. Moving the base to 513 loses the span by 248 and consuming both extra words early retains it through 250. The last two tests change the data or arithmetic and are diagnostic only.

## AIR isolation and performance

[Retagging](agx/scripts/bank_air.py) starts with AIR inside a runtime archive. The general MSC container writer did not handle its four trailing tables. Reuse the [runtime repacker](air/scripts/ballot.py), verify each table offset and keep its bytes. Compare four reassembled libraries.

1. `as2` retains the original constant input.
2. `relax` removes the function-level `writeonly` effect while preserving the output argument attributes.
3. `change` also retags only input 0, its GEPs, loads, signature and binding metadata to device.
4. `as1` comes from compiling the matching device MSL directly.

[Primary](agx/raw/memory/bank-library.csv) and [additional](agx/raw/memory/stretch/bank-library.csv) checks cover 12 sizes. All 48 libraries execute on both input patterns. The changed bitcode equals the device control, including Apple serialization. RLST and SLST can still differ in their containers. Main, prefix, metadata and relocations match the respective native pairs (1, 2 and 3, 4) and their MSL inputs. Relaxing the effect alone does not trigger the result. This evidence applies only to these argument types.

The ordered host reloads the required archives, clears a common output, dispatches groups of 64 and copies a full snapshot between compute encoders. It checks every lane plus 64 guard words. Adjacent timestamp windows must not overlap. Each order has a warm-up, an excluded first round and 11 timed rounds with rotated positions. The inverse order also reverses the size walk. Within each round average the two controls per class, then take the median relative change from constant to device. Negative is faster. 4,096 groups per measurement here.

| Words | [Same allocation](agx/raw/memory/imported/ablation-4096-pairs.csv), forward / reverse | [Independent allocations](agx/raw/memory/disjoint/separate-4096-pairs.csv), forward / reverse |
|---:|---:|---:|
| 249 | −0.08 / −0.59% | −0.71 / −0.39% |
| 250 | −7.17 / −7.16% | −7.21 / −7.10% |
| 256 | −7.54 / −6.88% | −7.54 / −7.69% |
| 288 | −7.46 / −7.77% | −7.47 / −8.29% |

**Preliminary.** At 250, with independent buffers, the medians shift from 184.46 to 170.98 µs and from 183.81 to 170.75 µs. At 288 in the same run the individual forward medians point the other way even though 10/11 paired comparisons favor device. Clocks vary strongly. The [additional cases](agx/raw/memory/imported/held-4096-pairs.csv) include large differences between identical native controls and changes in direction. Reject the initial [unordered attempt](agx/raw/memory/timing/) for encoder overlap. Treat the [1,024 group results](agx/raw/memory/ordered/common-1024.csv) as a sensitivity check.

## Indirect resource control

The [host](agx/scripts/bank_heap.py) encodes a 4,104-byte argument table with 4,096 bytes of inline data and a live address of a separate input plus 512 bytes. It checks Tier 2 support and declares residency following [Apple's argument buffer guidance](https://developer.apple.com/documentation/metal/improving-cpu-performance-by-using-argument-buffers). The nested address remains a device pointer. Both outer classes compile to `air.indirect_buffer` with the corresponding `air.address_space`. Scalar and `uint2` layouts preserve table size and pointer position. All [20 scalar](agx/raw/memory/indirect-extra.csv) (including the [pilot pair](agx/raw/memory/indirect-pilot.csv)) and [18 packed](agx/raw/memory/indirect-control.csv) programs reproduce the original on both patterns.

**Verified.** Unlike the flat controls, packing changes both native regions for all 18 comparisons. With scalar inline fields the constant F0 rises from 2 to 72 at 250 words. With packed fields it rises from 3 to 71 at 251. We kept the four timings separate. All 864 full snapshots passed.

| Words | [Scalar to device](agx/raw/memory/indirect/nested-4096-pairs.csv) | Packed to device | Pack constant only |
|---:|---:|---:|---:|
| 249 | −2.44 / −3.33% | +2.22 / +1.97% | −1.77 / −2.37% |
| 250 | −5.80 / −6.17% | +1.30 / +2.53% | −5.43 / −5.90% |
| 251 | −6.16 / −6.46% | −3.48 / −3.32% | +0.41 / −0.27% |
| 288 | −6.37 / −7.11% | −4.55 / −4.70% | 0.00 / −0.87% |

**Hypothesis.** The final compiler trades a finite uniform input area and initialization code against ordinary loads. The shorter archived main can be slower. There is no measured universal capacity or latency model here.

## Reproduce

From `research/` use `bash agx/scripts/bank_audit.sh` for the saved runs. This verifies CPU references, sidecars, timing records, native identities and guard checks. The [script](agx/scripts/bank_audit.sh) also lists the exact order of individual modules. Use `bash agx/scripts/bank_audit.sh run` on fresh output after the [uniform experiments](REPRODUCE.md#uniform-buffer-reads). It needs Metal and the same Apple tools. The exploratory overlapping timer is excluded.
