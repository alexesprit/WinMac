# Research log (UTC)

### 2026-12-14 22:32:13 · inventory · Local resources found
git worktree list and ls /tmp located m5-study-*, hair71-isolate, replay71-results, winmac-apple10-experiments and winmac-offline-research. Base 781f76d.

Next — Check upstream, locate bundle and test Metal access.

### 2026-12-14 22:33:25 · inventory · Prior evidence and PR revisions pinned
Read ~/WinMac/reports/compiler-next/{report,HANDOFF-COMPILER}.md, resolve34/README.md, /tmp/hair71-isolate/README.md, agx/artifacts/study/Report.md. gh api pulls inventory in replay/raw/prs.tsv. Copied feasibility bundle from Orca scratch 74f7536ccecd63710839a77a4b51f528/m5-agx. Tool paths in study/analyze.py and /tmp/m5-*.

Next — Test reconstructed MSC AIR using the earlier synthetic WinMac uint probe and independent CPU oracle.

### 2026-12-14 22:35:38 · air · MSC typed round trip executed
bash research/air/scripts/start.sh. Reassemble with llvmlite 0.43.0 and fix wrapper, section sizes, hash, reflection offset and UUID. Halve the high-word FMA multiplier in four channels. Inspect air/raw/{first.*,modern.*,native.txt}. Modern mode uses llvm-as 23.1.7.

Next — Check native constant vs main program. Extend to generic transformations and direct fork build.

### 2026-12-14 22:35:45 · air · Identity preserves native body
cmp -l research/air/artifacts/{typed,scale}.metallib.archive.bin and agx/scripts/extract. No text relocations reported.

Next — Begin pinned fork compatibility test. Later use typed AIR to test MatMul and HairOnly.

### 2026-12-14 22:37:58 · direct · GFX10 SSA to executable AIR without MSC
bash research/direct/scripts/run.sh after air/scripts/start.sh. Rust uses winmac_shader::range::build on four synthesized v_cvt_f32_u32 words and s_endpgm. See direct/raw/rust.log and direct/artifacts/{body,c}.ll. Python writes fresh single-entry MTLB.

Next — Summarize A/B/C/D and build upstream fork independently.

### 2026-12-14 22:38:09 · msc · Four paths match, streaming timings noisy
research/direct/scripts/run.sh. msc/raw/four.csv contains 14 rotating trials per variant, 16 dispatches per trial, first two excluded for summary. A cached synthetic WinMac DXIL + MSC, B fold identical-source LShr/And/SiToFP/FMA to UIToFP, C direct, D safe MSL. Same 24-byte descriptors and dispatch. C/D use fixed slots, A/B still read root constants.

Next — Locate matching MatMul shader or rebuild from local CDXIL. Run actual HairOnly through B. Keep fork build isolated.

### 2026-12-14 22:40:44 · replay · MatMul ABI identified, exact VSH2 absent
find under ~/WinMac, /tmp and Orca scratch for 66593-byte VSH2 returned none. cd research/direct && cargo run --offline --target-dir artifacts/cargo --bin matrix -- ~/WinMac/reports/compiler-next/containers/f8425d3c03df62a0.cdxil. Prior scratch 08b545c5672523363ba3e275c86b4828/matrix/build/0-native.dxil.metallib copied as replay/artifacts/matrix.metallib. Previous AIR ablation in matrix/air.py already did generic magnitude RNE.

Next — Instrument isolated replay copy for strict archives and A/B alternation. Fork build resumed after including libc/shared headers. See direct/raw/build2.log.
