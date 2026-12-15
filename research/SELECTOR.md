# Sampling fields on the M5 Pro

**Verified on G17S.** The [local field reader](agx/scripts/selector_fields.py) separates direct sampler and texture arguments at a known filtered 2D operation. Its inputs include a position from the compute object and evidence for the binding mode. It does not advance a program counter. Keep it separate from the [image store](IMAGE.md) and [buffer read](RESOURCE-BASE.md) rules. This experiment measures semantics only.

## What moves with each operand

Offsets in the following table are relative to the selected byte window. `p` is the position in the tuple for internal resource 48, obtained through [field 4 of the compute metadata](agx/scripts/base_parse.py). Ranks start at zero after sorting the live bindings. Unused arguments do not take positions in the tested cases.

| Value | Tested rule | Independent evidence |
|---|---|---|
| Form | `b[1] - 2*p` is 0 for sample at level zero, 1 for compare, 2 for gather, given the tested signatures and source context | [Move p from 2 to 4 and 6](agx/raw/selector/position.csv) with an extra texture-buffer read or write. 720 sites across 45 programs. [192 isolated substitutions](agx/raw/selector/position-edits.csv) at the two extra positions |
| Sampler rank | `b[5] & 15` | [576 individual bits](agx/raw/selector/bits.csv) across 16 positions, 3 operations and 3 ways of passing textures, plus [32 half-result sites](agx/raw/selector/narrow.csv) |
| Texture rank below 16 | `((b[6] >> 3) & 1) + ((b[5] >> 3) & 14)` | [128 one-bit edits](agx/raw/selector/texbits.csv) on samples and gathers |
| Add for the tested long direct sample form | `(b[8] << 1) & 112` | [384 one-bit edits](agx/raw/selector/high-bits.csv) on all 128 positions. In the short compare case the next operation may already start at +8 |
| Binding set | Follow root field 0 of `__GPU_LD_MD` to its compute table. Read low 16 bits at field 13 for samplers and fields 9 and 10 as two 64-bit masks for textures | [Directory reader](agx/scripts/select_layout.py), [36 sampler mask and 36 stats controls](agx/raw/selector/loader-checked.csv), [18 more after the field moved](agx/raw/selector/moved.csv), [20 texture changes](agx/raw/selector/texmask.csv) |

The number in byte 1 changes alongside the resource vector. Unfiltered reads and other forms can share some of these values. Treat `2*p` as a predictive association. Only the rank fields and the loader mask effects have isolated intervention evidence. The [45 position controls](agx/scripts/select_position.py) put the internal resources 42, 43, 46 and 48 at the same positions as in the [lighting study](SLOTS.md). This reproduces 0c/0d. Early exits, compiler math mode, group shape and lane-dependent texture loads alone did not.

**Verified.** Every intervention above copied bytes from a controlled compiler sibling with the same allocated live resources or a directly matched binding-mask control. Each used a strict hit in a fresh process and checked the entire allocation. Swapping stats left outputs unchanged. Transferring only the two-byte sampler mask at +152, or at +168 with a declared group limit, redirected selection. Moving the directory offset from field 9 to field 10 selected images 64 positions higher. These observations explain why a change of host binding numbers can leave the whole program unchanged.

## Tests of the interpretation

The [input generator](agx/scripts/select_sample.py) changes the horizontal coordinate on each call. In two runs each of 16 bound samplers chooses address modes from a different pair of bits. [The oracle](agx/scripts/select_correct.py) distinguishes all 16 choices at every [output position](agx/raw/selector/distinct.csv). For color the host uploads RGBA16Float. For depth it blits Depth32Float and compares to 0.5. The [128-texture host](agx/src/selector_textures.inc) offsets image values in exactly representable steps. A one-row gather near the lower boundary and colliding depth endpoints made the initial controls unsuitable. The corrected fixtures use y=0.25 for gather and depth endpoints above the threshold. A separate square-group control accidentally changed the upload shape. Its retained failure is excluded. The new host asserts a 64×1 upload.

| Frozen before compilation | Complete native mains | Prefixes | Output |
|---|---:|---:|---|
| [Sampler ranks](agx/raw/selector/forecast.csv), [score](agx/raw/selector/score.csv) | 90/90 | 90/90 | All exact, including holes and unused declarations |
| [Joint ranks](agx/raw/selector/joint-plan.csv), [score](agx/raw/selector/joint.csv) | 16/20 | 18/20 | All exact. Repeated textures changed scheduling. All 20 [multisets](agx/raw/selector/rank-pairs.csv) agree, 18 in order |
| [32–128 textures](agx/raw/selector/high-plan.csv), [score](agx/raw/selector/high.csv) | 9/9 | 9/9 | All exact. The forecast uses the locations of the dense sibling. [90 of 675 calls](agx/raw/selector/wide-rank.csv) in the calibration group were out of source order |

**Verified.** At [528 separate execution-tested sites](agx/raw/selector/known.csv) the local reader recovers the expected fields. On the wider [372-program synthetic set](agx/raw/selector/synthetic.csv) all 4,588 operation and rank tuples match by multiset. The pinned [agx-re](https://github.com/ADevWithAnIdea/agx-re) reader returns `m5_tex` at 49 of those positions, including every one of the 45 singleton cases. The public descriptor requires a much narrower byte pattern. Its seven-bit sampler label would also take three bits that affect texture selection here. Do not extrapolate this compute result to fragment programs. The [86 paired targets](agx/raw/selector/cross-text.csv) give identical whole text on G17g and G17S with `metal-nt` and on the M5 Pro runtime. G17g hardware was not tested.

## Transfer and limits

* **Verified association.** In the [770 MSC programs](agx/raw/selector/roles.csv), all 505 entries with sampling, comparison or gather calls use resource 47. Of 265 others, 227 use 48 and 38 use neither. The 227 include 45 with writes and no reads in the tested classes. No original has an explicit sampler mask. Treating every internal 48 as a direct sampler argument would be wrong.
* **Preliminary.** [241 known lighting sites](air/raw/slots/lighting-sites.csv) in privately rebound shaders match the direct field model. No native edits to game shaders. On original table programs the sampler operand is different. [A deliberately separate signature screen](agx/raw/selector/corpus.csv) matches AIR call totals in only 205/505 and the stricter operation counts in 103/505. Lowering changes, other sample forms and recognition errors all remain possible. No performance inference from these counts.
* **Verified ABI limit.** Requesting `supportIndirectCommandBuffers` at archive creation failed with AGXMetalG17X code 3 on all three direct sampler cases. Table and constant counterparts and all ordinary controls passed [strict reload and regular dispatch](agx/raw/selector/icb.csv). The test did not execute an indirect command buffer. **Source analysis.** The [bridge](../tools/macos/metal-bridge.sh) uses `dispatchThreadgroupsWithIndirectBuffer`, a separate path. The result is a portability constraint on the prototype.

## Reproduce

From `research/` run `bash agx/scripts/selector_audit.sh` to verify [saved data](agx/raw/selector/audit.log). Append `run` on a clean experiment tree after the [sampler prerequisites](SAMPLERS.md), [770-library census](CORPUS.md) and [lighting controls](SLOTS.md). The [script](agx/scripts/selector_audit.sh) freezes plans before new compilations, reuses the earlier synthetic host builder and invokes the offline target comparison. All per-process inputs, outputs and digests stay in [raw/selector](agx/raw/selector/), generated hosts, shaders, IR, objects and archives in [artifacts/selector](agx/artifacts/selector/). Negative pilots are retained locally and excluded from the clean run.

**Independent transfer.** The [direct graph permutations](LIGHT-AIR.md#direct-sampler-arguments) confirm the 241 expected sites on a second route. They also show two false positives from scanning at every even offset.
