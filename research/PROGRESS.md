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

### 2026-12-14 22:42:06 · replay · Real shader controls pass PR58/68/71
bash research/replay/scripts/convert.sh reused PR converter with explicit extra length for locally reconstructed input. python3 research/replay/scripts/build.py. From research run python3 replay/scripts/run.py smoke current current-typed 10 layout-64-128-128 wide-64-520-128 and hairIdentity A-hair A-hair-typed 20 center multi. See replay/raw/{smoke,hairIdentity,identity.txt,convert.log}.

Next — Compare current with guarded prior RNE and new NaN-select variants. Test Apple standard passes on HairOnly. Recheck after build.

### 2026-12-14 22:43:04 · air · Apple CSE pipeline largely neutral
air/scripts/py air/scripts/passes.py replay/artifacts/{A-hair,A-hair-cse} "function(early-cse,instcombine,simplifycfg,gvn,dce)" and same for current. python3 replay/scripts/run.py hairCse A-hair A-hair-cse 120 full center scattered multi and matCse current current-cse 40 layout-64-128-128 wide-64-520-128. See replay/raw/cse.txt.

Next — Run completed fork on synthetic direct kernel, then compare guarded narrowing variants and dependency-aware synchronization.

### 2026-12-14 22:43:40 · direct · Experimental LLVM backend builds and runs
bash research/direct/scripts/build.sh then bash research/direct/scripts/test-llvm.sh. From research, msc/artifacts/run direct/artifacts/{fork0,fork2,c}.metallib. See direct/raw/{fork.tsv,build2.log,llvm.csv,llvm-native.txt} and msc/raw/reverse.csv.

Next — Test compiler-generated metadata on a second path. Then build post-MSC FP16 experiment and measure against prior guarded reference.

### 2026-12-14 22:44:45 · direct · Generic argument-buffer path runs, nested and texture paths limited
bash research/direct/scripts/test-llvm.sh then msc/artifacts/run direct/artifacts/{two,c}.metallib from research. Compared pre-baked, generic _Z13get_global_idj two ptr and one ptr-to-heap inputs. Also llc -march=air -filetype=obj replay/artifacts/current-typed.original.bc and xcrun metal-opt -S on extracted bitcode. Logs direct/raw/{two.*,generic.log,readfork,llvm-native.txt}.

Next — Evaluate narrowing and wave transformations with strict PR replay. Do not assume fork resource ABI is drop-in.

### 2026-12-14 22:45:18 · replay · NaN-only sign reconstruction promising
air/scripts/py air/scripts/narrow.py replay/artifacts/current guard select unsafe. From research run python3 replay/scripts/run.py rne current current-guard 90 layout-64-128-128 wide-64-520-128 wide-64-1536-128, then label select current-guard current-select and diagnostic current-guard current-unsafe (60, first two). Manifests in replay/raw. 208 integer RNE sites.

Next — Reverse order, stress bit patterns including signed zero and NaN via direct AIR. Check lowering for arithmetic sign and NaN behavior before proposing.

### 2026-12-14 22:46:01 · replay · Sign-select speedup survives reversal
python3 replay/scripts/run.py reverse current-select current-guard 100 wide-64-1536-128 wide-64-520-128 layout-64-128-128 layout-128-256-64 layout-8-32-8 wide-80-264-72 (from research). See reverse.log and reverse/.

Next — Check adversarial half encodings and CPU rounding boundaries. Avoid claiming NaN safety until tested.

### 2026-12-14 22:46:36 · replay · Special values in MatMul compared
bash research/replay/scripts/stress.sh. Five PR58 binary plist fixtures. All 65536 initial half encodings, patterned multiply/add, random and signed zero. Each layout 256×8×256. replay/raw/edge-*.

Next — Use direct AIR to observe raw integer results at every half rounding midpoint, signaling and quiet NaNs and random words.

### 2026-12-14 22:46:57 · air · Raw conversion disproves unchecked narrowing
From research run air/scripts/py air/scripts/round.py then ROUND_TEST=1 msc/artifacts/run air/artifacts/{guard,select,unsafe,uno}.metallib. air/raw/edge.{log,csv}. Inputs include all widened half encodings, midpoint ± one float ULP, both signs, NaN mantissas, LCG words. CPU _Float16 plus explicit NaN policy.

Next — Compare fcmp uno selection on MatMul. Continue with AGX differential testing.

### 2026-12-14 22:47:21 · air · Unordered compare inconclusive
air/scripts/py air/scripts/narrow.py replay/artifacts/current uno then python3 replay/scripts/run.py uno current-select current-uno 85 wide-64-520-128 layout-64-128-128 wide-80-264-72 layout-edge-random. replay/raw/uno.log.

Next — Switch to AGX differential corpus. Later inspect Resolve/Gather from stock bench-logs/rt-profile-stock-20261214-125816. Continue isolating wave barriers.

### 2026-12-14 22:48:25 · agx · 103 controlled kernels CPU-checked
python3 research/agx/scripts/build.py and python3 research/agx/scripts/corpus.py (logs agx/raw/corpus.*), followed by deltas.py. Reuses feasibility probe and archive extractor with safe math and deterministic inputs. Generated source, archives, output, objects and main bodies under agx/artifacts/corpus.

Next — Replay compiler-derived substitutions in separate processes and cross-check decoder false positives.

### 2026-12-14 22:49:04 · agx · 66 compiler-derived archive substitutions executed
python3 research/agx/scripts/swap.py after corpus. See agx/raw/swaps.log and agx/artifacts/corpus/*-as-*.out. Only equal-length bodies and localized compiler-produced differences, original MSL, strict archive hit in fresh process, 64 checked results plus canaries.

Next — Check constrained region recognizer against held-out kernels and instrument synchronization. Preserve negative results and avoid full-disassembly claims.

### 2026-12-14 22:50:14 · agx · Region recognizer checks 115 kernels and prior controls
python3 research/agx/scripts/corpus.py steps{1,2,4,8} {lane,mask}{5,9,19,30}, test.py and tools.py. See agx/raw/{heldout.log,regions.log,rsum.*}. regions.py scans even offsets without claiming total coverage.

Next — Try private per-site scratch and selectively remove the post-read barrier when storage lifetime and other threadgroup effects permit. Verify with strict archives. Keep synchronization experiment local.
