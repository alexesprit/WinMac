# Guarded format decisions in complete Gather programs

[Compiler study](SIGN-KEY.md) · [Full-grid host](air/scripts/place_grid.py) · [Bindings](msc/src/view_gather.cpp) · [Runs](msc/raw/view/gather/) · [Saved local artifacts](msc/artifacts/view/gather/)

## Transfer to a second family

**Verified.** Reuse the existing [seven-program study](FAMILY.md) and its exact Metal host for intact kernels, 8 × 4 × 1 lanes per group. The fixture creates an R32Uint class list at expression `root[5] + 32` and, for three programs, an RGBA32Uint view at `root[4] + 160`. Both offsets are bytes before dividing by 32. Check the constructed descriptor layout, view words and admitted CPU walks. Even fixtures with a word set for the unbound slot omit it from the key. See [snapshots](msc/raw/view/gather/snapshots.csv).

The unchanged [early matcher](msc/src/study_views.rs) removes 13 float arms in each seven-program set. [SSA and DXIL](msc/raw/view/gather/emit.csv), [typed calls](msc/raw/view/gather/ir.csv) and [14 strict PSOs](msc/raw/view/gather/native.csv) agree. All kernels use SIMD width 32 and zero static threadgroup bytes. One MSC main grew 170 bytes. The others shrank by 142–402.

**Verified on M5 Pro.** [Six builds](msc/scripts/sign_gather.py) interleave two copies of the same original library with the changed library per backend. Include all seven programs plus mask-one cases on the three with a second view. These latter CPU walks report 150,436 additional reads each. Each 1,024-group set has 3,570 output columns and 242,760 voxels in each of two volumes. One warmup and twelve rotated trials per build, then reverse the order in a new invocation. All 1,200 saved surfaces match the earlier stock GPU reference byte for byte, including the unchanged controls. Each runtime archive matches the expected main, preamble, metadata and relocation records. CPU ownership and bounds were checked separately. Previously observed [host exp2 differences](EXP.md) still preclude using host bits as the exact reference.

**Preliminary.** Compare the changed arm to the geometric mean of the two reference times in each trial and take the median per order. Across 20 orders, changes were −1.56% MSC and +0.36% direct. Median absolute changes between identical references were 3.78% and 2.05%. Just 4/10 cases improved in both orders on each route. [Command and stage timestamps](msc/raw/view/gather/pairs.csv) · [Subgroups](msc/raw/view/gather/summary.csv). This is weak evidence for a default change.

## Which origin matters

**Verified.** A [second isolated build](msc/scripts/sign_choose.py) limits the [selection](msc/src/view_choose.inc) to a list of root expressions. The dispatch key only needs to cover those expressions. All 30 [emission controls](msc/raw/view/gather/selected.csv) passed. Selecting everything recovers the initial optimized outputs. Changes to an included sign, a repeated expression, an unknown origin or an empty selection yield stock code. Changing an excluded sign reproduces the partial variant. The deliberately changed snapshots never reached Metal.

The three programs with a second view allow four choices. The two new choices keep one or two float loads, respectively. All [12 partial libraries](msc/raw/view/gather/selected-native.csv) pass strict reload. Compare ten rotated builds, including two stock copies per backend, for ten measured trials after warmup. Each command uses eight independent grids. Reverse order as before. The host checked equality across the eight sets, writing one copy. All 1,200 additional saved surfaces match the old reference.

**Preliminary.** [Longer trials](msc/raw/view/gather/selected-summary.csv) for the three programs and two masks give the following medians over 12 orders.

| Backend | List only | RGBA only | Both | Both faster in both orders | Absolute duplicate change |
|---|---:|---:|---:|---:|---:|
| MSC | −3.26% | −5.24% | −6.09% | 2/6 | 2.06% |
| Direct | −3.31% | +0.08% | +1.16% | 2/6 | 2.66% |

**Negative.** The full direct change on 87df cost 5.50–14.34% across four longer orders after costing 6.53–15.73% in the original four. All four longer orders also favored leaving the list dynamic over adding its specialization to the RGBA edit. On bc6c the direct result with an active mask changed sign once. Identical copies sometimes differed by nearly 20%. Avoid unconditional selection or generalizing from the apparent bc6c gain. These fixtures do not represent a measured live distribution.

## Resource attribution

**Verified.** [A scan of 40 matched modules](msc/raw/view/gather/metadata.csv) checks the complete pointer read at byte 32 of the bound root. The [first attempt](msc/raw/view/gather/metadata.log) failed on a float pointer. The [corrected check](msc/scripts/sign_metadata.py) accepts that pointee or i8 and verifies the typed load. The pointer is present once per original and partial module and absent in every fully specialized one. Only the direct originals and partial variants have a [type 5 record](UNIFORM.md) for two words starting at word eight of Metal binding 2. No MSC build has it, including those still reading the table.

In these 40 archives the observed metadata field `f1` equals the sum of the starting index and count in a type 6 record. It drops by four only for complete selection, even on MSC. This is consistent with a shift in placement. **Unverified.** These records do not explain the opposite timing effects or identify physical addresses after linking.

## Reproduce

After the [original compiler checks](SIGN-KEY.md#reproduce) and [full grids](PLACEMENT.md), run `bash msc/scripts/sign_gather_audit.sh audit` from `research/`. The [audit](msc/raw/view/gather/audit.log) rechecks the host, hashes, command streams, results and summaries. To reproduce on a clean private output set, use `run` with native Metal access. For a short audit use `python3 msc/scripts/sign_gather.py audit device 776d` or `python3 msc/scripts/sign_choose.py audit device 87df`. Preserve the earlier local inputs and records.
