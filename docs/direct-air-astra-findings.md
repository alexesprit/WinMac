# Astra findings for the Direct AIR PoC

The review compares `direct-air-poc@77a9eed` with Astra’s completed
`research@1f107e2` and `research-testing@4e93c1d` snapshots. The native
diagnostics section also records the subsequent committed `ce33704` result.
Astra paths below are relative to its `research/` directory. Timings are
synthetic GPU results unless identified as attribution from the gameplay
capture. Source-hash matches and exact rooted-DXIL matches are counted
separately.

The [follow-up implementation and checks](direct-air-astra-study.md) cover the
six shortlisted items in the offline PoC.

## Direct AIR coverage and validation

1. **Fix Lighting’s local thread coordinates first.** The Lighting selector
   accepts scalar `%tid` and `%simd`, while the inherited `threadIdInGroup`
   lowering reads an undefined vector `%lane`. The RT selector has a
   starting point for decomposing the linear ID. Verify X, Y, and Z for both
   supported Lighting shapes, `4×8×1` and `8×8×1`. This removes the first
   observed LLVM failure on 69 original containers and 46 packed variants.
   The originals account for 1,418.8 ms of attributed capture compute time.
   Each recovered compile still needs pipeline, ABI, and execution checks.
   The Astra selector sources differ from the PoC’s only in local path
   imports, so this would be a new PoC fix. [Shader-pack census](direct-air-shader-pack-census.md)
2. **Add the LLVM 23 writer as an offline comparison path.** Astra `dc44908`
   fixes nested address-space-2 pointer typing, typed texture and GEP
   serialization, and 2D/3D query declaration collisions. It verified and
   strictly loaded 262 retained libraries, compiled five freshly rendered SSA
   exports, and checked 73,728 texture-query words and 1,024 guards. Use the
   explicit synchronization adapter to preserve source barrier sequences.
   The fork’s automatic pass added 16 barriers to the tested MatMul and 55
   to HairOnly. Mixed-width heaps are refused, and the selector still governs
   stage and operation coverage. Retain the existing writer as the comparison
   control. Astra sources include `LLVM-WRITER.md`,
   `direct/scripts/writer_{build,source,sync}.py`, and
   `direct/src/llvmstudy/{unified,slots,targets,sync}.inc`.
3. **Extend native artifact comparison with binding-aware diagnostics.**
   Astra `1fb0948` identifies constant-buffer binding and word-base fields.
   Metadata-only edits changed output in 25 binding substitutions and 15
   word-base substitutions with identical archived GPU text. Bring over the
   field recognizers and output-changing controls from `UNIFORM.md` and
   `agx/scripts/{mem_bind,mem_fields,mem_rt}.py`. The follow-up `ce33704`
   validates a bounded G17S indexed-read recognizer against donor archives
   and matches 258 of 258 held-out grouping predictions. Its
   `DEVICE-READS.md` and `agx/scripts/device_window.py` provide diagnostics
   for known instruction forms. These results leave dynamic transactions,
   post-link code, and general instruction decoding unmeasured.

Primary Shade is the narrower next coverage target after Lighting. It has
an exact graph and hits the RT selector’s 128-word shared-memory gate.
Its sampling and wave semantics still need full-shader evidence.
IrradianceCache Shade needs multi-SIMD participation, barriers, and raw
LDS atomics. Primary GatherVBuffer WithFar needs the live replacement’s
exact graph and view ABI. [Workload priorities](direct-air-shader-pack-census.md#coverage-priorities)

## Shared compiler candidates

| Candidate | Research result | PoC integration requirement |
|---|---|---|
| Read-only typed UAV to SRV specialization (`158a099`, `READERS.md`, `msc/src/readers.inc`, `replay/src/shape_guard.h`) | 432 paired and 189 guarded GPU comparisons matched stock. Synthetic dispatch time fell by roughly 6–33% across the measured MatMul shapes. The census found 13 changed source shaders. | Prove known descriptor origins and read-only use. At selection time check valid, immutable, disjoint resources with compatible SRV views. Give the variant a separate pipeline identity and keep fallback when the guard fails. Regenerate from effective capture options and verify on both backends. |
| Narrow device-memory scope at proven barrier sites (`4d68256`, `SYNC.md`, `msc/src/study_scope.rs`, `replay/src/disjoint.h`) | Three of 770 tested source shaders changed, all within the typed-reader cohort. Synthetic MatMul moved from 189.50 to 182.13 µs with the workgroup rendezvous retained. | Reuse the binding guard, prove per-site effects and reachability, and check the corresponding mode on the Direct AIR path. The disabled Astra artifacts differ from the captured rooted DXIL for all three. |
| Two-way MatMul unroll metadata (`ea63b85`, `DXIL-LOOPS.md`, `msc/src/study_tile.rs`, `msc/scripts/loop_dxil.py`) | One final output changed in 770. The effect after the existing LDS proof was roughly 1–1.5% on the synthetic fixture. The smaller 8×8 cases with inner synchronization were outside the selector. | Carry the same narrowly qualified hint through both serializers and verify each backedge’s metadata. Keep this as an opt-in diagnostic. |

The 13 typed-reader source IDs match the gameplay capture by shader hash,
representing 704,409 direct calls and 2,687.4 ms. Comparing Astra’s disabled
references against the actual captured rooted DXIL leaves five exact
matches representing 309,043 calls and 381.6 ms. All five are outside the
471-entry Direct AIR manifest. The three scope candidates represent
198,450 direct calls and 1,489.2 ms at source-hash level. These weights
describe captured shader use and give no in-game speedup estimate.

The join uses `different == 1` from Astra’s
`msc/raw/{reader-census,scope-census}.csv`, matched to `workload_compute[].shader`
in the [pack census summary](direct-air-shader-pack-census.md#reproduce-and-resume).
Exact matches compare the SHA-256 of disabled artifacts in
`msc/artifacts/{reader-panel,scope-panel}/` against `rooted_dxil`.

## Lower-priority experiments

- **AIR descriptor heap address space.** The repeated synthetic Gather
  gains did not carry over reliably. With four active classes, the intact
  Direct AIR retagging case regressed by 15.89% and 20.93% when the pipeline
  banks were swapped. One-class gains failed the identical-program control.
  Preserve the constant table for the current configurations. Astra
  `1f107e2`, `INDIRECT-PLACEMENT.md`.
- **High-half read spelling, Apple loop reduction, and invariant row loads.**
  High-half rewriting gave about 1% on two MSC Resolve programs and lost
  time on Direct AIR. The broader loop-reduction panels generally moved by
  less than half a percent. The invariant row-load experiment measured a
  0.277% median reduction near its same-body controls while imposing tighter
  resource assumptions. Astra `7cd860a`, `39ece69`, and `09b6255` in
  `UPPER.md` and `LOOP-PANEL.md`.
- **Implicit MatMul barrier phases.** The AIR-only phase ablation verified
  both retained 8×8 programs and had shape-dependent timing. The research
  `phase.rs` records diagnostics. The finite-domain LDS bounds proof already
  ships in the PoC. Astra `bf9f6e9`, `LDS.md`.
- **Gather scheduling.** Classification-list reordering, deferred volume
  writes, split dispatches, and adaptive traversal are separate workload
  experiments with their own binding, storage, and scheduling contracts.

The six shared benchmark passes, standalone RNE, checked local and nested
traversal, and offline coefficient-prefix specialization are already in
this worktree. The candidate list is limited to additions beyond those
implementations. [Compiler profiles](direct-air-compiler-experiment.md) ·
[Coefficient-prefix study](direct-air-prefix-pressure.md)
