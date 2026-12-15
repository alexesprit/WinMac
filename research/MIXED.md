# Mixed texture buffers and dispatch-time admission

[Compiler](SIGN-KEY.md) · [Integer grids](GATHER-KEY.md) · [Private host](msc/scripts/mix_device.py) · [Local measurements](msc/raw/view/mixed/) · [Generated files](msc/artifacts/view/mixed/)

## Testing both branches

**Verified.** On 87df (private volumes) and 8a7b (shared volumes), run all four combinations of R32Uint or R32Float for the class list and RGBA32Uint or RGBA32Float for the optional lookup. Keep the active mask and 1,024 groups. [The existing CPU model and alpha diagnostic](FAMILY.md#confirming-dynamic-reads) are extended in a [private fixture](msc/scripts/mix_probe.py). High bits in the class word keep its two coordinate bytes intact and give finite normal float bit patterns. The stamp in the unused fourth component stays finite and normal. Every complete CPU walk preserves the exact earlier event sequence, valid owners and bounds.

**Verified.** [The compiler](msc/scripts/mix_compile.py) specializes each complete origin set. The list has one typed site, the lookup has two. The [87df](msc/raw/view/mixed/87df99711607dd60-ir.csv) and [8a7b](msc/raw/view/mixed/8a7b68076089f7a8-ir.csv) checks cover the original and four keyed libraries per backend, including actual overload order in AIR. Independent diagnostic versions of all 20 programs use two arrays at binding 3 and preserve bindings 0–2. They record, by lane and view, read counts by type, summed indices and summed payload or stamp words.

**Verified on M5 Pro.** The [standalone host](msc/src/view_encode.inc) reads the root supplied to Metal and the actual view words immediately before selecting the PSO. It verifies the table address, texture resource IDs and pixel formats and calls the [same Rust checker](msc/src/view_live.rs) on the origin list recovered from each compiler trace. Truncated roots or a short table must fail. For each of the four live layouts the host requests all four compiled variants and the original via each compiler. Exactly one specialized state per backend is eligible. The other requests bind the original state of that backend.

Across the two programs and two host builds, the 160 measured commands included 32 hits, 96 fallbacks, 32 stock controls and the same decisions in warmups. All 1,600 measured texture checks matched the retained integer MSC references. All 80 diagnostic files matched 65,536 four-word CPU records each, **5,242,880 records**. Each includes evidence of 32,768 class and 150,436 lookup reads. [87df trace](msc/raw/view/mixed/87df99711607dd60-trace-verify.csv) · [87df intact](msc/raw/view/mixed/87df99711607dd60-plain-verify.csv) · [8a7b trace](msc/raw/view/mixed/8a7b68076089f7a8-trace-verify.csv) · [8a7b intact](msc/raw/view/mixed/8a7b68076089f7a8-plain-verify.csv).

## What the native components predict

**Verified, including a failed prediction.** Compare the four specialized libraries in order float/float, integer/float, float/integer, integer/integer. The first type describes the list. Each digit below labels a distinct byte string within a set, in first-observed order. The pattern is the same across compilers in these columns.

| Program | Ordinary main | Instrumented main | Preamble for either | Metadata within each set |
|---|---|---|---|---|
| [87df](msc/raw/view/mixed/87df99711607dd60-components.csv) | 0011 | 0123 | 0101 | 0000 |
| [8a7b](msc/raw/view/mixed/8a7b68076089f7a8-components.csv) | 0000 | 0123 | 0101 | 0000 |

On 87df only the lookup choice changes ordinary main bytes, at 12 positions. Changing just the list moves thousands of aligned byte positions in the preamble. [Window comparisons](msc/scripts/mix_native.py) show substantial reuse at different offsets. The recorded prediction of a lookup-dependent ordinary main failed on 8a7b, even with confirmed reads on the separate diagnostic path. A difference found by instrumentation can be introduced by that instrumentation.

**Verified.** The 8a7b MSC preamble is 5,120 or 5,184 bytes depending on the class list. Its ordinary sampler relocation moves from object text offset 5,172 to 5,236. Both are at byte 52 of the same main. All 72 symbolic relocations in these 32 specialized archives have stable flags, symbols and positions relative to the corresponding main within their four-way sets. [87df](msc/raw/view/mixed/87df99711607dd60-offsets.csv) · [8a7b](msc/raw/view/mixed/8a7b68076089f7a8-offsets.csv).

**Limits.** These are correctness runs. Counts and sums cannot recover read order. The fixture verifies its own immutable, CPU-visible buffers. Live root fixups, mutations, aliasing, visibility and variant economics remain unresolved. No claim of arbitrary format equivalence, physical post-link identity or performance follows.

## Reproduce

After [Gather admission](GATHER-KEY.md#reproduce), run `bash msc/scripts/mix_audit.sh audit` from `research/` to recheck all evidence. [Log](msc/raw/view/mixed/audit.log). Use `run` in a fresh private experiment with the earlier grid and compiler assets and Metal access. To inspect only the byte result, run `python3 msc/scripts/mix_native.py audit 87df 8a7b` then `python3 msc/scripts/mix_offsets.py audit 87df 8a7b`. The byte script records −1 for unequal-length comparisons. Read the offsets tables for relocation meanings. The component table uses serialized tuples for identity.
