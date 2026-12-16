# Dispatch safety and fallback costs

[Fast and reference kernels](MATRIX-GRID.md) · [Recognition requirements](MATRIX-MATCH.md) · [Earlier guard](GUARDED.md) · [Reproduction driver](replay/scripts/matrix_admit.sh)

**Decision.** Selection and typed access materially change the result. In the dockside model an expanded-grid SG path retains a benefit with a cached validation record. The same schedule using shuffles matches it. Guarded typed MPP loses to FP16 for two of three sequences. A fresh host proof per call is expensive. None of these tests establishes the actual admission rate.

The initial panel below used plain byte lengths. For the WinMac encoding and the later shared-read kernels, use [the tagged descriptor experiment](#tagged-descriptor-experiment).

## Method

**Source.** The [private build](replay/scripts/matrix_admit.py) reuses the prior matrix isolation study's backing and same-view checks and [the original indirect dispatch and fences](../tools/metal/frame-replay/matmul-native.h). The existing [PR59 guard](../tools/metal/frame-replay/matmul-guard.metal) is narrowly scoped. The isolated experiment extends validation to R16 and RGBA16 float and unsigned views, the original slots for each layout, and the [subdivided grids](MATRIX-GRID.md). No runtime edits.

1. Check the heap and type table, buffer-backed views, alignment and size metadata, backing allocation ranges and identity of the shared A and C view. The replay constructs stable, independent control resources. It records a snapshot of the four slots and flags. The cached case prepares this once during configuration. The fresh variant repeats the resource checks during encoding.
2. [Each candidate group](replay/src/matrix_admit.metal) checks the snapshot, active dimensions, original and expanded grid, first slice, extents, extra right-hand padding on N=3 and disjoint active ranges. The input parameters remain GPU-visible. The fixture uses byte lengths and exact same-base A/C, with separate B. The broader shader graph, live descriptor stability and valid backing preconditions are external to the GPU check.
3. One lane in group zero writes the original grid for refusal or a zero-X grid for success. On a refusal all candidate groups return. [After the fence](replay/src/matrix_route_launch.inc) the original FP16 dispatch consumes the decision indirectly. This costs one extra dispatch, route storage, snapshot binding and fences. No CPU readback drives selection.
4. [After completion](replay/src/matrix_admit.inc) verify the chosen dimensions, reason, untouched inputs, guards and resulting C. Timing uses the same ordered dispatch counts and C reset. Cached proof setup, pipeline creation, route allocation and completion checks are outside the timed section. Every measured dispatch sequence has its output checked.

**Limits.** This is an offline admission study on the replay objects. It requires the views, parameters during execution, heap and type metadata to remain stable across all candidate groups. A host resource rejection fails the experiment. Only the GPU-side refusal path falls back here. Changes of allocation identity, recycled descriptors, unexpected heap aliases and argument generations in the runtime still need a lifetime policy. The fixture does not justify reusing a proof across arbitrary game submissions. The GPU predicate narrows an already accepted plan. It does not by itself recognize or verify a shader.

## Measurements

**Verified.** [Integer](replay/raw/matrix-hardware/guardI/decisions.csv) and [float](replay/raw/matrix-hardware/guardF/decisions.csv) runs include full acceptance, forced refusal and one refusal every three dispatches. Tests perturb private checks of the descriptor, format, shape, range or overlap. The baseline receives valid, unchanged resources. All output arrays match FP16. The isolated variant with only a decision fence saves little. The surrounding fences remain in the guarded comparisons.

**Verified separately.** [A GPU blit](replay/scripts/matrix_late.py) changes the real K to 64 or 16 after host snapshot on odd calls. No test bits are set. For each of six guarded versions, 42/81 take the candidate, 39/81 run the original pipeline. [312 of 648 arrays](replay/raw/matrix-hardware/lateK/late.csv) changed versus unchanged K. All 648 match the simultaneous FP16 result. Use late.csv for effective K, the standard runner records nominal dimensions. Exclude this blit experiment from timing conclusions.

**Preliminary.** GPU µs per modeled sequence. [32 balanced trials, integer views](replay/raw/matrix-hardware/guardI/medians.csv) and [32 complemented trials, float views](replay/raw/matrix-hardware/guardF/medians.csv). The table shows the former. All groups retain the same external dependency schedule.

| Arm | f842 ×15 | e457 ×33 | 0709 ×33 |
|---|---:|---:|---:|
| FP16 | 273.4 | 562.0 | 314.1 |
| Typed SG, prevalidated | 169.4 | 193.7 | 174.5 |
| Typed SG with cached guard | 219.9 | 280.8 | 260.3 |
| Typed shuffles with cached guard | 215.0 | 280.0 | 258.0 |
| Raw SG with cached guard | 153.4 | 199.2 | 203.5 |
| Raw masked MPP with cached guard | 216.7 | 244.2 | 252.4 |
| Typed masked MPP with cached guard | 314.1 | 398.8 | 338.1 |
| Typed SG, all refused | 333.3 | 671.1 | 451.6 |
| Typed SG, one third refused | 259.8 | 408.7 | 326.7 |

CPU encoding for FP16 took 7.8/16.3/16.0 µs. A cached proof and indirect SG fallback took 11.5/23.0/22.7. Repeating the backing checks on every call took 93.7/203.9/206.2. CPU and GPU times overlap and should not be added. Historical captures contain no reliable denominator for these guard decisions.

Run `bash replay/scripts/matrix_admit.sh audit` from `research/`. For fresh `run` outputs first complete the grid pack. It uses the retained panel.m and the local headers checked in [source identities](replay/raw/matrix-hardware/adm1/sources.csv). [Audit log](replay/raw/matrix-hardware/admit-audit.log).

## Tagged descriptor experiment

**Source.** [WinMac's mirror](../crates/winmac-gpu/src/native_metal.rs#L3106) uses [texel::entry](../crates/winmac-metal-proto/src/texel.rs#L170) for typed buffers. The byte count is in bits 0–31, the leading element count in 32–39, and bit 63 marks a typed buffer. [The separate flags](../crates/winmac-shader/src/emit/shader.rs#L72) also encode a gap at bit 22. The three retained FP16 implementations have `typed_gap: false`. The inherited admission check compares the whole metadata word with the view width in bytes. That explains its refusal even with correct aligned backing. The initial panel is useful for cost isolation only.

**Verified.** [Call the Rust encoder directly](replay/src/matrix_texel.rs) on 120 combinations, then [import the actual words](replay/scripts/matrix_descriptors.py) in a separate replay. Use root slot 39 and start A/C and B views at 64 and 128 bytes. Adjust parameter offsets to preserve actual tensor values. The host requires a typed entry, no gap or reserved bits, matching full view geometry and flags, physical backing and lifetime. The GPU still compares the full snapshot, then uses only the low 32 bits to bound each range. Constant descriptors retain their byte count. No runtime change.

* In each cohort the previous check rejected all 81 aligned bindings, the updated one accepted all of them, and all 648 host negative controls were refused. These include a consistent folded slot, a short extent and malformed tag, flags or handle. [Individual checks](replay/src/matrix_descriptor_checks.inc) · [Reasons](replay/raw/matrix-hardware/taggedI/descriptors.csv).
* [Late GPU rebinding](replay/scripts/matrix_rebind.py) separately kept two valid views resident, changing actual heap and stride words after snapshot via blit. Each candidate admitted 27 of 81 calls and used indirect FP16 for 54. Switching format with matching flags retained all output words. Shifting B changed all 216 affected arrays. [All 648 arrays](replay/raw/matrix-hardware/rebind/binding.csv) agreed with the live FP16 comparator. The descriptors are stable while the dispatch runs.
* [Cached proof sweep](replay/scripts/matrix_acceptance.py) prepares valid current and superseded records for every call before timing. In each cohort 32 balanced trials per variant and six fractions including all hit and all miss. Integer views and float views use complementary assignment and order. All 5,184 output arrays agree with the earlier reference after offset compensation. No blits in the measured sequences.

**Preliminary.** GPU µs with the corrected snapshots, one original dispatch per call as indirect fallback. [Integer sequences](replay/raw/matrix-hardware/taggedI/medians.csv) · [Float check](replay/raw/matrix-hardware/taggedF/medians.csv). The last column gives the **first measured accepted counts** with a lower median than FP16 in both [integer](replay/raw/matrix-hardware/acceptI/accept.csv) and [float](replay/raw/matrix-hardware/acceptF/accept.csv) sweeps. These are coarse sensitivity tests. Rejected calls pay for the candidate and the fallback.

| Method | f842 ×15 | e457 ×33 | 0709 ×33 | Accepted counts in that order |
|---|---:|---:|---:|---|
| Optimized FP16 | 272.9 | 564.3 | 314.9 | — |
| Typed SG, shared reads | 207.4 | 277.4 | 254.7 | 9, 13, 26 |
| Typed shuffles, shared reads | 204.5 | 281.4 | 256.2 | 9, 13, 26 |
| Raw SG | 155.7 | 209.9 | 211.0 | 6, 7, 20 |
| Raw masked MPP | 219.3 | 255.9 | 260.3 | 9, 13, 26 |
| Typed masked MPP | 314.5 | 395.4 | 338.1 | never, 13, never |

Cached typed SG CPU encoding took 10.9/22.2/20.6 µs versus 7.3/14.5/14.3 for FP16. A fresh check with the earlier SG kernel took 96.6/206.6/205.1. The sweep models a stale but otherwise valid cached resource, not all possible fallback causes. The actual rate and descriptor lifetimes remain unknown. Reproduce via `bash replay/scripts/matrix_descriptors.sh audit` after the components and admission packs, or use `run` with the same local Rust sources, Apple compiler and Metal device. [Audit output](replay/raw/matrix-hardware/descriptors-audit.log).
