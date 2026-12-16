# Dispatch safety and fallback costs

[Fast and reference kernels](MATRIX-GRID.md) · [Recognition requirements](MATRIX-MATCH.md) · [Earlier guard](GUARDED.md) · [Reproduction driver](replay/scripts/matrix_admit.sh)

**Decision.** Selection and typed access materially change the result. In the dockside model an expanded-grid SG path retains a benefit with a cached validation record. The same schedule using shuffles matches it. Guarded typed MPP loses to FP16 for two of three sequences. A fresh host proof per call is expensive. None of these tests establishes the actual admission rate.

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
