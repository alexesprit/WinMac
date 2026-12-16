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

### 2026-12-14 22:51:37 · replay · Colored vote scratch improves initial HairOnly runs
air/scripts/py air/scripts/scratch.py replay/artifacts/A-hair single color unique storage. For each v, python3 replay/scripts/run.py scratch-$v A-hair A-hair-$v 160 center multi full scattered. See replay/raw/partition.log, scratch-native.txt and scratch-*.

Next — Reverse order and test whether NoHair has a matching pattern. Inspect if transformations preserve barriers required by other accesses.

### 2026-12-14 22:52:32 · replay · Reverse HairOnly confirms direction
python3 replay/scripts/run.py scratch-back A-hair-color A-hair 320 scattered full multi center corner edge and scratch-control A-hair-storage A-hair-color 200 center multi full scattered. See replay/raw/scratch-*. NoHair typed control has zero @lockstep and workgroup barrier calls.

Next — Switch to Resolve/Gather. Existing rt-study/hot at 174dd03 already disproves dead OR for speed. Evaluate adaptive mask traversal and actual Apple compilation. Original /tmp/rt-stock-profile-20261214-125816/1-A/metal is empty.

### 2026-12-14 22:53:23 · rt · Adaptive traversal works in a synthetic lane-local body
python3 research/rt/scripts/adaptive.py then from research/rt/artifacts run ./bench mask.metal and python3 ../scripts/med.py ../raw/adaptive.csv. Reuses 174dd03 mask study with 3 adaptive variants, 9 distributions × 2 localities × 6 modes × 12 timed rotations. Also rt/scripts/build.py regenerated rooted DXIL from four retained containers.

Next — Build real RT archives and compare DXIL, AIR, AGX; avoid unbound dispatch. Retain raw results and check GPU frequency variation.

### 2026-12-14 22:54:52 · rt · 12 real pipelines compiled with strict hits
bash research/rt/scripts/convert.sh reuses the converter and local DXC. From research run rt/artifacts/archive rt/artifacts/*.metallib (clang -O2 -fobjc-arc -framework Foundation -framework Metal rt/src/archive.m), agx/scripts/extract rt/artifacts/*.archive, python3 msc/scripts/stages.py. See msc/raw/stages.csv, rt/raw/{archives.log,native.txt,passes.log}.

Next — Study archived relocations and specialization with Apple utilities. Extend strongest generic experiments and document reproduction.

### 2026-12-14 22:56:23 · agx · Offline G17g and G17S comparison enabled
Use sibling metal-nt of xcrun -f metal-as with -platform_version macos 26.6 27.0 and -N pipeline.mtlp-json. See agx/scripts/cross.py. agx/raw/nt.txt and assembly.log retain unsuccessful options.

Next — Finish cross.csv and test descriptor/function-constant specialization separately.

### 2026-12-14 22:57:14 · agx · Matched AIR offline G17g vs G17S
python3 research/agx/scripts/cross.py > research/agx/raw/cross.csv. Exact input SHA and main SHA per target. Compare synthetic archive slices, four replay and four RT libraries. Native outputs in agx/artifacts/cross.

Next — Probe Resolve without requiredThreads and verify function-constant keys.

### 2026-12-14 22:57:40 · agx · Specialization strict misses and unresolved Resolve discrepancy
Compile agx/src/constants.m and rt/src/archive.m with xcrun clang -O2 -fobjc-arc -framework Foundation -framework Metal. Run agx/artifacts/constants then constants opposite in separate processes. NO_SHAPE=1 rt/artifacts/archive agx/artifacts/9a6e-unfixed.metallib on duplicate Resolve. See agx/raw/{specialization.log,spec.txt,unfixed.log}.

Next — Build an independent AIR MatMul reference against the PR58 numeric layout and characterize D. Keep it explicitly separate from generic RDNA2 translation.

### 2026-12-14 22:59:10 · direct · Four-way MatMul exact on six fixtures
air/scripts/py direct/scripts/gemm.py and python3 replay/scripts/build.py. STUDY_DIRECT=direct/artifacts/gemm.metallib python3 replay/scripts/run.py four current current-select 72 layout-64-128-128 wide-64-520-128 wide-64-1536-128 layout-128-256-64 layout-8-32-8 wide-80-264-72. See replay/raw/four and direct/raw/gemm.txt.

Next — Isolate ABI cost with direct AIR reading the MSC heap, stress special values and try fork writer for vector GEMM.

### 2026-12-14 23:01:26 · direct · LLVM fork executes vector GEMM and special values pass on typed path
From research, /opt/homebrew/opt/llvm/bin/llvm-as direct/artifacts/gemm.ll -o direct/artifacts/gemm-opaque.bc && direct/artifacts/build/bin/llc -march=air -O2 -filetype=obj direct/artifacts/gemm-opaque.bc -o direct/artifacts/fork-gemm.metallib. STUDY_DIRECT=direct/artifacts/fork-gemm.metallib python3 replay/scripts/run.py forkGemm current-guard current-select 44 wide-64-520-128 layout-8-32-8 wide-64-1536-128. Repeat with gemm.metallib, directEdge current current-select 3 layout-edge-{initial,multiply,add,random,zero}.

Next — Compare direct AIR with heap and root indirection in the same dispatch.

### 2026-12-14 23:02:23 · direct · Segment heap is not the large MatMul cost in the raw-pointer control
From research, air/scripts/py direct/scripts/heap.py. STUDY_DIRECT=direct/artifacts/gemm.metallib python3 replay/scripts/run.py abi heap current-select 80 wide-64-520-128 wide-64-1536-128 layout-128-256-64 layout-8-32-8 wide-80-264-72. The dxil slot now holds independent heap code.

Next — Characterize texture-buffer fences separately through a differential diagnostic on disjoint inputs.

### 2026-12-14 23:02:59 · air · Texture-buffer fence ablation is small after narrowing
python3 air/scripts/fences.py replay/artifacts/current-{select,typed}. python3 replay/scripts/run.py fenceread current-select current-select-read 48 wide-64-520-128 wide-64-1536-128 layout-128-256-64. Also fenceall with -all and fenceOrig typed/-read 36 samples. Only for disjoint replay allocations.

Next — Run the vector kernel via RGBA16Float heap texture views, with and without fences, and separate arithmetic costs.

### 2026-12-14 23:03:42 · direct · Fences dominate vector texture kernel but barely affect translated one
air/scripts/py direct/scripts/views.py. Set STUDY_DIRECT=direct/artifacts/gemm.metallib and run python3 replay/scripts/run.py view heap view 96 wide-64-520-128 wide-64-1536-128 layout-128-256-64 layout-8-32-8 wide-80-264-72 then viewf view viewf. Same descriptor heap. Read RGBA16Float through AIR texture intrinsics.

Next — Separate input and output fences and check location and interactions with loop structure on actual MSC AIR.

### 2026-12-14 23:04:35 · direct · Per-iteration input fences isolate the vector slowdown
air/scripts/py direct/scripts/views.py. With STUDY_DIRECT as for abi, for v in inputs product before run python3 replay/scripts/run.py view-$v view-$v view 72 wide-64-520-128 wide-64-1536-128 layout-128-256-64. Also viewEdge current viewf 2 layout-edge-{initial,multiply,add,random,zero}.

Next — Port the measured NaN sign select to the existing guarded DXIL lowering in a throwaway compiler copy and compare to postprocessing.

### 2026-12-14 23:05:32 · msc · Isolated WinMac DXIL sign-select prototype emits
From research python3 msc/scripts/lowering.py >msc/raw/lowering.log 2>&1. Apply the native RNE option from 5ba47ffb to a disposable 781f76d workspace, change the known-nearest path to select the signed quiet payload only on NaN. All other modes retain fallback.

Next — Compile through PR58 MSC and compare ordinary and special-value matrices to both stock and guarded code.

### 2026-12-14 23:06:36 · msc · Measured DXIL variant retains most of the AIR gain
python3 msc/scripts/convert.py dguard dselect. With STUDY_DIRECT=direct/artifacts/gemm.metallib run python3 replay/scripts/run.py dxsign dguard dselect 72 and the six four cases. dxsignBack dselect dguard 84, dxsignAIR dselect current-select 84 with K1536, K520, K128 and dxsignEdge current dselect 3 with five edges. cargo test --offline --manifest-path msc/artifacts/compiler/Cargo.toml -p winmac-shader --lib f16_host_tests. agx/scripts/extract replay/artifacts/{dguard,dselect}.metallib.archive.

Next — Checkpoint results and add an independent raw-data verifier. Next assess stronger proof of conversion semantics and recurrence cost.

### 2026-12-14 23:07:50 · audit · Independent saved-result audit passes
python3 scripts/verify.py. Inspect replay/raw/summary.csv. Recompute file hashes, whole output equality, medians from samples, guards, CPU comparisons, region logs, target pairs and raw conversion counters.

Next — Publish the reproducibility map and architecture assessment locally. Probe the FP16 correctness boundary with a broader front-end sample.

### 2026-12-14 23:09:14 · architecture · Frontend reuse boundary and upstream comparison
Read prepare_for, range, ir, structure, resource, io, emit_form_with and the DXIL modules plus the pinned AIR target. See ARCHITECTURE.md. Saved recent public pull descriptions in replay/raw/upstream.tsv using gh api repos/sahib453/WinMac/pulls with state all and per_page 100.

Next — Document local data sources and commands. Then improve the controlled frontend comparison.

### 2026-12-14 23:11:18 · inventory · Local decoder and input backups checked
python3 scripts/bootstrap.py and python3 agx/scripts/tools.py. Compare agx/raw/decoder-copy with the original logs. See REPRODUCE.md for per-direction run order.

Next — Write an evidence summary, then improve the front-end and Wave64 experiments.

### 2026-12-14 23:14:08 · report · Performance and ABI comparison recorded
See REPORT.md, ARCHITECTURE.md and REPRODUCE.md. agx/scripts/extract direct/artifacts/fork-gemm.metallib.archive reports 1378 main bytes, vs typed 1412 and handwritten 1368. Locate the verified HairOnly VSH2 by 281473-byte size and PR converter SHA-256.

Next — Generate the PR71 upstream variants from verified input, test scratch in conjunction, inspect actual static TG allocations, and finish AGX and RT sections.

### 2026-12-14 23:15:15 · replay · PR71 source variants and original fingerprint recovered
python3 replay/scripts/pr71.py. python3 msc/scripts/convert.py pr-{uniform,ballot,lighting,multi}. python3 air/scripts/scratch.py replay/artifacts/pr-multi color and other three. See replay/raw/pr71-*.log. The upstream generator is extracted byte-for-byte from 8d32b8d.

Next — Compare each combination with its uncolored version and measure static threadgroup memory from strict archive hits.

### 2026-12-14 23:16:04 · replay · Upstream combinations agree, allocation cost measured
for v in uniform ballot lighting multi run python3 replay/scripts/run.py combo-$v pr-$v pr-$v-color 192 full multi center scattered. xcrun clang -O2 -fobjc-arc -framework Foundation -framework Metal replay/src/stats.m -o replay/artifacts/stats. Run with dimensions and .metallib paths. See replay/raw/{combo.log,threadgroup.csv,matrix-tg.csv}.

Next — Reverse and mix controls against A, record how much survives. Check extra mask fixtures.

### 2026-12-14 23:16:52 · replay · PR71 reversed and combined results complete
python3 replay/scripts/run.py combo-back pr-multi-color pr-multi 236 multi full scattered center corner edge. Also combo-light-back pr-lighting-color pr-lighting 224 and combo-stack A-hair pr-multi-color 220 with multi full center. Byte-compare combo outputs to scratch-back/*/candidate.bin.

Next — Move the scratch proof upstream into the isolated WinMac emitter and check generated DXIL rather than relying on a textual AIR edit.

### 2026-12-14 23:19:40 · msc · Semantic vote tags agree with AIR and respect a storage cap
python3 msc/scripts/vote.py. Use cargo test --offline --manifest-path msc/artifacts/vote/Cargo.toml -p winmac-shader --lib vote_coloring_all_four_site_directed_graphs. Compare nohair-v{0,4} and hair-v{4,8}. See msc/raw/vote3.log and vote-test.log.

Next — Check correctness, timing, native hashes and memory use per budget. Add convergence and shape stress beyond two lights.

### 2026-12-14 23:20:27 · msc · Pre-DXIL vote allocation works on hardware
python3 msc/scripts/convert.py hair-v{1,2,3,4} then for i in 1 2 3 4 run python3 replay/scripts/run.py dx-v$i A-hair hair-v$i 144 full multi center scattered. replay/artifacts/stats 8 8 and agx/scripts/extract on the four .metallib files and .archive sidecars. See replay/raw/dx-{votes.log,tg.csv}, msc/raw/vote-native.txt.

Next — Recheck order and count eligible active workloads to constrain claims of generality.

### 2026-12-14 23:21:04 · msc · Two slots lead the paired HairOnly comparison
python3 replay/scripts/run.py vote-back hair-v2 A-hair 280 scattered multi full center corner edge and vote-cap hair-v4 hair-v2 248 full multi center scattered. See replay/raw/vote-{back,cap}.log.

Next — Census the captured active compute set at the emitted module boundary to find related workloads for the FP16 and scratch experiments.

### 2026-12-14 23:23:16 · msc · Coverage scan in progress, multiple candidate modules detected
python3 msc/scripts/census.py --build started, appending per-shader status in msc/raw/coverage.csv. The scan covers 744 previously active compute containers plus distinct hot RT entries and MatMul. See msc/scripts/recover.py for the second pass.

Next — Wait for the existing coverage process, then run recover.py only on ambiguous cases and measure linked bitcode. Do not launch a duplicate scan.

### 2026-12-14 23:24:59 · agx · Saved translator stages preserve external sampler relocations
python3 agx/scripts/link.py. Baseline log agx/raw/link.csv. Inspect agx/artifacts/link/*/{translate-*,final.gpu} with xcrun otool -rv on the extracted objects. Used -save-temps -j 1 and varied source and SDK. Deployment target 15.0 caused -5 and is skipped on rerun.

Next — Check first scan completion and resolve ambiguous sites. Next test more exact native fields with a separate held-out corpus.

### 2026-12-14 23:27:30 · msc · All 340 multi-emission inputs disambiguated
python3 msc/scripts/recover.py then python3 msc/scripts/count.py. The second pass records each writer output, extracts the returned DXBC/DXIL bitcode payload and requires an exact match with unique counts. python3 msc/scripts/retry.py running for one earlier timeout.

Next — Finish the timeout retry. Compare selected affected Resolve and additional Wave64 libraries through actual MSC and strict archive preparation. Keep these results distinct from executed timings.

### 2026-12-14 23:28:27 · msc · All 770 compute inputs accounted for
python3 msc/scripts/retry.py then python3 msc/scripts/count.py >msc/raw/coverage-summary.txt. A single timeout retried at 150 seconds, identifying the second of two modules. See msc/raw/{joined,matched,retry}.csv.

Next — Build the 11-input panel of both variants including four mixed, positive Resolve and unaffected Gather controls. Compare control hashes, TG use and native effects.

### 2026-12-14 23:30:46 · msc · 28 strict hits beyond original replay pair
python3 msc/scripts/panel.py emit. xcrun clang -O2 -fobjc-arc -framework Foundation -framework Metal msc/src/panel.m -o msc/artifacts/archive-panel and python3 msc/scripts/panel.py run. See msc/raw/{panel.csv,panel-emission.log,panel-build.log}. Fixed group dimensions from DXC NumThreads.

Next — Use a complete synthetic GFX10 buffer program to compare the direct slice against actual WinMac output, and strengthen FP16 validation.

### 2026-12-14 23:33:42 · direct · Full WinMac synthetic probes generated from native programs
python3 direct/scripts/full.py in a private copy of the signed emitter, then python3 msc/scripts/convert.py --synthetic uint logic chain float fma widen rtz rne rne.signed arithmetic arithmetic.signed. See direct/raw/full-{fixtures,msc}.log. Corrected the unsupported synthetic VOP2 opcode using gfx10/opcodes.rs.

Next — Use semantic inputs and tracked descriptors to implement the supported single-block cases. Compare the old and new MSC binaries at the main and output level.

### 2026-12-14 23:36:44 · direct · Full programs reach AIR assembly
python3 direct/scripts/full.py and air/scripts/py direct/scripts/full_air.py. See direct/artifacts/full and direct/raw/full-code.log. Replace the prior hand-specified load/store pattern by tracked table offsets, explicit group index, descriptor root CBV and SSA values.

Next — Check actual GPU outputs with heap slots 5/6 and guards on unused slots. Compare raw NaN, subnormal and integer output words with WinMac.

### 2026-12-14 23:39:29 · direct · Seven full programs matched with descriptors 5 and 6
From research/ run python3 direct/scripts/full_run.py gfx 5 uint and then repeat with logic float fma chain rne widen rtz arithmetic. Compare 1,048,576 output words against WinMac and CPU, perturb descriptor slots, check guards. See direct/raw/gfx/{uint,logic,float,fma,chain,rne,widen,rtz,arithmetic}/ and gfx*.log.

Next — Probe narrowing immediately followed by widening, then test demand for payload bits across packed arithmetic in the replay.

### 2026-12-14 23:40:32 · direct · Narrow then widen and raw-bit counterexamples
Added synthetic round, mixed and split GFX10 programs. From research/ run python3 direct/scripts/full.py, air/scripts/py direct/scripts/full_air.py, python3 msc/scripts/convert.py --synthetic round round.signed mixed mixed.signed split split.signed, python3 direct/scripts/full_run.py exceptional 5 round mixed split. Converter requires outside-sandbox GPU access. Logs direct/raw/full-edges* and exceptional/. Compare CPU RNE with Apple canonical widening, stock WinMac, signed WinMac, guarded direct and unguarded direct.

Next — Save executable checks for the full programs. Move to a per-site observability analysis and run MatMul.

### 2026-12-14 23:41:27 · direct · Audited complete direct programs and negative controls
python3 research/scripts/verify.py re-read all saved output words and timing errors. See ARCHITECTURE.md and REPRODUCE.md in research/.

Next — Switch to AIR. Prove which packed 16-bit slices reach only widening and test against raw references.

### 2026-12-14 23:43:18 · air · Immediate widening removes 170 of 208 repairs
Use air/scripts/py air/scripts/demand.py replay/artifacts/dselect replay/artifacts/immediate immediate. Repeat with direct/artifacts/full/{round,mixed,split}.signed and .immediate. CHECK_VARIANTS=immediate python3 direct/scripts/full_run.py uses 5 round mixed split. STUDY_DIRECT=direct/artifacts/gemm.metallib python3 replay/scripts/run.py immediate dselect immediate 64 [six shapes in manifest]. Run immediateEdge current immediate 3 [five layout-edge cases]. See air/raw/{demand-build,immediate-native}.log, replay/raw/immediate* and direct/raw/uses. Run from research/.

Next — Trace packed, PHI and select uses, test a conservative extension and move to WinMac pre-serialization after the GPU result.

### 2026-12-14 23:44:45 · air · Packed flow preserves all 16 escaping repairs
air/scripts/py air/scripts/demand.py replay/artifacts/dselect replay/artifacts/packed2 packed. Extend proof to disjoint OR, constant masks, 16-bit shifts, PHIs, select and truncation. Initial packed recognized 190, adding a bounded OR zero check finds two more. Repeat for three signed controls, CHECK_VARIANTS=packed2 python3 direct/scripts/full_run.py packedUses 5 round mixed split. Replay manifests packed2, packedEdge and packedCurrent, STUDY_DIRECT=direct/artifacts/gemm.metallib. See air/raw/packed* and direct/raw/packedUses.

Next — Add graph counterexamples and preserve the AIR milestone, then test the equivalent generic tagged Rust pass before DXIL emission.

### 2026-12-14 23:45:33 · air · Demand tests and differential evidence preserved
air/scripts/py air/scripts/demand_test.py, python3 scripts/verify.py from research/. Recorded scripts and command sequence in REPRODUCE.md. Runner now reports per-path bit equality, independent of the intentional bare failure.

Next — Switch to MSC and implement the proof before serialization in an isolated compiler. Check exact DXIL, AIR, archives, raw controls and timings.

### 2026-12-14 23:47:47 · msc · Rust emitter removes the same 192 sites, identical AGX main
From research/ run python3 msc/scripts/demand_build.py, python3 msc/scripts/convert.py demand, same with --synthetic arithmetic.demand rne.demand round.demand mixed.demand split.demand. CHECK_VARIANTS=demand python3 direct/scripts/full_run.py demand 5 round mixed split arithmetic rne. Replay manifests demand, demandEdge and demandRev. See msc/raw/demand-{build,msc,agx}.log and replay/raw/demand*.log.

Next — Count eligible sites in the 217 f16-bearing compute inputs. Separate successful compilation from execution, check returned variants, add randomized semantic tests and hostile NaN contexts.

### 2026-12-14 23:49:05 · msc · Returned-module coverage across the compute set
python3 msc/scripts/demand_census.py --build then python3 msc/scripts/demand_summary.py. Match the exact returned DXIL bitcode after upstream retries, using the prior signed and two-slot experiment as baseline. See msc/raw/demand-{count.csv,count.log,summary.txt}.

Next — Run paired pipeline-only archives for Resolve and active samples. Then validate with hostile conversion and packed arithmetic contexts using full synthetic programs.

### 2026-12-14 23:50:11 · msc · Ten paired archive comparisons across affected and unaffected programs
python3 msc/scripts/demand_panel.py emit then python3 msc/scripts/demand_panel.py run using archive-panel. Compare identical root layout, thread dimensions and two-slot policy. See msc/raw/demand-{panel.csv,panel.log,emitted.log}.

Next — Test raw f32 NaNs and chained packed operations on synthetic input and retain differential failures. Preserve the isolated Rust pass with its caveats.

### 2026-12-14 23:53:03 · msc · Complete 32-bit input sweep for narrow then widen
python3 msc/scripts/widen_scan.py --run, 512 chunks of 8,388,608 raw words in the full GFX10 round program, 115 seconds. Check every word vs CPU IEEE half conversion plus explicit positive canonical f32 NaN, guards on unused descriptors. msc/raw/float-scan.csv and .log. Verify with python3 scripts/verify.py.

Next — Execute the eight synthetic composed cases and inspect constant-masked shift misses. Validate actual contexts where necessary.

### 2026-12-14 23:53:36 · msc · Eight independent composition tests passed
python3 msc/scripts/composition.py build then convert, python3 direct/scripts/full_run.py composed 5 probe_{serial,mac,short,long,pack,escape,feedback,expose}. Full results in direct/raw/composed/ and msc/raw/composed-*.log. Every half in both slots and mixed exceptional inputs for long chains. Stock as differential oracle.

Next — Preserve the tagged result. Test masked constant shifts, identify additional reachable families, and check whether more changes affect GPU time before extending the pass.

### 2026-12-14 23:56:00 · msc · Literal shift-count extension has no measured reach
After demand_census and composition, run python3 msc/scripts/masked.py --build then python3 msc/scripts/convert.py --synthetic probe_pack.masked probe_escape.masked. CHECK_VARIANTS=masked python3 direct/scripts/full_run.py masked 5 probe_pack probe_escape. See msc/raw/masked*.

Next — Switch to AGX. Test operands and conversions with a disjoint differential set, signed data and divergent SIMD masks. Preserve the existing 115 + 66 study unchanged.

### 2026-12-14 23:57:54 · agx · Signed operand corpus and candidate FMA fields
python3 agx/scripts/operands.py from research/. Reuse probe and extractor, add stdin raw float triples, write then strictly reload on an independent dyadic dataset. Four permutations × four signs × two precisions × two live-output sets. agx/raw/fma-corpus.csv and agx/artifacts/operands/.

Next — Predict unseen permutations and repeated-operand templates, validate output changes via single-field compiler-proven swaps. Test if FP16 compact cases select an implicit destination operand.

### 2026-12-14 23:59:04 · agx · First held-out FMA field predictions
python3 agx/scripts/operands.py --held then python3 agx/scripts/fma_fields.py --held. Use two new permutations plus every repeated operand choice where the three sources remain live via outputs. See agx/raw/fma-{predictions.log,held-corpus.csv,held-fields.csv}.

Next — Verify independent fields by strictly loaded archive substitutions. Isolate the FP16 layout shift in the remaining cases.

### 2026-12-14 23:59:49 · agx · 37 field-isolated synthetic substitutions
python3 agx/scripts/field_swaps.py. Require an emitted equal-length body differing only within one hypothesized field and two numerically distinct expected results. Reload with the original source in strict mode. agx/raw/fma-swaps.csv and agx/raw/fma-swaps.log.

Next — Test fused versus separately rounded arithmetic. Locate the multiple possible compact and extended half forms after one, two or three conversions and validate their observability.

### 2026-12-15 00:00:23 · agx · Cancellation discriminates fused behavior
python3 agx/scripts/fused.py strictly reloads all 64 training archives with a generated cancellation triple for each lane and sign pattern. Compare exact fused and separately rounded paths including all guard words. See agx/raw/fused.csv and agx/artifacts/operands/cancel-*.

Next — Finish a context-constrained recognizer that does not need the kernel name and validate variable FP16 fields.

### 2026-12-15 00:01:45 · agx · Variable FP16 regions and 24 more independent field checks
python3 agx/scripts/fpview_test.py --swap. See agx/scripts/fpview.py, agx/raw/fpview{.csv,-swaps.csv,.log}. Consume a restricted set of preparation signatures, then test signatures around 4, 6 or 8 byte variable FP16 regions. Only authored synthetic inputs are candidates for substitution.

Next — Freeze signatures and test on kernels with new addressing. Check integer conversion and execution-mask semantics independently.

### 2026-12-15 00:03:09 · agx · Store displacement separated from FMA context
python3 agx/scripts/fpview_hold.py --run, then --extra, python3 agx/scripts/store_field.py. Keep the first rejected set as agx/raw/fpview-hold.csv. Compare adjusted and untouched extra cases, store-field.csv, fma-{displaced,extra}-corpus.csv.

Next — Test active mask and reduction controls with branch divergence and signed-conversion inputs. Preserve narrow recognizers with exact limitations.

### 2026-12-15 00:04:07 · agx · Unexpected conditional active mask
python3 agx/scripts/divergence.py --run. The first strict CPU comparison failed. Retain agx/raw/mask-first-failure.log and agx/artifacts/first-active with source, output and archive.

Next — Collect all masks and reduction diagnostics, test equivalent explicit predicates and examine AIR for branch simplification.

### 2026-12-15 00:05:07 · agx · Divergence distinguishes ballot from reduction under one-sided control flow
python3 agx/scripts/divergence.py --run keeps 43 cases × three runtime inputs, guards and both cohort predictions in agx/raw/mask-diagnostic.csv. python3 agx/scripts/archive_ir.py d1_active d1_vote d1_sum d1_prefix extracts actual embedded AIR.

Next — Test explicit membership, conditional stores, equivalent reductions, vary branching and compare a real DXIL and MSC path. Avoid blanket assumptions about active-lane semantics.

### 2026-12-15 00:06:35 · agx · Branch shape and explicit masks isolate the divergence effect
python3 agx/scripts/explicit.py --swaps --run. See agx/raw/mask-{swaps,context}.csv. Test explicit membership, conditional store only, additional live reduce in branch or a dynamic loop. Also swap sum to AND/OR/XOR/min/max/exclusive on three predicates and two fixtures.

Next — Switch to MSC. Reproduce with DXC, the same converter, explicit predicates, and inspect WinMac masks. Check where online vs offline AIR compilation diverges.

### 2026-12-15 00:08:17 · msc · DXC branch controls built via the same converter
python3 msc/scripts/waves.py make then convert using tools/macos/dxc-d3dmetal.sh, cs_6_6 -O3, indexed resource heap. See msc/artifacts/waves and msc/raw/wave-{dx,convert}.log. The private converter now compares a regenerated library in a fresh path on rerun.

Next — Run branch and guard libraries with equivalent heap inputs. Add an eager bit-test guard to exclude short circuit.

### 2026-12-15 00:09:11 · msc · D3DMetal reproduces the conditional ballot result
python3 msc/scripts/waves.py make, python3 msc/scripts/convert.py --waves eager_vote, python3 msc/scripts/waves_run.py. See msc/raw/waves.csv and msc/artifacts/waves. Recorded descriptor heap ABI and strict archive reload. Three identical fixtures on each of 13 shaders.

Next — Edit the MSC AIR before and within the branch, verify the actual GPU result and distinguish whether the optimizer can fold an in-branch membership test.

### 2026-12-15 00:09:45 · air · Prepared matched AIR membership experiments
python3 air/scripts/ballot.py. Use the last MSC branch controls and the original MSL archive AIR. Compare identity, explicit in-branch bool and parent-block membership across 32- and 64-bit ballot intrinsics. Correct literal argument includes i1. Logs air/raw/ballot-build*.

Next — Run strict heap and flat fixtures with three inputs each. Verify source placement and resulting archive bodies.

### 2026-12-15 00:10:40 · air · Membership placement controls correctness on both ABIs
python3 air/scripts/ballot.py and python3 air/scripts/ballot.py --run. See air/raw/ballot-build{,2,3}.log and ballot-gpu.log, msc/raw/wave-air.csv. The runtime MSL archive has HSRP, HDYN, RLST, SLST offsets. Relocate each while keeping all trailing table contents identical.

Next — Test actual WinMac-masked compute programs and audit whether real hot AIR calls are in the minimal one-sided shape. Do not infer title failures.

### 2026-12-15 00:11:10 · msc · Selected WinMac cross-lane hardware controls
Inspect crates/winmac-shader/src/emit/crosslane_tests.rs and lower.rs around exec_ballot after the matched AIR probes. The existing suite has Windows-only host dependencies but portable synthetic code and CPU oracles.

Next — Create a disposable test crate with the Windows host replaced by serialized input and expected words. Dispatch through the M5 archive harness.

### 2026-12-15 00:12:07 · msc · Portable export of the existing Windows cross-lane fixtures
python3 msc/scripts/crosslane.py build then convert. Copy 781f76d into ignored storage, reuse the upstream compute constructors and CPU checks, replace Direct3D dispatch with serialization. See msc/raw/crosslane-{build,msc}.log and msc/artifacts/crosslane/fixtures.

Next — Bind one descriptor at heap slot 0 and a CBV with zero dword. Compare 32 values and 480 guards. Add first-live-nonzero coverage because all upstream first active lanes are zero.

### 2026-12-15 00:12:56 · msc · All 29 upstream cross-lane cases passed Metal
python3 msc/scripts/crosslane_run.py. Record CPU expected values, original labels and source, strict load repeat, guard count, AIR calls and main size in msc/raw/crosslane.csv, msc/artifacts/crosslane/fixtures and msc/artifacts/waves.

Next — Add focused GFX10 read-first and EXEC probes whose first active lane is not zero, with guarded and structurized control flow.

### 2026-12-15 00:14:06 · msc · Reproduced nonzero first-lane error with actual WinMac GFX10 lowering
python3 msc/scripts/first.py build, convert, run. Add EXEC patterns (lane & k)==k for 1/3/7/15/31 in guarded and branch-structured Wave32. Store either EXEC or SGPR result of v_readfirstlane_b32 on v1. See msc/src/first.rs, msc/raw/first-gpu.log and crosslane-first.csv, msc/artifacts/crosslane/first.

Next — Test an isolated Wave32-only correction using the existing EXEC ballot and first-low-bit operation with an explicit lane read. Keep original path intact. Inspect reach among existing captures.

### 2026-12-15 00:16:01 · msc · Explicit EXEC read fixes all 62 active-lane errors
python3 msc/scripts/first_fix.py build, convert, run. Initial --skip-gate produced no changes (msc/raw/first-fix-gate.log). Also request console lane semantics for Wave32 readfirstlane, reuse exec_ballot, unary_bits opcode 32 and read_lane with zero-mask fallback. See msc/src/first.inc, msc/raw/crosslane-fixed.csv and first-fix*.

Next — Determine applicability to local shaders by width and source mask. Test additional shapes, nonconstant masks and guard limits before suggesting broader changes.

### 2026-12-15 00:18:13 · msc · Static reach for nontrivial first-lane masks
python3 msc/scripts/first_reach.py --build over work.csv and containers. Classify register reads from patched-code SSA, structured EXEC and resource::track, then remove reads marked as resource waterfalls. Logs msc/raw/first-reach*.

Next — Determine survived and shader-specific reach. First dynamic test build ran zero tests because the original host module is Windows gated. Reuse its portable fixture constructor with a test-only export and assert that outputs exist.

### 2026-12-15 00:19:34 · msc · Dynamic masks reveal a narrower first-lane hazard
python3 msc/scripts/first_dynamic.py build then convert. python3 msc/scripts/first_dynamic_run.py dynamic. Retain msc/raw/{first-dynamic-*,live.log,dynamic/}. All 32 singleton masks plus empty, full, alternating and seeded buffers, 8,192 SIMD groups per case. Verify exact GFX10 equality between compilers.

Next — Instrument the private compiler at serialization to measure which nonuniform narrowed Wave32 first reads actually remain. Keep the correctness patch as a reference pending an overhead and safety study.

### 2026-12-15 00:24:50 · msc · Wave32 narrowed-read exposure after DXIL liveness
From research run python3 msc/scripts/first_survival.py --build then repeat with --strict --build. python3 msc/scripts/first_summary.py >msc/raw/first-summary.txt. Match the returned DXIL module exactly, use the final write plan live set, strict lane_uniform, and test reach AND !EXEC. Both modes kept the same sizes and all 141 overlapping retained binaries matched. Logs first-{live,strict}*.

Next — Inspect translated uses of the repeated guarded cluster, including an exact AIR trace for Resolve. Determine whether a narrower repair can work. Keep production untouched.

### 2026-12-15 00:29:10 · msc · Nested descriptor selection at every guarded site
python3 msc/scripts/first_panel.py build then convert then archive with a Metal device. python3 msc/scripts/first_context.py. Inspect msc/artifacts/first-panel/{context,programs}, msc/raw/first-panel.csv and WAVE32.md. Archive-only, no dispatch of game shaders. Preserve original no-device log and successful Metal log.

Next — Test a bounded synthetic two-level sampler/image loop with real textures and compare indexed loop to per-lane image access on the GPU before extending an isolated compiler proof.

### 2026-12-15 00:31:33 · msc · Two-level texture selection costs time on M5 Pro
From research run python3 msc/scripts/waterfall.py make then convert then build then run wf-1 and run wf-2 direct inner nested. Same 32 textures, four address modes, dxil, MSC, strict native archives, 65536 lanes × eleven distributions, two warmups and fourteen timed trials. Raw wf-{1,2}/. Independent HLSL model, all loops explicitly bounded.

Next — Try an isolated strict proof for an inner-only image loop. Keep parent sampler intact. Confirm emitted loop removal and use synthetic GFX10 as an execution control.

### 2026-12-15 00:35:06 · msc · First inner-loop proof failed on retry masks
From research run TRACE_INNER=1 python3 msc/scripts/inner.py install test compile. Initial script decoded a wrong shift and treated predicated destination preservation as an explicit texture coordinate. Corrected both. msc/raw/inner-stage2.log and msc/artifacts/inner/attempt.log. Compare exact input container d0130073bb6f7a7d with first-strict output.

Next — Require a structural proof of identical loop-carried EXEC and scalar todo phi values. Retain exact participation and retry guards, exercise negative tests and use bounded synthetic variants only.

### 2026-12-15 00:35:53 · msc · Verify loop-carried retry by SSA identity
python3 msc/scripts/inner.py install test compile then convert. The private resource pass checks that the parent copies EXEC into the todo register and the inner back edge writes both via the very same s_andn2_wrexec_b32. msc/raw/inner-{induction,msc}.log and msc/artifacts/waves/tex_*.

Next — Use the built-in diagnostics loop limit for bounded dispatches. Supply CPU texture references and sentinel checks. Check actual captured reach and negative controls before making any recommendation.

### 2026-12-15 00:37:19 · msc · Synthetic GFX10 nested texture selection accelerates on hardware
From research python3 msc/scripts/inner.py cap then cconvert. python3 msc/scripts/inner_run.py build. SINGLE=1 SHORT=1 python3 msc/scripts/inner_run.py inner-single. Default limits in python3 msc/scripts/inner_run.py inner-1 base inner then inner-2 inner base. python3 msc/scripts/inner_scan.py emit summary. Identical synthetic programs per pair. 65536 lanes, integer-coded nearest texels on 32 real textures and 4 sampler modes. Capture raw trials and outputs in msc/raw/inner-*.

Next — Verify real AIR and native deltas, build explicit rejection and existing upstream unit controls. Check inactive lanes, per-wave dynamic inputs, sampler-only cases, and why escapes were refused.

### 2026-12-15 00:38:39 · msc · Captured inner-loop AIR and archive panel
python3 msc/scripts/inner_scan.py convert then python3 msc/scripts/inner_panel.py archive. Reuse only byte-identical baseline libraries from first-panel. Inspect msc/raw/inner-panel.{csv,log}. No game dispatch.

Next — Extend image recognition by descriptor role to handle reordered loads. Investigate escaping dwords and preserve rejection unless proven. Add independent dynamic and rejection tests.

### 2026-12-15 00:40:15 · msc · Reordered descriptor loads and conservative fallback tests
python3 msc/scripts/inner.py install controls compile then python3 msc/scripts/inner_order.py. Records msc/raw/inner-{controls.log,order.csv} and msc/artifacts/inner/reordered. STUDY_REORDER permits either relative order for the two descriptor loads. STUDY_INNER remains opt-in.

Next — Use seeded buffer keys and partial EXEC to check dynamic texture and sampler selection. Trace escaping phis to independent consumers.

### 2026-12-15 00:41:41 · msc · Per-lane descriptor distributions and partial waves
After inner.py install run python3 msc/scripts/inner_dynamic.py cap then cconvert then build then convert. python3 msc/scripts/inner_dynamic_run.py build, then inner-dynamic40, then inner-dynamic1 base inner and inner-dynamic2 inner base. Keep trials, full inputs and expected words under msc/raw/inner-dynamic*/. Three programs, masks include empty/full/singletons, 6 distributions, 65536 lane outputs each.

Next — Check whether AIR texture sampling before select is a bottleneck. Compare control-dependent sampling, and direct second-level sampler selection only on synthetic known-valid inputs.

### 2026-12-15 00:42:53 · air · Guarded AIR sampling reverses the random-key loss
Set PATH to include the installed MobileAsset Metal.xctoolchain/usr/bin if xcrun -f metal-as fails. python3 air/scripts/texture.py then python3 msc/scripts/inner_dynamic_run.py inner-air1 base inner clean guard both then inner-air2 both guard clean inner base. Save air/raw/texture-path.log, msc/raw/inner-air*/ and tex_{keys,partial,reverse}_*.ll. Clean, guard and synthetic direct indices use the identical LLVM cleanup.

Next — Look for a narrow WinMac lowering of guarded explicit LOD on proven inner operations. Preserve controls and rerun the full GPU panel.

### 2026-12-15 00:45:01 · msc · WinMac and AIR guarded variants converge on the same native main
python3 msc/scripts/inner_guard.py install test compile emit then convert. python3 msc/scripts/inner_dynamic_run.py inner-guard1 base inner guard branch and inner-guard2 branch guard inner base. cmp tex_{keys,partial,reverse}_{guard,branch}.metallib.archive.bin per case. Synthetic only.

Next — Compile the remaining archive panel and audit data and negative cases. Distinguish direct proof inputs from game exposure.

### 2026-12-15 00:48:36 · msc · Final guarded panel and audited texture experiments
python3 msc/scripts/inner_final.py convert archive report, python3 msc/scripts/inner_escapes.py and python3 scripts/verify.py. Guarded AIR CFG audit, first-trial raw bytes, medians, paired ratios and guard counts. See TEXTURES.md, msc/raw/inner-{final.csv,paired.csv,escapes.csv}.

Next — Test explicit nonzero LOD, additional channels and masks before closing this direction. Keep the provisional study isolated. Follow with a direct-from-stock AIR pass on MatMul.

### 2026-12-15 00:51:06 · msc · Explicit LOD and four-channel checks
python3 msc/scripts/inner_lod.py build convert and python3 msc/scripts/inner_lod_run.py build. Run inner-lod1 base inner branch then inner-lod2 branch inner base. python3 scripts/mips.py recomputed normalized addressing and interpolation. See TEXTURES.md.

Next — Switch to AIR. Build the best MatMul path directly from the unmodified MSC library, compare with the instrumented DXIL route and repeat an equivalent four-way replay.

### 2026-12-15 00:53:41 · air · Post-process MatMul from the original MSC library alone
From research with the Metal toolchain bin on PATH use air/scripts/py air/scripts/stock_demand.py replay/artifacts/current replay/artifacts/stock-exact. Use strict as last argument for stock-demand. Run four-way with STUDY_DIRECT as in replay/raw/{stockFour,stockEdge,stockRev,stockStrict}/manifest.json. Preserve decision logs and extracted main in air/raw/stock-native.log.

Next — Test the complete graph matcher on other GFX10 programs and negative mutations. Keep unsupported layouts unchanged.

### 2026-12-15 00:54:39 · air · Matcher transferred beyond MatMul
From research run stock_demand.py on the nine unmodified full-program MSC libraries for arithmetic and probe_{serial,mac,short,long,pack,escape,feedback,expose}. CHECK_VARIANTS=stock python3 direct/scripts/full_run.py stock-graph 5 arithmetic probe_{serial,mac,short,long,pack,escape,feedback,expose}. See air/raw/stock-graph*.log.

Next — Accept integer-origin inputs only via an explicit, equivalent bitcast pair. Reject RTZ and altered rounding graphs. Compare a complete synthetic panel.

### 2026-12-15 00:57:04 · air · RNE integer leaf and isolated fence ablation
Run stock_test.py --scan, then stock_demand.py with integer for 8 raw-input programs, CHECK_VARIANTS=intstock python3 direct/scripts/full_run.py stock-integer 5 rne round mixed split probe_{escape,feedback,expose,pack}. python3 air/scripts/fences.py replay/artifacts/stock-exact. Replay manifests stockRead and stockAll.

Next — Archive representative stock-only rewrites and two combined cases. Then test known-format simplification without altering fences.

### 2026-12-15 00:57:56 · air · Cross-program AIR matching and combined texture controls
Run python3 air/scripts/stock_test.py --scan then air/scripts/py air/scripts/stock_panel.py build and python3 air/scripts/stock_panel.py archive. See air/raw/stock-{census,panel}.csv and air/artifacts/stock-panel.

Next — Measure the remaining format dispatch and RTZ clamps on known RGBA16Float MatMul allocations.

### 2026-12-15 01:00:15 · air · Known RGBA16Float on synchronized MatMul
Do redundant format branches or RTZ clamps explain the remaining gap? python3 air/scripts/formats.py >air/raw/formats.log, run.py manifests fmtControl/Tags/Half/Both/Real/Edge in replay/raw with STUDY_DIRECT. agx/scripts/extract replay/artifacts/fmt-*.metallib.archive >air/raw/fmt-native.log.

Next — Compare texture half4 and raw half4 reads over every half encoding. Keep numeric and raw-bit observations separate.

### 2026-12-15 01:01:36 · air · Every RGBA16Float encoding, read versus raw storage
Will a raw half load preserve visible bits? bash air/scripts/texels.sh >air/raw/texels.log, two synthetic policies at macOS 15, four permutations of all 65536 values, float/half reads, load, RTZ and store, output air/raw/texels-{fast,safe}.bin.

Next — Exercise bounded descriptor loads and half texture reads retaining explicit widening. Treat any missing bound or allocation proof as ineligible.

### 2026-12-15 01:03:04 · air · Typed read and bounded load alternatives in real MSC AIR
Try half texture or range-checked pointer while widening as before. python3 air/scripts/views.py and python3 air/scripts/fences.py replay/artifacts/fmt-combined. Replay manifests viewHalf, viewBound, boundEdge, viewRead, viewHalfRead, viewBoundRead, boundAll. agx/scripts/extract replay/artifacts/{fmt-combined-read,view-half,view-bounded,view-half-relaxed,view-bounded-relaxed}.metallib.archive >air/raw/view-native.log. The duplicate label viewEdge stopped before execution. Its original per-case log, JSON and outputs are intact. Use boundEdge here.

Next — Integrate the raw output verifier, save reproduction recipes and commit the stock AIR milestone.

### 2026-12-15 01:04:59 · air · Stock AIR and resource milestone audited
python3 scripts/verify.py >air/raw/stock-audit.log. See AIR-MATMUL.md and the new commands in REPRODUCE.md.

Next — Resume Wave64 vote testing, prioritizing scratch lifetime across loops and divergent branches. Keep the aligned resource experiments isolated and defer general binding specialization.

### 2026-12-15 01:07:28 · msc · 63 upstream halves cases exported
Establish a stock Wave64 control before changing vote lifetime. python3 msc/scripts/halves.py build >msc/raw/halves-build.log 2>&1. python3 msc/scripts/halves.py convert >msc/raw/halves-device.log 2>&1 with GPU access. Initial sandbox device lookup failed before conversion.

Next — Bind the unrooted convention, execute each group with the upstream thread count and compare all words and padding with the saved models.

### 2026-12-15 01:08:33 · msc · Wave64 Metal port locates an unwritten oracle word
python3 msc/scripts/halves_run.py >msc/raw/halves-run.log 2>&1. Adapt the prior strict archive harness. Compare with the original console outputs at the original group sizes and 0xCC memory initialization.

Next — Check the one discrepant input again with zeroed output and a separate sentinel guard. Then construct explicit lockstep branches.

### 2026-12-15 01:08:51 · msc · Initial state control clears all upstream halves cases
python3 msc/scripts/halves_run.py zero >msc/raw/halves-zero.log. Only the one discrepant fixture gets a zero-filled output range. The trailing canary remains 0xCC.

Next — Generate looped GFX10 VCC/EXEC/SCC tests that force the actual lockstep plan. Count confirmed vote transformations and validate candidate, stock and model separately.

### 2026-12-15 01:09:46 · msc · Lockstep activation depends on observed cross-wave effects
python3 msc/scripts/lock.py build 2 >msc/raw/lock-first.log. Emit bounded 64-step GFX10 branch loops with a dynamic SRV, plus an optional lane-32 read on another branch. Inspect last_halves_report and scratch graph.

Next — Check model, including ordinary form. Preserve the inactive forms as controls. Then add a loop self edge and nested diamonds to force collisions.

### 2026-12-15 01:11:38 · msc · Whole-wave VCC divergence isolated before MSC
python3 msc/scripts/lock.py build then convert, python3 msc/scripts/lock_run.py. msc/raw/lock.csv identifies 12 distinct libraries (reused by hash) × 10 data patterns. Inputs are synthetic nonuniform VCC tests with full EXEC.

Next — Check the AMD reference and classify captured control flow. Force exact selection in the isolated tree as a positive control. Extend collision, self-edge and timing cases.

### 2026-12-15 01:13:53 · msc · AMD branch definition and candidate masks
curl -fLsS https://gpuopen.com/download/machine-readable-isa/latest/ -o msc/artifacts/amd-spec.zip. Extract amdgpu_isa_rdna2.xml as amd-rdna2.xml (SHA-256 d671ecbc36543674ab59e9b2feffd56718fd2137e7ad913c314f2e2508b9f4f7). python3 msc/scripts/vcc_reach.py --build. msc/raw/vcc-{diag.log,reach.csv,reach.log}.

Next — Resolve producer context for those sites and run the direct one-wave lockstep control on the exact same synthetic code.

### 2026-12-15 01:15:08 · msc · Identical GFX with lockstep as a positive control
python3 msc/scripts/lock_exact.py build, convert, run. Compare cases after enabling the existing one_wave_exact entry in the disposable copy, retaining the same native words. Inspect msc/raw/lock-exact.csv and msc/raw/lock-exact-build.log.

Next — Characterize four captured sites and collect per-group timings on scaled synthetic patterns.

### 2026-12-15 01:15:47 · msc · Captured VCC candidates narrow to shared-address reads
python3 msc/scripts/vcc_reach.py >msc/raw/vcc-classified.log and python3 msc/scripts/vcc_context.py. Follow originating SSA values and successor blocks in msc/artifacts/vcc-context.

Next — Use scaled synthetic inputs, exact GFX10 group indexing and a lane-sensitive oracle. Time conditional control and repeat the interference tests under load.

### 2026-12-15 01:17:45 · msc · Scaled GFX10 branch controls compile
python3 msc/scripts/lock_scale.py build and convert. Preserve 24 source listings in msc/artifacts/halves/fixtures and DXIL/AIR in msc/artifacts/waves.

Next — Compare complete per-lane hash buffers against independent CPU results on the M5 Pro and measure short rotating GPU trials.

### 2026-12-15 01:18:12 · msc · Lockstep replay under independent group load
python3 msc/scripts/lock_bench.py lock-scale >msc/raw/lock-scale.log 2>&1. 2048×64 threads, 64 loop iterations, eight input families, rolling hash and lane ID, separate UAV, CBV and guard slots. 18 rotating single-dispatch trials, exclude first two per mode for timing.

Next — Reverse trial order and isolate the surprisingly large third-slot effect. Then verify further resource changes against these saved references.

### 2026-12-15 01:18:56 · msc · Reverse order weakens the three-slot outlier
PYTHONPATH=msc/scripts python3 -c "from lock_bench import *; execute('lock-back',names[::-1],['v3','v2','v0'])". Results msc/raw/lock-back.log and msc/raw/lock-back/.

Next — Test legal barrier placements on the seven-cycle while holding storage size fixed.

### 2026-12-15 01:19:54 · msc · Barrier position and paired trials explain the apparently large slot change
python3 msc/scripts/lock_positions.py build then run, python3 msc/scripts/lock_ratios.py. For the force cycle remap two-slot collisions to each of seven positions. Keep the same trailing barrier in otherwise collision-free three-slot controls. Compare medians of candidate/reference ratios per round, excluding two initial samples each.

Next — Check conditional single-writer stores and partner-only loads with identical rendezvous counts on both synthetic tests and HairOnly.

### 2026-12-15 01:21:10 · msc · Wave64 scratch traffic controls
python3 msc/scripts/lock_traffic.py build and run. At fixed two-slot assignments and retained barriers compare the ordinary input, one writer per SIMD32, load peer and reuse local ballot, and both. python3 msc/scripts/lock_ratios.py regenerates ratios.

Next — Check the same substitutions on HairOnly, including cases with only lane-zero decisions. Audit the stored raw outputs and compare reverse timings.

### 2026-12-15 01:21:40 · msc · Synthetic partner-load gain does not transfer to HairOnly
python3 replay/scripts/run.py hairPeer hair-v2 hair_peer 144 full multi center scattered corner edge, repeat as hairWriter with hair_writer and hairBoth with hair_both. Use the three replay manifests. 145 private store sites, 115 eligible partner loads, leave 30 lane-zero tests alone.

Next — Reverse order for the partner load. Compare both barrier strategies using the same single writer, isolating avoidance of redundant concurrent stores.

### 2026-12-15 01:22:11 · msc · Single-writer HairOnly and reverse replay
See manifests hairWriterBase, hairWriterBack, hairPeerBack. Rebuild A-hair-writer through lock_traffic.py. agx/scripts/extract replay/artifacts/{A-hair-writer,hair_writer,hair_peer,hair_both}.metallib.archive >msc/raw/lock-hair-native.log.

Next — Audit the exact and ordinary cases, CPU outputs, native sizes and paired raw samples. Save the Wave64 milestone before further native work.

### 2026-12-15 01:24:17 · msc · Wave64 case matrix independently audited
python3 scripts/verify.py >msc/raw/lock-audit.log. See WAVE64.md and REPRODUCE.md for the pinned inputs, commands and counterexamples.

Next — Switch to native evidence for synchronization and threadgroup reads. Review prior signatures before attempting new substitutions. Preserve the VCC positive control as a diagnostic only.

### 2026-12-15 01:25:24 · agx · Shorter synchronization signature recovers missing HairOnly sites
Scan even offsets for 27510006 plus suffix over msc/artifacts/waves/large_* and replay/artifacts/{A-hair,hair-v2,current,stock-exact}.metallib.archive.bin. Inspect disassembled DXIL and AIR plus emit/lower.rs:4379.

Next — Test replacing just that pair with the emitted mode-9 sequence in the disjoint replay. Compare the new device signature against controlled kernels and validate placement first.

### 2026-12-15 01:26:33 · air · Scope of s_barrier matters after FP16 optimization
python3 air/scripts/scope.py stock-exact fmt-combined fmt-combined-read view-bounded view-bounded-relaxed current-typed. Manifests scopeCore, Edge, First, Last, Fmt, Ptr, Fast, Stock in replay/raw. agx/scripts/extract output air/raw/scope-native.log. Preserve texture fences and both group rendezvous in the core controls.

Next — Validate native modes and suffixes on independent sources. Test whether a conservative directed-effect proof can choose mode 9 in isolated WinMac, preserving any uncertain UAV interaction.

### 2026-12-15 01:27:04 · agx · Broad barrier and texture-fence signatures separate
Compare even-offset 0f2f0006, 07510006, 27510006, 87260006, 871e0006 in stock-exact, first, last, local, read and all archive mains. See air/raw/scope-native.log for main sizes.

Next — Generate safe MSL kernels with separate memory flags and orders. Verify every output and measure selector correlation with embedded AIR.

### 2026-12-15 01:28:06 · agx · Eight group and SIMD scope controls
python3 agx/scripts/sync.py sync then sync analyze. First 16 MSL controls preserved in agx/raw/sync-corpus.csv and sync-signatures.csv, subsequent atomic compile diagnostic agx/raw/sync.log. Archive embedded AIR re-extracted with metal-opt.

Next — Use the correct Apple order namespace. Run independent cross-SIMD true-dependence tests, keeping the previous 16.

### 2026-12-15 01:29:09 · agx · Controlled atomic fences and 128 synchronized exchanges
python3 agx/scripts/sync.py atomic and python3 agx/scripts/sync.py shared. Logs and signatures in agx/raw. Source and serialized archive/AIR in agx/artifacts/operands. Supported MSL memory_order_seq_cst compiles to order 5.

Next — Compile controlled variants from the same single AIR module, isolating order and scope fields, and validate against the MSC native regions.

### 2026-12-15 01:30:55 · agx · AIR scope field isolated at the native level
python3 agx/scripts/scope_grid.py build then run. First try with MSC-only packer rejected the runtime multi-table container. Reused air/scripts/ballot.py flat writer, preserving HSRP, HDYN, RLST and SLST. Embedded module sy_c7 and 42 controlled variations in agx/artifacts/operands/scope. See agx/raw/scope-grid.csv.

Next — Find synthetic witnesses for alternate suffixes. Establish read and write displacements independently with controlled cross-SIMD programs and exact compiler-donor substitutions.

### 2026-12-15 01:33:31 · agx · Constant threadgroup word addressing, training controls
python3 agx/scripts/tg_fields.py. 12 constant indices across reads and writes in two live-register arrangements, with 64 lanes and sentinel words. See agx/raw/tgo* and agx/artifacts/operands/tm_*.

Next — Fix templates before 48 held-out cases. Substitute exact donor bodies in synthetic archives using distinct whole-number values.

### 2026-12-15 01:34:12 · agx · Threadgroup held-out field predictions
python3 agx/scripts/tg_fields.py --held then python3 agx/scripts/tg_swap.py. Frozen candidate templates in tg_decode.py use even starts, four eight-byte windows and bits 55 through 60.

Next — Validate swaps against compiler donors and independent lane data on strict archive hits.

### 2026-12-15 01:34:41 · agx · 72 execution-verified address changes
python3 agx/scripts/tg_swap.py execute with strict no-fallback. Each original archive keeps its source key. Substitute one of 18 addresses, enforce whole-body equality with an independent compiler donor, run distinct whole-number inputs.

Next — Challenge width and generality by varying 1024-word and wider arrays.

### 2026-12-15 01:35:18 · agx · Wider threadgroup displacement and six-byte transition
python3 agx/scripts/tg_wide.py 64. Hold 4,096 initialized words and row loops fixed while compiling 0,1,32,63 and powers of two through 2,048. agx/raw/twide64*.

Next — Predict mixed high and low values and the six-byte transition. Validate 16- and 64-row executions and exact donor changes.

### 2026-12-15 01:35:47 · agx · Split 12-bit constant offset predicted through word 4095
python3 agx/scripts/tg_wide.py 64 --held and 16 with and without --held then python3 agx/scripts/wide_swap.py. wide_decode.py defined from 20 training binaries. word = low6 | ((byte13 & 63)<<6) in the longer forms.

Next — Validate same-length synthetic donor edits only, retaining existing archive lengths.

### 2026-12-15 01:36:08 · agx · 74 wider-address substitutions correct
python3 agx/scripts/wide_swap.py execute. Strict loads of the x=0 or x=64 archive with equal-length exact compiler donor regions, recorded in agx/raw/wide{16,64}-swaps.csv.

Next — Trace the sync signatures through WinMac-controlled loop trip counts and cross-compile controls on both G17 targets.

### 2026-12-15 01:37:36 · agx · AIR controls native duplication and higher GPU cost
python3 agx/scripts/unroll.py build then run. Loopref metal-opt verify round trip versus identical IR with llvm.loop.unroll.disable. python3 agx/scripts/sync_view.py >agx/raw/sync-windows.csv. See msc/raw/lock-unroll for 576 timed dispatches with 2,048 groups each.

Next — Test explicit small unroll counts on the same CPU-checked controls and consider the MatMul loop.

### 2026-12-15 01:38:27 · agx · Positive AIR unroll controls with a size tradeoff
python3 agx/scripts/loop_sweep.py build v2 then run v2 then report v2. agx/raw/unroll-count2.csv, msc/raw/lock-count-v2. Compare identical AIR with loop counts 2/4/8/16. Same-trial deltas, discard 2/18.

Next — Target inner and outer MatMul loops separately. Confirm other vote version and inspect uncommon suffixes.

### 2026-12-15 01:38:58 · agx · Same unroll choice can reverse under Wave64 lowering
python3 agx/scripts/loop_sweep.py build v0 then run v0 then report v0. agx/raw/unroll-count0.csv and msc/raw/lock-count-v0.

Next — Verify MatMul inner and outer experiments using paired synthetic replay. Keep actual factors distinct from requested ones.

### 2026-12-15 01:39:13 · agx · MatMul internal loop with llvm.loop.unroll.count
python3 agx/scripts/loop_sweep.py mat stock-exact-local. replay/scripts/run.py loopStock{inner2,inner4,outer2,outer4} stock-exact-local stock-exact-local_<mode> 54 on trio, STUDY_DIRECT set. Archives extracted in agx/raw/stock-loop-native.log.

Next — Test the faster guarded pointer path, confirm reverse order, then tune only factors with real benefits.

### 2026-12-15 01:39:31 · agx · MatMul pointer specialization changes the optimum
loop_sweep.py mat view-bounded-relaxed-local and four replay/raw/loopFast* sets with the same three shapes, 54 samples each.

Next — Compare inner two and four directly in both orders. Verify the no-specialization variant and edge words.

### 2026-12-15 01:40:24 · agx · Loop order reversals and four-way MatMul replay
See replay/raw/loop{NoSpec,NoSpecB,No4,StockB,FastB,FastPair,FastPairB,StockEdge,AllEdge,All}. Six ordinary and five special layouts, reversed A/B ordering, 48–72 timed samples or 12 stress. agx/raw/paired-stock-native.log.

Next — Cross-check native analysis for identical AIR on G17g and G17S, preserve measurements, then test generic AIR loop matching.

### 2026-12-15 01:41:10 · agx · 330 further cross-target comparisons
python3 agx/scripts/sync_cross.py >agx/raw/sync-cross.csv. Reuse cross.py Metal target and archive harness. Covers 79 sync, 42 AIR grid, 176 address, 24 WinMac synthetic Wave64, 9 MatMul modules.

Next — Try pressure controls to isolate a witness for the 1000 suffix. Close the sync study and retain conservative evidence labels.

### 2026-12-15 01:41:54 · agx · Pressure controls did not explain the 1000 suffix
python3 agx/scripts/pressure.py run. 1–48 independent references live near one to ten shared-memory exchanges, three access patterns. agx/raw/pressure-check.csv.

Next — Save the native and AIR reproduction recipe and run the audit before moving to generic lowering.

### 2026-12-15 01:42:44 · air · Separating device and texture cost from rendezvous
python3 air/scripts/scope_parts.py stock-exact stock-exact_inner2. Replays part{device,texture,shared,s1,s2}, partI* reversed with unrolling, scopeBack, scopeFastBack. sync-parts-complete.csv excludes the two unscheduled stock-exact outer controls.

Next — Audit saved outputs, document the synchronization, offset and loop results, checkpoint and move to generic lowering.

### 2026-12-15 01:43:42 · air · Audit of extended artifact sets
python3 scripts/sync_audit.py and python3 scripts/verify.py. Saved agx/raw/sync-audit.log and sync-bundle-verify.log. Corrected scope tuple parsing where mask 4 coincides with order 4.

Next — Record reproduction instructions and commit the controlled milestone locally before the compiler study.

### 2026-12-15 01:44:47 · air · Checkpoint before WinMac lowering
SYNC.md, agx/README.md, REPRODUCE.md and scripts/sync_audit.py now explain the new evidence. Prior offsets and pressure controls closed. 1000 suffix still inferred.

Next — Inspect WinMac resource and CFG data, model conservative conditions in a private emitter clone, compare mode 9 to AIR results and add negative controls. No runtime changes.

### 2026-12-15 01:46:32 · msc · Pre-barrier and post-barrier access traced in WinMac
python3 msc/scripts/scope_build.py build check with logging only. Isolated release clone of demand-match. Initial inventory msc/raw/scope-initial.txt, all generated files ignored. Compare PR71 matmul-dxil.h bindings.

Next — Compute forward reachability of unsafe effects including backedges. Require separately checked immutable metadata and disjoint ranges across descriptor slots. Keep existing waits, split barriers, and rejection paths.

### 2026-12-15 01:47:48 · msc · Private WinMac barrier decision compiled
python3 msc/scripts/scope_build.py build check, STUDY_SCOPE off vs disjoint, using tagged demand lowering and two vote slots. Logs in msc/raw/scope-{build,dx,off}.*.

Next — Check disassembled DXIL and MSC AIR, add exhaustive graph and guarded replay tests, measure native equality.

### 2026-12-15 01:48:06 · msc · DXIL mode and MSC lowering isolated
python3 msc/scripts/convert.py scope-off scope-dx. Compare replay/artifacts/scope-{off,dx}.dxil.dis and -typed.original.ll.

Next — Run the capture census and exercise a caller-side disjointness check with forced negative controls.

### 2026-12-15 01:49:10 · msc · Conservative typed scope coverage on 770 captures
python3 msc/scripts/scope_census.py. Compare selected outputs with the disjoint contract disabled. See msc/raw/scope-census.csv and msc/artifacts/scope-panel.

Next — Inspect the two extra shaders by archive creation only. Guard the MatMul replay on actual bound lengths, views and addresses. Do not dispatch the archive-only cases.

### 2026-12-15 01:49:42 · msc · Binding-guarded DXIL replay
python3 replay/scripts/scope_tool.py. Fresh PR71 copy with descriptor, address and range checks. replay/artifacts/run_scoped.py scopeEmit scope-off scope-dx 72 on six numeric layouts, scopeEmitEdge on five stress and scopeRefuse* on wide-64-520-128. Five injected faults only change local comparisons.

Next — Compare the identical tagged input via AIR and DXIL. Test adverse graph cases including loops, and archive the other eligible pair.

### 2026-12-15 01:50:40 · msc · Same-input AIR and WinMac scope candidates converge
python3 air/scripts/scope.py scope-off-typed and replay label scopeEmitterAir. Compare raw archive main to scope-dx. cargo test --offline --release -q -p winmac-shader --lib scope_graph_tests in msc/artifacts/scope-build.

Next — Run archive-only paired comparisons for two qualifying shaders. Verify reproducibility and summarize the narrow applicability.

### 2026-12-15 01:50:58 · msc · Two further scope-eligible archive pairs
python3 msc/scripts/scope_archives.py. MSC conversion and pipeline archives only. See msc/raw/scope-archives.csv and replay/artifacts/scope-<id>-*. No data or dispatch.

Next — Complete narrow specialization documentation, audit fallback logs. Move to the more broadly applicable loop or resource study.

### 2026-12-15 01:52:01 · msc · Checkpoint before broader loop and RT work
python3 scripts/scope_audit.py. SYNC.md documents the guarded WinMac path, fallback control and low coverage. Hardware evidence justifies a local option only.

Next — Generalize the positive inner-loop result to a conservative AIR selector. Examine actual RT traversal dependencies and build an equivalent translated synthetic control where feasible.

### 2026-12-15 01:53:04 · air · Inner-loop eligibility before a general selector
Inspected loop CFGs and typed call inventories across current, stock-exact, scope-dx, view-bounded-relaxed-local and A-hair. Current has a 10,008-line unlowered inner loop versus 2,114–3,140 after cleanup.

Next — Build a broader control set from the local profile. Keep the four original anchors and reuse the earlier hot generator and PR58 conversion setup, then classify structure before selecting hints.

### 2026-12-15 01:54:33 · air · Fixed-trip LDS/FMA hint recognizer and full profile emission
python3 air/scripts/tile.py current stock-exact scope-off scope-dx A-hair hair-v2 view-bounded-relaxed-local. python3 rt/scripts/series.py emit used the existing local hot generator with its original option selection.

Next — Start PR58 batch conversion, test adverse loop patterns and pair replay on pre-MSC specialization.

### 2026-12-15 01:55:24 · air · Adverse loop controls
python3 air/scripts/tile_test.py. Refuse unsafe or ambiguous forms at the selector, before assembly. air/raw/tile-test.log.

Next — Verify the profile conversion and scan all 131. Compare the same hint post-MSC on the private WinMac conversion and guard variants.

### 2026-12-15 01:55:55 · air · Unroll selection on tagged WinMac and 131 RT hashes
python3 rt/scripts/series.py convert. python3 air/scripts/tile_test.py --scan. run_scoped.py labels tileTagged, tileNarrow and tileStress, original scope-off versus tagged loop and combined scope+loop candidates. agx/scripts/extract scope-*-tile2 archives.

Next — Archive the full profile with no execution. Classify loop-carried data and collective dependencies for RT. Revisit combined timing after compilation.

### 2026-12-15 01:57:05 · rt · Checkpoint before classifying mask traversal
Read prior 174dd03 hot README, mask.hlsl and mask.metal. Existing work already demonstrated duplicate OR collapse to identical native and tested Metal-only traversal. Do not repeat. Inspect matched DXIL and AIR in 9a6e and 87df.

Next — Finish archive creation session. Classify operand use and bit-dependent heap handles across all loops. Use the earlier compile-only HLSL kernels to validate MSC execution, including a missing-ownership counterexample.

### 2026-12-15 01:58:11 · rt · All 131 archived and HLSL controls converted
python3 rt/scripts/series.py archive. 127 new strict builds plus four reused anchors. rt/raw/series.csv with hashes. python3 rt/scripts/mask_source.py source then convert reuses 174dd03 mask.hlsl with modes 1,2,3,5 plus 1,2,3 without the ownership guard.

Next — Map loop membership, local guard evidence and dependent handle flags. Run HLSL results against common inputs and a numerical CPU oracle.

### 2026-12-15 01:59:47 · rt · MSC mask controls executed including a counterexample
python3 rt/scripts/mask_run.py build and run mask-fwd. Reused the earlier masks, table, shader and bench.m. Two MSL, seven DXIL/MSC and four modified AIR cases, 9 distributions × 12 rotated trials, 3 dispatches, updated guard, strict archive and repeat equality.

Next — Run reverse order, evaluate a separate CPU model and inspect native equality of edited vs source variants.

### 2026-12-15 02:01:00 · rt · Reverse order, full CPU model and missing ownership test
python3 rt/scripts/mask_run.py run mask-rev reverse. xcrun clang++ -std=c++17 -O3 -ffp-contract=off rt/src/mask_cpu.cpp -o rt/artifacts/mask-cpu && rt/artifacts/mask-cpu rt/raw/mask-fwd. python3 rt/scripts/mask_check.py. See rt/raw/mask-comparisons.csv.

Next — Classify ownership and bit-dependent handle risks in the 131 profile hashes before considering any generic rewrite.

### 2026-12-15 02:02:52 · rt · Mask traversal screen finds 85 narrow candidates
python3 rt/scripts/traversal.py profile. For both disassemblies, follow live wave OR to its state phi, broadcast and low-bit scan, recover the loop by predecessors, propagate SSA dependence from selected index to heap handles. Positive and missing-predicate controls in rt/raw/traversal-test.csv.

Next — Validate exact loop update, skipping semantics, state carry, resource invariance and outside users. Exercise an equivalent translated positive control and negative cases before archive-only trials.

### 2026-12-15 02:03:59 · rt · Profile and negative controls audited
python3 rt/scripts/traversal_audit.py, rt/raw/traversal-audit.log. TRAVERSAL.md summarizes the pair, SYNC.md records the AIR selector.

Next — Document commands and save a local milestone before pursuing a narrower supported subgraph.

### 2026-12-15 02:05:11 · rt · Negative result in CFG completeness
First run of python3 rt/scripts/mask_shape.py stopped because the reduction and incoming phi can be separated by an arithmetic preheader. Escaped operands in 9a6e also revealed absent switch targets. Preserved *-branches.csv and mask-shapes-incomplete.csv.

Next — Teach the private inspector switch case destinations, account for preheaders and verify the reconstructed CFG independently against the printer predecessor lists.

### 2026-12-15 02:05:55 · rt · Rechecked 280,636 unique CFG edges against emitted predecessors
python3 rt/scripts/traversal.py profile then python3 rt/scripts/traversal_audit.py and python3 rt/scripts/check_cfg.py. Include default and case edges. rt/raw/cfg-validation.csv. Preserve traversal-branches.csv for the comparison.

Next — Account for two distinct loop-tail layouts and optional preheader operations. Prove the skip edge and check side effects.

### 2026-12-15 02:07:03 · rt · Recovered split and combined update forms
python3 rt/scripts/mask_shape.py. Inspect rt/raw/mask-shapes.csv. Initial assumption that every latch has one predecessor failed on one shader. The revised shape diagnostic permits combined join and latch.

Next — Complete mask_guard.py with DAG and memory checks. Verify matched and refused examples, then compare synthetic hardware paths.

### 2026-12-15 02:07:56 · rt · All 85 candidate bodies contain an internal cycle
python3 rt/scripts/mask_guard.py. First pass rejected cyclic bodies after checking loop state, exits, single mask bit, callback list and load bases. Preserve rt/raw/mask-guard-dag.csv.

Next — Test whether nested loops have an independently bounded induction that resets for each live bit. Preserve all loop guards.

### 2026-12-15 02:08:48 · rt · Bounded inner-loop recognizer admits 84
python3 rt/scripts/mask_guard.py with explicit proof of a zero-reset phi, unit increment and OR exit at 16,384. rt/raw/mask-guard-84.csv.

Next — Inspect the remaining representation. Generate two synthetic equivalents with the exact loop endings and a nested induction. Require CPU and GPU agreement.

### 2026-12-15 02:09:11 · rt · Verified opposite nested termination form
Inspect a5dc nested branch and rerun python3 rt/scripts/mask_guard.py. Inverted form uses continue if AND, unsigned increment <16,384. Require the same reset and exact backedge, plus no external uses of joins beyond exit phis.

Next — Use compiler-generated HLSL seed, synthesize branch and switch equivalents and check every output against the existing pass1 trial.

### 2026-12-15 02:10:38 · rt · Exact-shape proof exercised on GPU
python3 rt/scripts/mask_fixture.py build then run model-fwd and run model-rev reverse. python3 rt/scripts/model_check.py. Two loop endings × direct multiply or switch and counted addition nested body × baseline, broadcast removed or lane traversal. First matcher rejected HLSL vector assembly. Allowed pure element operations; retained strict load and call filters.

Next — Perturb each guard and bound to test fallback. Apply offline transformation across the profile with native archive comparison, preserving original entries.

### 2026-12-15 02:11:29 · rt · Adverse mask rule tests
python3 rt/scripts/mask_negative.py. 70 text-only changes to skipped values, surrounding uses, vote, predicate, loads, frame effects, body edges and nested bounds. These are rejection tests only.

Next — Generate alternatives by running the recognizer over every AIR module. Preserve unchanged cases and compare strict archive bodies for the matches only.

### 2026-12-15 02:11:59 · rt · AIR mask recognizer across the full profile
python3 rt/scripts/mask_panel.py build. Recognizer recomputes matches from typed AIR. It does not select shaders by name or prior screen. Original and edited library digests in rt/raw/mask-selected.csv.

Next — Create strict archive PSOs at the original dimensions. Try a synthetic mask-clear identity to improve dense cases without changing ordering.

### 2026-12-15 02:13:54 · rt · Remaining assumptions on account of reconvergence and resource data
python3 rt/scripts/mask_effects.py. Count per-iteration scalar loads, provenance of descriptor pointers and calls reachable in the CFG from the loop exit. See rt/raw/mask-effects.csv.

Next — Investigate a bounded, isolated slice of the real arithmetic loop supplied with synthetic storage, separately from full-shader executions. Finish pending archive and mask-clear controls first.

### 2026-12-15 02:14:45 · rt · 106 strict profile alternatives created
python3 rt/scripts/mask_panel.py archive. Use original geometry and archive-panel. Inspect rt/raw/mask-native.csv. Each variant preserves original library and archive separately.

Next — Run synthetic bit clearing ablations and address checks for a standalone slice. Do not execute any full profile shader.

### 2026-12-15 02:17:15 · rt · Pass-through ownership and low-bit clear ablation
With the lane-only induction already established, test a constant true owner branch and replacing flag xor by x & (x-1). python3 rt/scripts/clear_test.py build, run clear-fwd, run clear-rev reverse, check. See rt/raw/mask-clear.csv.

Next — Close the profile recognizer milestone. Audit all addresses in one candidate, then run the actual arithmetic with isolated synthetic buffers if safe.

### 2026-12-15 02:18:06 · rt · Profile and fixture audit
python3 rt/scripts/mask_audit.py checks SHA-256 values, native sizes, static candidates, control flow and entry pointer counts. Commands and assumptions in TRAVERSAL.md and REPRODUCE.md.

Next — Prove memory bounds and input controls for a wrapper that reuses one actual 21-block loop.

### 2026-12-15 02:19:20 · rt · Prove buffer ranges for isolated Resolve loop
python3 rt/scripts/slice_memory.py exhausts each load address cone over the synthetic 248 allowed record indices or all 512 secondary indices. Validated exact shifts, alignment, external inputs, sole dynamic index mask and natural loop. Saved rt/raw/slice-loads.csv and slice-memory.log.

Next — Use the same mask filter and heap sizes in the runner. Verify preserved loop and arithmetically meaningful outputs before drawing any inference.

### 2026-12-15 02:20:18 · rt · Build a bounded AIR slice
python3 rt/scripts/slice_build.py uses the MSC mask probe entry, adds typed pointers to two extra resource records, masks the first group and inserts the exact loop by SSA renaming. Retain the three carried payloads. See rt/raw/slice-build.log.

Next — Check guard words, expected case differences and output diversity on a short standalone probe. Establish a CPU oracle or equivalent independent controls.

### 2026-12-15 02:21:25 · rt · Slice probe uncovers a second ownership path
python3 rt/scripts/slice_run.py slice-probe probe. 512 threads, 12 mask cases and 7 archived kernels. Check raw buffers, hashes and predicate users in rt/artifacts/slice/wrong.ll.

Next — Replace the predicate at its definition for a stronger negative control. Compare the previous adaptive MSL rule on the retained loop. Test independent arithmetic on CPU.

### 2026-12-15 02:22:39 · rt · Retained Resolve arithmetic changes the density tradeoff
python3 rt/scripts/slice_extra.py build, run slice-fwd, run slice-rev reverse. python3 rt/scripts/slice_check.py. Compare 9 modes, 8192 threads, 12 mask cases and 12 rotated GPU samples per mode. See rt/raw/slice-main.csv.

Next — Rebuild single-bit arithmetic on CPU for an independent ordered traversal. Check denser and more diverse table data, including other switch arms.

### 2026-12-15 02:23:37 · rt · Independent host traversal for the slice
python3 rt/scripts/slice_cpu.py build slice-fwd. Emit a single-record function from the unchanged arithmetic body with scalar host intrinsics. A C++ driver visits indices 8..255 in ascending order via bit tests. See rt/raw/slice-fwd/cpu.csv and cpu-calls.csv.

Next — Count switch entries and vary the top two bits of record byte offset 24. Compare adaptive costs when control flow diverges.

### 2026-12-15 02:24:33 · rt · Vary switch paths without changing masks
python3 rt/scripts/slice_mix.py run mix-fwd, run mix-rev reverse, check. python3 rt/scripts/slice_cpu.py build slice-fwd mix-fwd now counts each arm on CPU. Synthetic records rotate the two high bits at offset 24.

Next — Control this confound with explicit counts 0..3 at byte 63, preserving low payload bits. Verify probe sensitivity.

### 2026-12-15 02:25:19 · rt · Control nested loop bias
python3 rt/scripts/slice_short.py run short-fwd 4, run short-rev 4 reverse and mid with 16, then check short mid. python3 rt/scripts/slice_cpu.py short-fwd mid-fwd. Top byte at record offset 60 now ranges 0..3 or 0..15.

Next — Challenge twice-longest on uniform populations 1 through 16 with a full union. Check if a conservative threshold is needed. Preserve an unseen distribution for testing.

### 2026-12-15 02:26:09 · rt · Break the twice-longest decision
python3 rt/scripts/slice_spread.py run full4-fwd short, reverse order, full-fwd and full-rev without short, then check full4 full. Each 32-lane group covers all bits at 12 fixed counts prior to group-zero filtering.

Next — Compare a conservative ratio of three with a cap at eight and a ratio of four on partial overlaps, using independent mask generation. Reuse the proven recognizer for only those new alternatives that survive.

### 2026-12-15 02:27:27 · rt · Holdout with partial overlap
python3 rt/scripts/slice_partial.py build, run part-fwd, run part-rev reverse, repeat part16 with mid then check part part16. Verify 12 exact populations and unions across two tables and both orders. Compare rules generated by rt/scripts/mask_density.py.

Next — Check a ratio of three capped at four in previously measured cases to see whether it preserves sparse benefits. Verify structural integration and keep profile edits compile-only.

### 2026-12-15 02:28:12 · rt · Conservative cap protects dense cases but misses wins
python3 rt/scripts/slice_cap.py build, run cap-fwd, run cap-rev reverse, cap4 equivalents with short, check cap cap4. Apply the common mask_density.py structural rule to the slice. Choices of previous data are post-hoc.

Next — Try applying this common rule to the same 131 typed AIRs and reload archives. No full dispatch. Save the slice and data-audit milestone.

### 2026-12-15 02:29:28 · rt · Slice audit and profile integration
python3 rt/scripts/slice_audit.py checks saved samples, exact comparisons, masks, tables, native body consistency and all four host oracles. python3 rt/scripts/density_panel.py build runs the conservative rule on typed AIR. Index now shows only latest steps by direction, PROGRESS.md preserves history.

Next — Collect the existing density archive command. Finish SLICE.md and rerun the audit with density.

### 2026-12-15 02:30:45 · rt · Retained Resolve loop milestone
python3 rt/scripts/density_panel.py archive and python3 rt/scripts/slice_audit.py density. See SLICE.md and REPRODUCE.md for runnable steps, validation, scope and counterexamples.

Next — Checkpoint before switching to native analysis. Assess conversion instruction decoding, specialization and post-link limitations against prior work. Keep the profile results local.

### 2026-12-15 02:32:24 · agx · Controlled FP16 conversion regions
python3 agx/scripts/conversions.py reuses the strict FMA harness. 96 safe-math Metal kernels vary narrow, low/high widening, round trip, three source positions, unary signs, absolute value and source liveness. See agx/raw/cv-corpus.csv.

Next — Validate fields on displaced-output controls and execute exact compiler-donor substitutions, including exceptional inputs. Cross-check candidate windows on MatMul.

### 2026-12-15 02:33:09 · agx · Fit conversion windows before displaced tests
agx/scripts/cv_view.py predicts the first 96 conversion operations and modifiers in three-source kernels. Checked first-pass predictions and looked for the 06 42 00 suffix in replay archive bodies.

Next — Validate on 96 controls with independent displaced outputs, then exercise source and unary fields with strict archive hits.

### 2026-12-15 02:33:59 · agx · Displaced-output tests match all predicted fields
python3 agx/scripts/conversions.py held then python3 agx/scripts/cv_test.py. Shift output by 1..3 dwords. See agx/raw/cv-predictions.csv and cv-scan.csv.

Next — Test single field changes under the original descriptor. Examine exceptional input payload dependence and mixed FMA use.

### 2026-12-15 02:34:32 · agx · Strict conversion field substitutions and load-order caveat
python3 agx/scripts/cv_swap.py constrains each change to one field and requires the result to equal another whole compiler-emitted main. Inspect agx/raw/cv-edits.csv.

Next — Try full vector loads and observable raw stores to fix register allocation, then verify exceptional inputs.

### 2026-12-15 02:35:27 · agx · Vector loads isolate an operand
python3 agx/scripts/cv_vector.py uses a vector read and an observable four-word echo in two store orders. agx/raw/cv-vec.csv. Compare the same logical operations and inputs against the first set.

Next — Test each component change while preserving the whole compiler-emitted vector prefix. Check scalar and vector NaN behavior.

### 2026-12-15 02:36:09 · agx · Exact vector-component substitutions
python3 agx/scripts/cv_vec_swap.py, then repeat with run. Use slot 0 as the base for each store order and unary modifier. Reposition two source bits, compare the full emitted body, run the edited source archive against the CPU and the compiler donor.

Next — Probe exact exceptional input bits under these same archives. Compare direct and saved-source forms before pursuing computation chains.

### 2026-12-15 02:36:34 · agx · Exceptional conversion inputs
python3 agx/scripts/cv_edge.py run then inspect agx/raw/cv-edge.csv. Test signed zeros, subnormals, rounding boundaries, overflow, infinities, NaNs and sign modifiers with 64 of the scalar and vector archive variants.

Next — Investigate how repeated and producer-consumer conversions change native patterns, starting from MatMul AIR. Keep cross-target claims tied to the actual program.

### 2026-12-15 02:38:36 · agx · A rounding selector in compact half FMA
python3 agx/scripts/mixed_fma.py run. Use 64 normal signed triplets guaranteed to differ between FP32 FMA then narrowing and one half rounding. Compare low-half, high-half and converted inputs. Reuse earlier CPU and packing result as a discriminator. agx/raw/mixed-fma.csv.

Next — Reproduce the bit effect in all distinct three-operand permutations using the FMA corpus. Force contraction off in a fresh control.

### 2026-12-15 02:39:17 · agx · Disabling contraction resolves ordinary half expression
python3 agx/scripts/mixed_contract.py run with #pragma clang fp contract(off) in the Metal kernel and the same 9 cases as the plain expression. See agx/raw/mixed-contract.csv.

Next — Finish the pending compiler-donor pairs and validate recognition of the packed form across source order and sign.

### 2026-12-15 02:39:37 · agx · Boundary on the rounding selector
python3 agx/scripts/mixed_pairs.py run reuses 48 sign and permutation anchors. Compare their half FMA vs packed f32 FMA, and toggle the low bit only where it exactly reproduces the compiler donor. See agx/raw/mixed-pairs.csv.

Next — Test a constrained packed recognizer with held-out displacements. Inspect MatMul without claiming arbitrary matches are instructions.

### 2026-12-15 02:40:50 · agx · Confirm contraction at the AIR stage
python3 agx/scripts/archive_ir.py h0120 packed_h0120 mf_low_012_packed mf_low_012_native mf_low_012_separate mf_low_012_separate_off. Inspect the original archive-embedded modules.

Next — Use the matched explicit operations as AIR-level perturbations on an isolated MatMul MTLB. Never patch game archive bytes or treat this counterfactual as an optimization.

### 2026-12-15 02:41:09 · agx · Map 64 MatMul AIR FMAs with precision changes
python3 agx/scripts/fma_map.py build then archive check. Replace chosen f32 FMAs plus truncation by f16 FMAs only to identify native regions. See agx/raw/fma-attribution.csv. The new declaration alone acts as a control.

Next — Use a sign-only perturbation on the same pairs to reduce schedule changes. Validate isolated changes against synthetic archives. Validate the precision difference numerically on a proper MatMul replay.

### 2026-12-15 02:41:50 · agx · A working localization method in optimized MatMul
python3 agx/scripts/fma_sign.py build then archive check. Add fneg on one addend or multiplicand or all of each, retaining all casts and registers in the IR. See agx/raw/sign-pilot.csv.

Next — Test all 64 sites independently. Check if those exact bytes reconstruct the whole all-addend body and compare its arithmetic on PR58 replay against a separate model.

### 2026-12-15 02:43:00 · agx · All 64 MatMul addend positions found
python3 agx/scripts/fma_sign.py build full then archive check full. Align the 128 single-site main sections with stock-exact. Check the union of changed offsets against the combined sign marker. See agx/raw/sign-all.csv.

Next — Validate a logical map from K-pair and tile position to AIR site and archived sign field using replay with six binary-coded addend subsets. Keep original profile archives isolated.

### 2026-12-15 02:43:56 · agx · PR58 sign marker sanity case
python3 agx/scripts/fma_replay.py build then run pilot. Original, direct, MSL and sign-altered control in one aligned 64 × 8 × 64 dispatch with a single odd K component set to one. Repeat for all four components. Keep mismatching control trials separate under agx/raw/fma-trials.

Next — Run the six code subsets, independent held-out group and individual sites, product controls and rounding-sensitive matrices.

### 2026-12-15 02:44:44 · agx · Recover AIR index from tile and K coordinates
python3 agx/scripts/fma_replay.py run. Use six subsets selected by site-number bits. Read candidate.bin ±1 on four synthetic odd-input fixtures and recover the changed site per matrix element.

Next — Check held-out groups, product and rounding controls with that formula and independently compare archive bytes. Extend to multiple workgroups and K segments.

### 2026-12-15 02:45:29 · agx · Held-out replay and native reconstruction
python3 agx/scripts/fma_attribution.py validates the tile formula via all six code bits and independent product, sign and rounding markers. It reconstructs 8 complete archive main sections from the 64 isolated bits in memory. See agx/raw/fma-site-map.csv and fma-site-replay.csv.

Next — Test unseen partial tiles and the next K segment. Try mapping the same transformations backward to actual upstream WinMac GFX10 and DXIL in a private compiler.

### 2026-12-15 02:46:13 · agx · Generalization to unseen tiles and K segments
python3 agx/scripts/fma_extend.py build then run check. Test 80×264×72, K pairs 4, 37, 126, 129, 131, and five held-out controls. See agx/raw/fma-held-replay.csv.

Next — Consolidate the conversion and native milestones. Attribute the 64 sites to DXIL and native input through the existing private WinMac emitter.

### 2026-12-15 02:47:41 · agx · Native attribution milestone
python3 agx/scripts/cv_audit.py plus fma_attribution.py and fma_extend.py check. See NATIVE-FMA.md, agx/README.md and REPRODUCE.md for sources and all command groups.

Next — Switch to cross-stage attribution. Use native decoding and tagged WinMac to identify RDNA operations and corresponding DXIL sites. Check measured-workload MatMul shape coverage separately.

### 2026-12-15 02:49:30 · msc · Locate packed MatMul operations in decoded input
Install msc/src/locate.rs in the private demand tree as an example. Run cargo run --offline -q -p winmac-shader --example locate -- with the MatMul container. See msc/raw/fma-locate.csv and fma-locate2.log.

Next — Instrument only an isolated WinMac copy between container decode and range analysis. Toggle a packed addend sign and verify the decoded instruction structure before lowering from scratch.

### 2026-12-15 02:50:31 · msc · Marker survives from GFX10 through native code
python3 msc/scripts/markers.py prepare emit then convert archive on GPU. Private compiler uses the local decoder to verify only NEG_LO or NEG_HI for the third source changed before range analysis. The MSC utility needs device access. First sandbox attempt exited before conversion.

Next — Run remaining 58 individual signs. Require exact decoded field, per-stage use and native identity checks. Replay a marker end to end and compare against the existing logical map.

### 2026-12-15 02:51:30 · msc · Complete GFX10 to native attribution
python3 msc/scripts/markers.py emit convert archive full, python3 msc/scripts/marker_check.py. Each reduction normalizes numeric SSA after removing only the decoded sign. See msc/raw/marker-map.csv and marker-proof.csv.

Next — Replay source-level markers under the PR58 harness and compare archive mains, formula, full buffers and guards. Confirm portability to a different aligned shape or tile transformation.

### 2026-12-15 02:52:25 · msc · Source-level marker replay
python3 msc/scripts/marker_run.py build then run check. Twelve input-level mutations including all six code groups × five K pairs in an 80 × 264 × 72 dispatch, same PR58 executable. Compare exact outputs and saved archive bodies with the previous coordinate study.

Next — Check whether marker fields survive alternative lowering choices and loop-unroll hints. Discard any matcher where a known control disagrees.

### 2026-12-15 02:53:25 · agx · Sign signatures across alternative MatMul builds
python3 agx/scripts/fma_panel.py build then archive check. Compare every addend-negated AIR against the corresponding baseline, four with unroll and six without. Record candidate intersections in agx/raw/fma-panel.csv.

Next — Inspect per-site sign perturbations after unroll. Fit a restricted width distinction across independent contexts without treating it as a full disassembler.

### 2026-12-15 02:55:10 · agx · Evaluate replication with independent sign changes
python3 agx/scripts/fma_repeat.py build then archive check. Counts from 118 independently perturbed variants, with all 64 for stock-exact-tile2. Inspect agx/raw/fma-replicas.csv and fma-layouts.csv.

Next — Explain the six unrolled exceptions by local insertions and mixed length forms. Test a probable branch displacement with synthetic kernels after consolidating the cross-stage results.

### 2026-12-15 02:59:22 · agx · A displacement model from the five four-byte expansions
Fit the scattered bits to the distances to two repeated loop headers and a common exit. python3 agx/scripts/distance.py agx/artifacts/corpus/loop1.bin replay/artifacts/current.metallib.archive.bin. Test independently with python3 agx/scripts/distance_test.py run short using the study harness and bounded modular loops.

Next — Check longer and nested loops, use the decoded distances to validate all 128 archived replicas and then hold-out subsets.

### 2026-12-15 02:59:52 · agx · Nested and long loop hold-outs
python3 agx/scripts/distance_test.py run long nested. Compare each predicted end with the control token byte positions in agx/raw/distance-{long,nested}-edges.csv.

Next — Hold out large bodies. Check the model against mixed-sign insertions and censuses across WinMac archives.

### 2026-12-15 03:00:37 · agx · Reconcile the full unrolled marker including distance carries
python3 agx/scripts/distance_test.py run verylong and python3 agx/scripts/fma_reconcile.py check pilot. Align insertions, shift predicted targets and verify every remaining byte and fixed field against the independent all-site compile.

Next — Check twelve independent subsets including +4 through +20 expansion, and reject corruptions. Check more compiler bodies without inferring full disassembly.

### 2026-12-15 03:02:22 · agx · Distance and product controls on 131 complete RT mains and one MatMul
python3 agx/scripts/fma_reconcile.py build, then archive check for 12 held subsets. python3 agx/scripts/distance_audit.py verifies saved outputs, independent header and exit offsets, 65 product controls and corruption rejection. See agx/raw/distance-{rt,matmul,mul}.csv and fma-distance.csv.

Next — Document PC-distance masks, cross-stage mapping and measured inner spans, commit. Follow up with real-frequency shape replay including unaligned and small kernels.

### 2026-12-15 03:03:53 · agx · Cross-stage and distance analysis saved
Rechecked marker_check, marker_run check and fma_reconcile check from saved results. See NATIVE-FMA.md and BRANCHES.md. Tools touch no working compiler and never execute edited branches.

Next — Switch to replay. Join the preserved matrix/frequency.csv with native-abc/bench.m and test the real distribution of dimensions using synthetic data and the tagged compiler.

### 2026-12-15 03:05:56 · replay · Join actual dimensions and the three current compiler inputs
python3 replay/scripts/shapes.py inputs emit. Hash-check preserved native-abc sources and frequency.csv, import into the ignored replay work area. Use stock, signed, tagged and disjoint-scope WinMac compilers. Check all four DXIL outputs for the first shader against earlier MatMul studies.

Next — Run PR58 conversion for six distinct new programs. Determine if the two smaller variants suffer extra Wave64 overhead. Test stock AIR and fixed-trip loop recognition.

### 2026-12-15 03:07:02 · replay · Three compiler paths reach the two smaller layouts
python3 replay/scripts/shapes.py convert passes. Reuse PR58 converter validation and stock_demand from the untouched MSC libraries. See replay/raw/shapes/conversion.log. Inspect dx.op.barrier modes and AIR loop calls.

Next — Measure non-aligned and N=3 variants with the ABI-preserving native-abc bench and strict archive check. Test a controlled reduction in LDS rendezvous only after validating access phases.

### 2026-12-15 03:08:53 · replay · Five-way hardware pilot with captured dimensions
python3 replay/scripts/shape_bench.py build then pilot. Pinned native-abc bench with the PR71 strict archive helper. Fresh scalar and RGBA texture descriptors, same root, dense finite inputs in separate ranges of shared A/C. See replay/raw/shapes/pilot/. Call metal from the toolchain PATH because xcrun metal resolves a stub.

Next — Add matched direct AIR with explicit row-tail, narrow three-column and descriptor ABI guards. Run the complete dimension set and both resource layouts before interpreting deltas.

### 2026-12-15 03:10:07 · direct · Direct AIR reaches all three matrix contracts
air/scripts/py direct/scripts/tails.py reuses our existing direct AIR arithmetic, redirecting inactive A rows, predicating each output row and loading exactly three B/C components for R16. python3 replay/scripts/shape_bench.py six. One and three chained calls, finite random, integral and special values.

Next — Verify the complete 68-shape distribution with both allocations. Separate the binding path from arithmetic by supplying direct AIR the same MSC heap and then actual textures.

### 2026-12-15 03:11:00 · replay · Matched six paths on the full recorded distribution
python3 replay/scripts/shape_bench.py full split then python3 replay/scripts/shape_check.py full split. The reversed schedule also switches to independent A and C allocations. See replay/raw/shapes/{full,split}/{checked.json,medians.csv,weighted.csv}.

Next — Build and compare direct AIR using the actual heap and texture IDs to isolate the three-column cost. Keep the same number of threads, dispatches and output model.

### 2026-12-15 03:11:16 · direct · Select two end-to-end binding controls
Reuse the direct AIR arithmetic and the shape pilot for a pointer-in-heap and texture-in-heap experiment. Model buffer 0 as 24-byte entries, buffer 2 as root words with the table offset at dword 4, slot 3 as a device pointer.

Next — Prepare both entry ABIs from the authored AIR alone. Test strict pipeline creation with the existing loader, then compare synthetic outputs and timing.

### 2026-12-15 03:12:48 · direct · Hand-authored AIR reads the live replay heap and texture views
air/scripts/py direct/scripts/heap_gemm.py then python3 replay/scripts/shape_bench.py binding and python3 replay/scripts/shape_check.py binding. No MSC or linked library templates in these variants. Root+16 points to the table offset. Buffer 0 entries are 24 B, with a pointer at 0 and a texture at 8. Test read-write textures with and without explicit pre-read texture fences.

Next — Test complete dimensions and both layouts on these additional ABIs, then use the same controls on real 8×8 MSC AIR to separate texture fences from LDS synchronization.

### 2026-12-15 03:13:22 · direct · Matched direct heap results on every retained shape
python3 replay/scripts/shape_bench.py heapall heapsplit followed by python3 replay/scripts/shape_check.py heapall heapsplit. Regenerate the independent heap pointer, texture and explicit texture-fence arms. Verify all retained outputs and hashes.

Next — Finish the dimension and ABI report. Then switch to AIR experiments on smaller groups. Isolate the contributions of texture fences, repeated R16 access and conservative split-wave barriers.

### 2026-12-15 03:14:44 · replay · Reproducible per-layout and frequency-weighted comparison
python3 replay/scripts/shape_check.py pilot six full split binding heapall heapsplit and python3 replay/scripts/shape_table.py. Cross-check outputs, frequency weights and every module before saving SHAPES.md.

Next — Switch to AIR. Test read-only handle fences on the two new 8×8 layouts with separate and shared-range controls, then split out LDS effects.

### 2026-12-15 03:16:27 · air · Separate input fences and output fences in translated AIR
python3 air/scripts/shape_sync.py build then fence fence-rev. No other edits. Strict native identity for all three id controls. Compare the same six dimensions with 11 rotated trials × 40, chained and exceptional controls. See replay/raw/shapes/fence{,-rev}/medians.csv.

Next — Switch to WinMac. Qualify the two typed read-only operands through existing checked table provenance, try actual DXIL SRV annotations and measure the MSC result with the original heaps.

### 2026-12-15 03:17:43 · msc · Qualify read-only typed handles before DXIL
python3 msc/scripts/readers.py install prepare then convert check. Private compiler reuses the checked single-table graph and excludes every written slot and unsupported memory effect. Classify only typed, noncoherent loads with immutable and disjoint input bindings. Preserve the original root and runtime.

Next — Check the access argument separately, compare SRV against original and AIR ablations in hardware, census the returned modules on other hashes.

### 2026-12-15 03:18:43 · msc · Input-only SRVs reproduce the measured benefit before MSC
python3 msc/scripts/reader_test.py build then srv srv-rev native. Change just the final AIR input read flag 3 to 0 on the no-input-fence copy and compare the resulting mains. Source qualification in readers.inc. Timings in replay/raw/shapes/srv{,-rev}/medians.csv.

Next — Finish the 770-program proof census and measure the next limiter without broadening alias assumptions. Design negative guard controls for partial views and compute legality.

### 2026-12-15 03:19:19 · msc · Reach of the narrow typed-load proof
python3 msc/scripts/reader_census.py. Compare each returned module with the saved scope-off SHA and recompile both arms where different. Save changed pairs to msc/artifacts/reader-panel/.

Next — Compile the other 12 changed pairs without dispatch and check MSC fence accounting, archive identity, width and TG allocation.

### 2026-12-15 03:20:13 · msc · Archive each changed non-matrix pair
python3 msc/scripts/reader_panel.py compile archive review. PR58 converter and strict pipeline lookup on all 24 rooted inputs. See msc/raw/reader-stats.csv and reader-panel.log.

Next — Switch to replay controls. Require a valid, nonaliasing set of actual descriptors and retain the old shader if coverage is missing. Add negative checks to the three-layout harness.

### 2026-12-15 03:21:28 · replay · Reject unsafe texture and allocation combinations at binding time
python3 replay/scripts/shape_guard.py build then run check. In copies of the native-abc harness, check root offsets 0/1248/131072, all six allocations, descriptor content and true single-group overlap. Inject invalid CPU records only. Results in replay/raw/shapes/guard/decisions.csv.

Next — Document typed reader qualification and guard results as a milestone. Then inspect 8×8 LDS barriers for a layout-independent rule and measure marginal value on SRV.

### 2026-12-15 03:22:21 · msc · Typed SRV milestone recorded
Rechecked reader_test native, readers check, binding guard output and strict archive accounting. Report in READERS.md and reproducible commands in REPRODUCE.md.

Next — Move to the smaller 8×8 split-wave LDS barriers. First identify which WinMac lowering inserted them. Prove domains of writes and reads before testing a controlled reduction on a copy.

### 2026-12-15 03:23:54 · msc · Trace split-wave decisions in the source CFG
python3 msc/scripts/phase_build.py build trace. The private lowerer records all DS sites, source offsets, block exits, alignment with split_wave_barriers and convergence. Re-emitted SRV DXIL matches byte for byte. See msc/raw/phase{0,1,2}.txt.

Next — Switch to AIR. Check the actual read/write address functions across 64 lanes × four inner iterations, verify epochs and then ablate intermediate barriers and placement independently.

### 2026-12-15 03:25:13 · air · Exhaustive address and path model for one 8×8 tile
python3 air/scripts/phase_ir.py. Evaluate the actual typed AIR address and conditional store guards for each local ID, both induction phis and four trips. Explore every branch choice between the first barrier and the read-only loop. Retain air/raw/phase-{1,2}-addresses.csv.

Next — Ablate seven between-write barriers and the inner repeated placement separately. Apply the existing selector only to the effect-free inner body. Compare full matrices, multiple K tiles and negatives.

### 2026-12-15 03:25:55 · air · Barrier minimization did not transfer the unroll win
python3 air/scripts/phase_lds.py build then phase phase-rev. One arm removes the seven between-store barriers. Another places the ninth in the preheader. Combine both and optionally hint factor two or four. 11 rotated trials × 48 dispatches.

Next — Validate multi-K overwrite and second segment. Check candidate native loop spans and count hardware barrier windows. Determine whether work per group affects unrolling.

### 2026-12-15 03:26:21 · air · Many-tile and native checks of phase experiments
python3 air/scripts/phase_extra.py native phase-k phase-check. Compare arrays for 1,920 chained and stress probes plus 36 more K trials. K28 to K520, including second and third segments and a skipped slice. See replay/raw/shapes/phase-k/medians.csv, phase-check/checked.json and air/raw/phase-native.csv.

Next — Use the exhaustive address check to test all 48 LDS guards, going beyond the previous ten. Separate cleanup alone and format-qualified narrowing. Do not pursue generalization if the hardware gain is absent.

### 2026-12-15 03:27:51 · air · Removing all 48 proven LDS checks changes the result
python3 air/scripts/phase_bounds.py build, then bounds bounds-rev. Verify 16 store guards at 64 coordinates and 32 read guards over 256 coordinate/iteration pairs per guard. Compare a cleanup-only control, all 48 guards, format tests, clamps and combinations. See replay/raw/shapes/bounds{,-rev}/.

Next — Develop a conservative generic finite-domain proof using physical group dimensions and exact loop induction. Keep original barriers and format handling. Test original tagged MatMul across all three layouts, larger K and negative cases.

### 2026-12-15 03:29:31 · air · Conservative partial evaluation at fixed group geometry
python3 air/scripts/lds_bench.py build after direct setup. lds.py obtains the local-id parameter from AIR metadata and bounds constant-increment self-loop phis. Enumerate modular integer domains with independent operands, refuse unknowns, unsafe shift flags and large domains. Fold only universally true unsigned bounds.

Next — Check actual GPU medians and use adversarial inputs to test rejection of out-of-range addresses, induction edge errors and unsupported arithmetic. Compare native spans.

### 2026-12-15 03:32:00 · air · Full range proof on the original shaders
python3 air/scripts/lds_bench.py lds lds-rev lds-wide lds-wide-rev native. Compare raw, tagged and SRV, holding all barriers fixed. Timings in replay/raw/shapes/lds*/medians.csv. Native spans in air/raw/lds-native.csv.

Next — Test malformed induction, out of bounds and device negatives. Then implement pre-DXIL if feasible.

### 2026-12-15 03:33:48 · air · Synthetic range and refusal tests
air/scripts/py air/scripts/lds_test.py test. Enumerate 675 fixed-seed finite sequences of eq, uge and ugt loops. Exercise undefined and wraparound inputs, branch orientation, OR vs AND exits, flag misuse and invalid metadata. Preserve AIR and four synthetic libraries under air/artifacts/lds.

Next — Run the original and specialized GPU probes and a wrong-shape control.

### 2026-12-15 03:34:05 · air · Device counterexample to total-thread specialization
Build air/src/lds.m and run air/artifacts/lds/probe. air/scripts/py air/scripts/lds_test.py check. Record address predicates for 8×8, 16×4 and a deliberately mismatched specialization with no indirect access. Each strict archive stored under air/artifacts/lds.

Next — Measure the larger aligned PR58 dispatches. Compare strongest source and AIR stacks.

### 2026-12-15 03:35:00 · air · Aligned K up to 1,536 with all 48 checks accounted for
python3 air/scripts/lds_bench.py aligned. Reuse run_scoped.py and STUDY_DIRECT for lds-view, lds-scope, lds-tag and lds-srv, 64 samples on six CPU-reference and optionally five differential PR58 fixtures.

Next — Control the pointer baseline drift and isolate range vs cleanup vs loop hint.

### 2026-12-15 03:36:22 · air · Control baseline drift and isolate the loop hint
Reverse six-fixture order and the pointer pair. Add comparisons of hint only, tagged + range only, and SRV + range only. 80 samples. python3 scripts/verify.py recomputed all library hashes, output comparisons and samples. See replay/raw/summary.csv labels lds-*.

Next — Document the AIR phase and range results and switch to source-level transfer.

### 2026-12-15 03:36:29 · air · Threadgroup proof milestone saved
See LDS.md, linked commands and raw audits. All experimental sources are isolated.

Next — Move to the copied Rust emitter. Verify disabled output identity, native equivalence, coverage and GPU timing before considering any recommendation.

### 2026-12-15 03:38:29 · msc · Find the original guards in the lowering
Inspect emit/lower.rs dword, bitcode.rs Module, shader.rs finish and h{0,2}-tagged.dxil.dis. Both layouts have a false-edge self-loop phi starting at zero, stepping by two until equality with 8 or 16. A second independent iteration guard is ORed into the exit.

Next — Transfer the finite sets into the disposable Rust emitter before serialization and test disabled identity.

### 2026-12-15 03:38:50 · msc · Tagged check elimination before DXIL
python3 msc/scripts/lds_build.py install prepare. Insert tags in the aligned DS dword builder in a private copy. After lowering, before optimization, bound the SSA value of each live tagged check. Replace only proved comparison uses, including branch conditions, by true. Physical NumThreads enforcement required.

Next — Validate DXIL through DXC/MSC, compare post-AIR and pre-DXIL proofs, scan the retained compute corpus.

### 2026-12-15 03:39:22 · msc · The six marked modules survive DXC and MSC
python3 msc/scripts/lds_build.py convert uses the recovered PR58 converter and original bindings. Inspect rooted .dxil.dis and -typed.original.ll in replay/artifacts/shapes/. See msc/raw/lds-convert.log.

Next — Scan the 770 with unchanged compiler and compare end-to-end outputs.

### 2026-12-15 03:40:19 · msc · First source coverage and comparison with AIR
python3 msc/scripts/lds_census.py scan and python3 msc/scripts/lds_device.py compare. Compare against prior 770 reader profile hashes, rebuilding every changed shader with the pass disabled. Normalize byte/word units of the independent AIR proofs.

Next — Audit final written DXIL and native results, plus replay correctness.

### 2026-12-15 03:40:36 · msc · Rust transfer produces equivalent matrix results
python3 msc/scripts/lds_device.py ldssrc ldssrc-rev native ldsstress. 9 × 32 trial pairs, output validation on exceptional numbers, tails and multiple segments, native main comparison.

Next — Run 68 shapes both orders and validate the 81 changed final modules with DXC and MSC.

### 2026-12-15 03:41:17 · msc · 68-shape source and AIR ablation
python3 msc/scripts/lds_device.py ldspanel ldspanel-rev. Rotated 7 × 32 samples for nine implementations, all dimensions, split buffers and exact NumThreads. See replay/raw/shapes/ldspanel*/weighted.csv.

Next — Now audit the 81 changed pairs without replaying any unknown binding. DXC helper is Disassemble, not a formal validator.

### 2026-12-15 03:42:46 · msc · All changed modules through strict archive lookup
python3 msc/scripts/lds_panel.py prepare archive review. Disassemble DXIL and use MSC via the extracted PR58 bridge. Compile and reload strict PSO for each exact group. No dispatch. See msc/raw/lds-{final,impact}.csv.

Next — Build GFX10 controls including external addresses, underflow, wrapping addition, disjoint writes and out-of-bounds behavior.

### 2026-12-15 03:43:52 · msc · GFX10 guard controls built
python3 msc/scripts/lds_controls.py build. Emit two synthetic Wave64 programs with a 512-byte allocation, explicit barrier, fully initialized interior, out-of-range write, eight per-thread reads and dynamic byte addresses.

Next — Run device and independent oracle including guard records.

### 2026-12-15 03:44:20 · msc · Mixed-address GFX10 controls survive execution
python3 msc/scripts/lds_controls.py convert device, then check. Pinned original and optimized PSOs for 64 and 128 threads. Ramp, reverse, boundary and seven seeded random address vectors per PSO, guard record per dispatch.

Next — Separate MSC and final-compiler redundancy on unchanged native pairs.

### 2026-12-15 03:45:11 · msc · Localize redundant proofs to compiler stages
python3 msc/scripts/lds_attribution.py. Compare complete typed text in 81 pairs, plus copies passed through Apple simplifycfg alone or instcombine,simplifycfg,dce. Diff R16 archived mains by even halfwords. See msc/raw/lds-stage.csv.

Next — Record code, profile assumptions and replay coverage. Switch to the independent Gather workload.

### 2026-12-15 03:46:09 · msc · Emitter bounds milestone and audit
python3 scripts/lds_audit.py. See LDS.md, scope requirements, exact commands and local prepared controls.

Next — Switch to rt. Identify a tractable stage in the seven Gather inputs and build a bounded execution test with a CPU reference if possible.

### 2026-12-15 03:48:16 · rt · Select a texture-fed Gather region
Inspect seven typed Gather inputs with rt/scripts/traversal.py and review previous compiler-next, compiler-screen and LARP legacy tests. The highest-ranked Gather 776d has a 404-line block starting at %1719 with three phis and one exit. Retain the intervening 400 instructions.

Next — Build synthetic local scalar, texture and table inputs using the original AIR kernel signature. Keep every live output observable and compare against host arithmetic before comparing candidate edits.

### 2026-12-15 03:49:32 · rt · Retain all 400 AIR instructions and 3D samples
python3 rt/scripts/gather.py. Guard by input SHA. Verify all incoming SSA values, bitcast aliases and all 14 fixed offsets into the two 4 KiB buffers. Emit a pinned 8×4 wrapper and a separate host module with calls to implement sampling.

Next — Create seeded nonconstant 3D textures, coordinate and arithmetic fixtures and verify against CPU.

### 2026-12-15 03:50:22 · rt · CPU oracle and 3D texture fixtures
clang++ -std=c++17 -O2 -ffp-contract=off rt/src/gather_cpu.cpp rt/artifacts/gather/host.ll -o rt/artifacts/gather/cpu. Run with output folder and 32768. Clamp edges using independent nearest or eight-point equal-weight samples. Inputs and reference words in rt/artifacts/gather/.

Next — Run baseline with strict pipeline lookup and compare flags and all floating results.

### 2026-12-15 03:51:57 · rt · First 3D-sampling device reference and negative controls
python3 rt/scripts/gather_run.py run gather0 0123456 original. Strict archive hits, 32,768 lanes and 16 words per lane, 12 samples × 8 dispatches, 256 sentinel bytes. See rt/raw/gather0/.

Next — Model denormal mode explicitly and compare bitwise GPU controls. Test exact exponent predicate alternatives and a negative control on this region.

### 2026-12-15 03:52:27 · rt · Change only host arithmetic to flush denormals
python3 rt/scripts/gather_host.py build gather0. Apple SDK fenv.h FE_DFL_DISABLE_DENORMS_ENV active only during each table evaluation. Assert all data, addresses and textures byte-identical to the previous pack. Keep both result sets.

Next — Use GPU differential testing for exponent predicates and independently test each candidate including signed zero and signaling NaNs.

### 2026-12-15 03:53:50 · rt · Compare exponent tests on texture-bearing arithmetic
python3 rt/scripts/gather_edit.py. gather_run.py run gather1 0123456 original ftz shift mag drop, then gather2 in reverse. Change the 46 masks in the block plus one incoming predicate. FTZ uses ordered comparison to zero. Shift tests unsigned (word << 1) < 2^24. Negative controls compare only signless zero or eliminate checks.

Next — Validate all binary32 encodings on a controlled device probe. Quantify texture ordering with identical inputs and preserved lanes.

### 2026-12-15 03:55:25 · rt · Stage comparison for exponent alternatives
Compare gather1 and gather2 bodies.csv. Retain a separate failed test removing the 47 comparisons.

Next — Switch briefly to AIR controls. Stream every FP32 word through the FTZ predicate and complete WinMac round-trip programs. Then return to texture scheduling.

### 2026-12-15 03:55:38 · air · Streaming all-bit controls pass a pilot
python3 air/scripts/sweep.py build pilot. Independent CPU comparison of loaded exponent predicates and four complete WinMac/direct f32→half→f32 programs in 4,194,304-word batches. See air/raw/sweep-test.csv.

Next — Run the remaining full domain as one contiguous sweep with per-batch logs.

### 2026-12-15 03:56:23 · air · All binary32 patterns, six strict pipelines
python3 air/scripts/sweep.py full then check. Audit consecutive first and last IDs in 1,024 chunks and their outputs against an independent Python struct half conversion. Readback comparison was on every word with a CPU half cast or integer predicate and 64 guards each. See air/raw/sweep-all.csv and air/artifacts/sweep/sweep-all/.

Next — Return to Gather. Test texture ordering with matched addresses, guards and exact GPU output.

### 2026-12-15 03:57:57 · rt · Gather scheduling controls prepared
python3 rt/scripts/gather_order.py build. Enumerate all 32,768 addresses for six formula permutations, preserve the verified 400-instruction text. Reverse, swap axes, scramble groups and Morton interleave preserve each 8×4 group and lane. Rotate changes lane order within a group. Scatter breaks the groups as a control only.

Next — Measure both orders, including a constant-texel control that isolates scattered scalar-record access.

### 2026-12-15 03:58:24 · rt · Separate group and lane address locality
python3 rt/scripts/gather_order.py order order-rev, 12 trials × eight dispatches. Controlled whole-group and membership-breaking permutations on five identical datasets.

Next — Probe half-result and explicit texel loads. Qualify with negative cases including linear filtering. Check the order result across input layouts.

### 2026-12-15 03:59:16 · rt · Texture result and address substitutions
rt/scripts/gather_views.py types build. Compile gather_types.metal against the local SDK and use those exact intrinsic signatures. Reuse any identical declaration already present in the module.

Next — Test both orders against original including trilinear input as a deliberate counterexample.

### 2026-12-15 03:59:39 · rt · Texture view device results
python3 rt/scripts/gather_views.py gviews gviews-rev. Same sampler and resources. Compare a half result + extension and a 32³ explicit point read. CPU comparisons in the original fixture and device-to-device tests here.

Next — Capture raw samples to distinguish downstream rounding from equality at the fetch. Extend group scheduling to nontrivial tile layouts.

### 2026-12-15 04:00:34 · rt · Agreement precedes the arithmetic
python3 rt/scripts/gather_samples.py build device check. Read 16 raw components from five texture samples per lane before subsequent arithmetic. Independently reconstruct voxels on the CPU from the fixture files. See rt/raw/gsamples/samples.csv.

Next — Classify rounding, add a wider-format control and recheck locality across changed layouts.

### 2026-12-15 04:01:25 · rt · Raw filtered results have a tie pattern
python3 rt/scripts/gather_samples.py check and compare integer table values, exact eight-point means and struct half conversion. See rt/raw/gather-rounding.log.

Next — Negate all stored half texels and test wider and normalized formats to constrain interpretation.

### 2026-12-15 04:01:52 · rt · Counterexamples to half sampling on wider formats
python3 rt/scripts/gather_formats.py build negative wide unorm check. Use mirrored RGBA16Float, perturbed RGBA32Float nearest and RGBA8Unorm nearest and linear. All CPU upload formats explicit. See rt/raw/gather-formats.csv.

Next — Try a true 8×4 input layout and periodic tiling. Then close the isolated sample study.

### 2026-12-15 04:02:40 · rt · Six layouts over identical texture footprints
python3 rt/scripts/gather_layout.py build glayout glayout-rev. Permute whole scalar records and expected words together. All 32³ addresses used exactly once per texture. 14 rotated samples. Compare each 16-word result with the first retained device baseline under the same permutation.

Next — Audit the saved experiment and proceed to direct backend reuse for LDS and conditional execution.

### 2026-12-15 04:03:26 · rt · Gather scheduling and texture audit saved
python3 rt/scripts/gather_audit.py. Reconstruct scores, repeated native bodies, CPU expectations, format and address controls. See GATHER.md and REPRODUCE.md.

Next — Switch to direct. Reuse the existing WinMac control programs for true shared accesses and the explicit barrier, retain the reference for all unsupported semantics.

### 2026-12-15 04:08:38 · direct · Symbolic module escape before DXIL
Hypothesis — the existing live control-flow plan can be reused. python3 direct/scripts/module_build.py install controls matrices builds a private study-lds copy, asserts against the bitcode writer and returns a text payload via the existing result slot. First attempt assumed one lowering. Three attempts appeared in direct/raw/module-attempts.log, so each payload now follows the actual selected candidate.

Next — Translate this bounded set of operations to independent AIR. Separate inline b0 plus trailing SRV from indirect b0.

### 2026-12-15 04:11:02 · direct · Direct AIR emitted for both host layouts
Test a single backend over all live graphs. air/scripts/py direct/scripts/ssa.py controls matrices >direct/raw/module-pack.log. LLVM verify and independent packaging, indirect root b0 on controls and inline b0 with trailing t255 on matrix replay.

Next — Run python3 direct/scripts/ssa_test.py device first and only proceed to the larger replay after matching controls.

### 2026-12-15 04:11:24 · direct · First shared-memory GPU matches without MSC
python3 direct/scripts/ssa_test.py device. Used the retained indirect-root probe, exact PSO geometry, ten address patterns per program and strict archive hits. Also air/scripts/py direct/scripts/ssa.py clean >direct/raw/module-clean.log for separate standard-LLVM controls.

Next — Try the full captured matrix programs and their matched hand and MSC references with diagnostic shapes and independent outputs.

### 2026-12-15 04:12:03 · direct · Retained matrix shaders execute via the symbolic backend
Pilot ssaPilot. shape_bench.run on diag(), 15 variants, split=True, 7 trials of 32, modes 0/1/5, chains 1 and 3. shape_check.audit checked saved CPU and device arrays and archive hashes.

Next — Extend to 68 layouts and reverse the variant order. Test nonzero K segments and harder exceptional patterns with PR58. Keep direct tiled references distinct from translated code.

### 2026-12-15 04:13:00 · direct · 68 layouts show no material MSC bypass gain
shape_bench.run ssaFull and ssaReverse. 8 variants × 68, independent views, 7 rotated trials × 32. Weighted medians in replay/raw/shapes/{ssaFull,ssaReverse}/weighted.csv. Equal high-level lowering including flags.

Next — Audit PR58 segment and edge comparisons started as ssaLong and ssaEdge. Lab test view specialization independently before generalizing.

### 2026-12-15 04:14:10 · direct · K segments, exceptions and matched archived regions
python3 direct/scripts/ssa_runs.py long and python3 direct/scripts/ssa_audit.py. Guarded PR58 variant including all six K segments, half input/output sentinels, 5 placeholder edge cases. Count all DXIL call names vs live graphs, 6 selected AIR call classes, archive hashes, established branch and sync windows.

Next — Test tagged texture formats on direct SSA, add a rejection suite before wider coverage. Then screen the retained HairOnly inputs.

### 2026-12-15 04:15:54 · direct · Controlled typed-view ablations
air/scripts/py direct/scripts/ssa_views.py make viewDiag viewRev. Guard contract of half views, cleared high two flag bits, no aliasing and fixed groups. Ablations t flag, h widened-half grid, r scalar output, p bounded SRV pointer, f no product fence only on this known workload.

Next — Run the full profile, segments and stress before pitching a proof. Check high-bit failure and unknown op rejection. Investigate product dependence for the direct experiment.

### 2026-12-15 04:16:53 · direct · View specialization confirms a product-fence lead
air/scripts/py direct/scripts/ssa_views.py viewFull viewLong and compare via direct/scripts/ssa_audit.py. Test width is a binding precondition. Product-fence ablation kept out of PR58 controls.

Next — Implement a data-independent CPU slice over all branch conditions, resource indices and typed addresses. Demand an exact read-before-write pair and unique owner at every written address. Reject unknown bindings and mutations.

### 2026-12-15 04:17:40 · direct · Split the output proof from data-dependent input loops
Screened SSA dependency closure for typed handles, addresses and every branch over h*-both.ssa. Whole-program static dependency on R16 reaches 18 texture reads. Restricting coordinates to writable views still reaches 12 via earlier conditional branches.

Next — Find the common dominator, prove a closed acyclic suffix, and evaluate its integer address slice with identical incoming phi values. Validate both success and forced collisions.

### 2026-12-15 04:18:56 · direct · Exclusive output on the retained dispatch set
air/scripts/py direct/scripts/owners.py. Find common dominator of every read-write typed effect, reject cycles in its suffix or an unordered pair. Evaluate the integer slice over every potential invocation starting there. Only equal phi alternatives, group, lane and immutable constants accepted.

Next — Test collision, taint, binding and size mutations. Connect accepted dispatch keys to a prechecked variant and run the fallback as well.

### 2026-12-15 04:20:27 · direct · Reject unsafe graphs, find context-dependent library hashes
air/scripts/py direct/scripts/owners_test.py negatives build. Added graph mutations, collisions and invalid binding checks. Build attempted exact regeneration of each original experimental library separately.

Next — Regenerate with independent LLVM contexts, compare canonical AIR and strict archive bodies, and bind the selector to fresh hashes.

### 2026-12-15 04:20:59 · direct · Isolated repeat builds agree
air/scripts/py direct/scripts/owners_test.py build. Each program uses an independent LLVM context. Compare original generated source, then normalized cleaned LLVM and two separately generated byte strings in a fresh context.

Next — Run owner_dispatch.py device check. Reopen the strict archives and compare with the original experiment.

### 2026-12-15 04:21:21 · direct · GPU selector backed by finite ownership evidence
air/scripts/py direct/scripts/owner_dispatch.py device check view. Guard the six allocations, format and metadata, root, PSO, grid and actual parameter words against exact tested keys. Compare against current and tagged fallback on every case.

Next — Save a report separating conditional specialization from backend choice. Next investigate the more complex lighting program, keeping the owner proof specific to these valid inputs.

### 2026-12-15 04:22:38 · direct · Live graph and guarded direct backend saved
See SSA-AIR.md for commands, matched profiles, a negative shared-context result and device-backed specialization. Checked report links and git exclusions. All generated payloads, selectors and hashes stay in ignored locations.

Next — Continue direct analysis on HairOnly. Screen actual resource bindings, unsupported effects, math, wave and texture operation sets. Keep existing matched lighting variants as the fallback.

### 2026-12-15 04:24:08 · direct · HairOnly and companion live graphs match DXIL call inventories
python3 direct/scripts/light_graph.py uses the same private live adapter on both retained mask lighting containers. Created missing disassembly via msc/artifacts/dump replay/artifacts/A-nohair.dxil with DXC_LIB as in convert.py. Compared all call multisets and described their constant arguments.

Next — Extend the experimental emitter only for the observed contracts. Check arithmetic and address semantics against the AIR references before GPU replay.

### 2026-12-15 04:26:36 · direct · Lighting subset lowered to AIR
air/scripts/py direct/scripts/light_air.py hair-2 nohair-0 hair-0 builds independent libraries, each in its own context. Compare resource annotations, offsets, special operations and static call counts against the existing typed references. Source in direct/scripts/light_air.py.

Next — Test strict archive creation with 8×8 and 4×8 groups. Check canonical outputs, counters and topology through the PR68/71 runner.

### 2026-12-15 04:26:55 · direct · Direct lighting pipelines accepted
msc/artifacts/archive-panel TX 8 1 replay/artifacts/light-NAME.metallib for 8 hair-2, 4 nohair-0 and 8 hair-0. Extracted all three with agx/scripts/extract. Logs direct/raw/light-{compile,extract}.log.

Next — Start with the original PR68 fixture and its invariant checks before multi-light and broader timings.

### 2026-12-15 04:27:10 · direct · First complete HairOnly direct execution verified
python3 replay/scripts/run.py ssalight0 hair-v2 light-hair-2 8 center. Reuses PR68 runner with PR71 controls and exact 8×8 launch. Inspect replay/raw/ssalight0/center.log and saved canonical planes.

Next — Exercise both lighting variants and empty companion, multi, full, scattered, edge and corner. Reverse the order and separate cleanup effects.

### 2026-12-15 04:28:08 · direct · Lighting and NoHair pair complete
python3 replay/scripts/run.py with 112 samples per path. ssalight2 hair-v2 vs light-hair-2, ssalightN A-nohair vs light-nohair-0 empty, ssalightA A-hair vs light-hair-0, ssalightBack reversed two-slot. Full, multi, center, scattered, corner, edge.

Next — Factor the bypass and cleanup independently, compare GVN and declarative ABI, and check aggregate invariants. No broad speedup claim.

### 2026-12-15 04:28:59 · direct · Common LLVM cleanup does not explain lighting gain
air/scripts/py direct/scripts/light_variants.py base msc. Run ssalightRaw, ssalightClean, ssalightPair, ssalightDirect via the existing adapter, 120 samples each. Compare unoptimized direct graph, same llvmlite pass list on MSC, and cross-path.

Next — Test identity, CFG-only, GVN-only and isolate sampler indirection and typed pointer changes before attributing the residual difference.

### 2026-12-15 04:29:35 · direct · MSC pass isolation and sampler observations
ssalightId, ssalightGvn, ssalightCfg via replay/scripts/run.py on full and multi. Count loads in the independent and reference typed modules. Extract archived mains with agx/scripts/extract.

Next — Match sampler hoisting and evaluate direct buffer-1 dispatch ABI. Screen masked ballot users for a SIMD any/all hook after a controlled hardware test.

### 2026-12-15 04:31:28 · direct · Sampler placement alone gives no clear gain
air/scripts/py direct/scripts/light_sampler.py. Four controls at fixed two-slot graph. Eager root loads, eager direct table, load at use from shared root pointer or bound sampler buffer 1. PR71 already tested a broader combined intervention. Raw ssalightEager, ssalightTop, ssalightLate and ssalightTable.

Next — Test true SIMD any/all vs ballot nonzero with active lanes and early exit. Initial MSL get_mask syntax was rejected, the prior corpus uses uint(ulong(simd_ballot())). Compiled four controls with any_check.py build.

### 2026-12-15 04:31:50 · direct · SIMD probe caught a missing control path
python3 direct/scripts/any_check.py device. Variants 0 and 1 passed. The early-exit variant produced 40 mismatches. Inspected any2.ll, main and input source. A local text substitution had failed to insert the return due to spacing.

Next — Rebuild offline AIR and rerun the four probes. Require actual active-lane outputs and untouched inactive words.

### 2026-12-15 04:32:06 · direct · SIMD reduction controls passed
python3 direct/scripts/any_check.py build device with the Metal toolchain on PATH. MSL any/all vs ballot nonzero or complemented ballot, with and without early returns, 64 lanes each, reopening strict archives.

Next — Count eligible zero-test users in the live graph. Focus on optimizations with material coverage. Also consolidate the lighting evidence.

### 2026-12-15 04:33:45 · direct · Lighting audit and exchange census
python3 direct/scripts/light_check.py check validates 45 pairs, 15 stages, the DXIL inventories and archive identity. Scanned uses of ballot results in hair-v2 and light-hair-2 and inspected PR66/71 hardcoded site groups.

Next — Save the lighting backend milestone. Then test if the repeated two-word publications can be reused without hardcoded sites, after accounting for other barrier obligations.

### 2026-12-15 04:35:22 · direct · Same-block exchange safety plan
Inspected the original and capped symbolic modules. There are 15 within-block duplicate ballot calls on HairOnly at both caps. PR66/71 patches refer to exact DXIL positions. The graph approach can use a previous pair of live SSA masks instead.

Next — Build two controls, preserving all barriers or removing redundant private events only where another group barrier orders every intervening conflict. Check raw outputs and timings before any earlier optimization.

### 2026-12-15 04:38:17 · direct · Duplicate-vote controls
Direct retained graph, exact 64-thread caller. air/scripts/py direct/scripts/light_reuse.py build matches predicates and indices, checks private scratch and escape edges. Save decisions in direct/raw/light-hair-*-sites.csv.

Next — Compare both controls and stock with the PR71 replays and archive captures.

### 2026-12-15 04:38:53 · direct · Apple coalesces most empty vote intervals
python3 replay/scripts/run.py via ssaReuseNo, ssaReuseSafe, ssaReuseA. Recheck 10 pairs with light_check.audit/native. direct/raw/light-reuse*.csv hold stats, replay/raw/ssaReuse*/ retain inputs and planes.

Next — Reverse pair and introduce a private emitter optimization only if benefit repeats, retaining all barriers.

### 2026-12-15 04:39:25 · direct · Reverse-order vote result
python3 direct/scripts/reuse_check.py check includes ssaReuseBack and ssaReusePair. Direct control matched both orders, all six input cases.

Next — Switch to MSC. Tag exact equal ballot predicates in the private compiler, with no shader IDs or removed barriers. Require an exact full 64-thread group and keep disabled code byte-identical.

### 2026-12-15 04:40:56 · msc · Earlier exchange reuse reproduced
python3 msc/scripts/reuse_build.py install prepare. Private emit/lower changes in msc/artifacts/study-reuse. Keep scratch reservations, cyclic barriers, and disable on non-64 groups. Same-block SSA key only.

Next — Convert all five with the existing offline MSC and compare against original and fast-first controls. Add independent synthetic stress.

### 2026-12-15 04:41:28 · msc · MSC passes through both exchange variants
With toolchain on PATH, python3 msc/scripts/reuse_build.py convert. See msc/raw/reuse-convert.log and replay/artifacts/hair-{r2,rp,r0,f2,fr}.*.

Next — Compare the two ways to eliminate the second vote, both orders and joint effects.

### 2026-12-15 04:42:46 · msc · Ballot reuse transfers to MSC and fast-first loses
direct/scripts/reuse_check.py emit check reads direct/raw/emit-reuse*.csv, validates 20 pairs in replay/raw/emit*. Disabled controls match the upstream lighting DXIL. The direct vs MSC pair shares 182 ballots and 329 native group windows.

Next — Exercise changing EXEC in loops against CPU, and check 770 inputs for reach and off/on identity.

### 2026-12-15 04:43:33 · msc · Mask-changing synthetic fixtures assembled
python3 msc/scripts/reuse_test.py fixtures builds distributions where EXEC changes 64 times inside a loop. One or two first reads plus mask count. Private test module reuses native(), prologue and store() from upstream. GFX10 words, decode, form and DXIL in msc/artifacts/waves/rep_*.

Next — Use existing rotating Metal runner for 2,048 label groups versus CPU. Separate lockstep-source test if needed.

### 2026-12-15 04:44:22 · msc · Reuse census
python3 msc/scripts/reuse_census.py scan matches the earlier 770-input reader profile. Changed cases include disabled SHA assertions. msc/raw/reuse-census.csv records all attempts and msc/artifacts/reuse-panel holds pairs. Nine synthetic variants converted via reuse_test.py convert_tests.

Next — Compile and compare the changed pairs on Metal without dispatch. Run synthetic loop oracle now.

### 2026-12-15 04:44:41 · msc · Full changing-mask CPU differential
python3 msc/scripts/reuse_test.py run audit with the existing rotating lock harness and strict archives. C constructs a 64-bit mask each iteration. Python reconstructs the last write per lane independently. msc/raw/reuse/{one,pair,prefix} store inputs, expected, guard words, outputs, log and timing.

Next — Count the final changes in each of the 31 distinct pairs and validate lockstep as a source separately.

### 2026-12-15 04:46:04 · msc · Archive outcomes of earlier vote reuse
python3 msc/scripts/reuse_panel.py prepare archive review via private MSC and strict archive-panel. SHA verification on all DXIL, AIR counts and 62 mains in msc/raw/reuse-final.csv, reuse-impact.csv. python3 msc/scripts/reuse_test.py --branch fixtures adds one native lockstep-source test.

Next — Model the branch result independently and run the fixture. Explain the one identical main.

### 2026-12-15 04:46:52 · msc · Branch reuse and neutral native result
python3 msc/scripts/reuse_test.py --branch convert_tests run audit. C forms each 64-bit EXEC, Python sorts labels and independently hashes two 32-bit halves with the remote lane. python3 msc/scripts/reuse_dead.py checks uses in all 62 AIR modules.

Next — Save reproducible votes report and audits. Explore coverage for larger Resolve and Gather graphs next.

### 2026-12-15 04:47:54 · msc · Vote reuse milestone
VOTES.md and REPRODUCE.md include commands, comparisons, controls, limitations and local raw links. Rechecked all four synthetic cases and perturbations to the direct matcher.

Next — Switch to direct RT selection. Trace representative full Resolve and Gather graph support before deciding between PSO-only coverage and a smaller validated extension.

### 2026-12-15 04:49:35 · direct · Direct RT graph cut and comparison
python3 direct/scripts/rt_graph.py install first review uses private graph split after ordinary cleanup, explicit constant-array records and retained hot_options(0 or 127). DXIL writer remains guarded. Exact root serialization and call inventory compared against rt/raw/series.csv targets.

Next — Export remaining profiles and enumerate call shapes. Add static root checks and typed selection for missing operations.

### 2026-12-15 04:50:15 · direct · All 131 RT graphs match their stage references
python3 direct/scripts/rt_graph.py all review. direct/raw/rt/graphs.csv and direct/artifacts/rt/*.ssa, *.root and *.layout. Captured full layout, including embedded data arrays.

Next — Measure operation coverage and verify how MSC handles dimensional resources and quad gradients.

### 2026-12-15 04:51:15 · direct · RT operation and ABI inventory
python3 direct/scripts/rt_inventory.py writes direct/raw/rt/ops.csv. Inspect matching MSC signatures from rt/artifacts and series. Sampled control points for sampler heap, implicit gradients, 1D views, atomics and texture read-after-write.

Next — Implement ABI-specific selection in an isolated backend. Model buffer dimension, sparse channels and gradients, then compare signatures at PSO creation.

### 2026-12-15 04:53:44 · direct · Image selector, first RT attempt
air/scripts/py direct/scripts/rt_air.py 776d835da5ffa646 9a6eb0b35e956927. Added root validation, sampler heap, dimensions, 2D gradients, RW and typed writes, cube and 3D selection and quad-index ABI.

Next — Check range and alignment of dynamic field addresses, then validate strict PSOs.

### 2026-12-15 04:54:38 · direct · Dynamic Resolve addresses and full graph packaging
Direct RT selector now handles dynamic subrecord offsets on structured reads. Check alignment recursively over constant, multiply, and, add. Invoke air/scripts/py direct/scripts/rt_air.py with 9a6eb0b35e956927 87df99711607dd60 0ae69044bfd15035 d5131e7000dad14f 3a6594961b9247e7.

Next — Load the six strict PSOs without dispatch and compare all call signatures with MSC.

### 2026-12-15 04:55:50 · direct · Six strict RT pipelines
msc/artifacts/archive-panel on the first six rt.metallib files grouped by 8 4 1 and 32 1 1. Logs first-gather.pso and first-resolve.pso. Compare all @air function declarations with the MSC-typed artifacts.

Next — Scale to all 131 compile targets, capture shares and control-flow fields. Add executable fixtures for the new ABI.

### 2026-12-15 04:56:41 · direct · All 131 full RT AIR modules built
air/scripts/py direct/scripts/rt_batch.py build review generates verified typed modules, LLVM cleanup, final text, bitcode-backed libraries and SHA records. direct/raw/rt/build.csv compares exact sets of AIR function signatures.

Next — Load and archive every PSO with the original geometry. Build independent tests for these bindings, gradients, dimensions and texture operations.

### 2026-12-15 04:58:45 · direct · 131 live RT graphs reach strict device pipelines
python3 direct/scripts/rt_batch.py archive review. Reused six existing strict captures then loaded remaining 125 through the same descriptor. Archive SHA, library SHA, geometry, width and static bytes in direct/raw/rt/archive.csv, per-program logs there.

Next — Check native branch displacement candidates and call-count changes. Compare controlled bindings and sample behavior from a shared WinMac module.

### 2026-12-15 04:59:21 · direct · Paired binding fixture source
python3 direct/scripts/rt_fixture.py build then air/scripts/py direct/scripts/rt_air.py rtcase. Same 166-live-instruction graph through Shader::finish, DXIL and symbolic output. Initial converter adapter used parents[2] from a deeper directory and missed the input, now corrected.

Next — Convert and execute against a controlled mip chain with dynamic and static samplers, structured buffers, remote stores, dimensions and guards.

### 2026-12-15 05:00:59 · direct · Complete RT archive and binding controls
python3 direct/scripts/rt_compare.py audit checks source, root, library and archive hashes and signature sets, then counts calls and displacement anchors. rt_fixture.py convert via existing PR converter produced the paired synthetic library.

Next — Execute binding controls, then isolate the differing conversion calls and test only credible mechanisms.

### 2026-12-15 05:01:19 · direct · First paired fixture launch blocked in host
xcrun clang -O2 -fobjc-arc -framework Foundation -framework Metal direct/src/rt_host.m -o direct/artifacts/rt/host. First run direct/raw/rtbind failed Metal validation in the descriptor before dispatch.

Next — Rerun to a new directory, verify all writes and guard words.

### 2026-12-15 05:02:35 · direct · Binding fixture exposes quad-order discrepancy
direct/artifacts/rt/host direct/artifacts/rt direct/raw/rtbind1 rtcase rtcase-rt. Inspect reported lane IDs + FirstbitHi per logical thread and the address arithmetic in rtcase-typed.original.ll. See Microsoft Shader Model 6.6 compute derivatives spec.

Next — Build a y-gradient test to observe the effect on sampling. Exercise original and adjusted mappings against MSC and independent predictions.

### 2026-12-15 05:03:50 · direct · Quad mapping confirmed in binding probe
python3 direct/scripts/rt_fixture.py --vertical build convert. air/scripts/py direct/scripts/rt_quad.py preserves original linear negative plus fixed. Run host to direct/raw/rtbind2 with rtcase rtcase-rt rtcase-fixed rtquad rtquad-rt rtquad-fixed.

Next — Independently verify CPU values and guards, add a true 32×1 derivative test and an 8×4 explicit-only negative.

### 2026-12-15 05:04:25 · direct · Independent binding oracle and interpolation
python3 direct/scripts/rt_oracle.py. CPU computes coordinates, mips, 32 exports, three side outputs, clamps, active lane IDs and guards. First unrounded prediction retained in direct/raw/rt/rtbind1-unrounded.csv.

Next — Add 32×1 implicit and 8×4 explicit controls to isolate the rule, then compare B and MSL on the fixture.

### 2026-12-15 05:05:27 · direct · Quad scope controls
rt_fixture.py --line and --explicit build convert, rt_air.py rtline rtlevel, rt_host and rt_oracle. Raw data rtline1/ and rtlevel1/.

Next — Compare all four paths on all four geometries and sampling modes. Then isolate recurring Resolve conversion differences.

### 2026-12-15 05:06:44 · direct · Four paths agree on all RT binding controls
python3 direct/scripts/rt_four.py build run check. Compare one WinMac graph through MSC, cleaned MSC after instcombine/simplifycfg/GVN/DCE, direct AIR and handwritten MSL with analytical gradients. Filtered mip chains, array gauges, nonuniform descriptors, linear and nearest, static and dynamic tables, atomics and typed writes.

Next — Verify probe re-emission determinism and archive hashes, document then investigate redundant Resolve conversions.

### 2026-12-15 05:07:46 · direct · Deterministic four-path controls
rt_fixture.py verify for baseline, --line, --vertical, --explicit re-emits into fresh scratch. python3 direct/scripts/rt_four.py check compares the CRC-free SHA of main bodies between A and B.

Next — Save RT-SSA.md and probe reproduction commands. Test the conversion inventory next.

### 2026-12-15 05:08:09 · direct · Full RT backend and quad probe milestone
RT-SSA.md and REPRODUCE.md include source boundary, compile-only qualification, failed probe, corrected layout, raw links and commands.

Next — Switch to AIR. Identify causes of the 5,801-call widening difference. Test MSC-only cleanup, compare native bodies and assess where it can matter on hardware.

### 2026-12-15 05:09:08 · air · Single-pass widening attribution
metal-opt -S -passes=function(early-cse) rt/artifacts/9a6eb0b35e956927-typed.bc -o air/artifacts/rtcv/early.ll. Compare with retained multi-pass -cse.ll and raw and cleaned graph modules.

Next — Run a static widening inventory for 131 direct vs MSC and isolated early-CSE. Use small controls to separate value commoning from hardware wins.

### 2026-12-15 05:12:19 · air · Widening from 131 graphs to AIR
Test whether direct code wins by generating fewer calls or by later cleanup. Run python3 air/scripts/rtcv.py inventory report with MetalToolchain bin on PATH. See air/raw/rtcv/calls.csv. Value-number identical casts, masks and shifts for same-block reuse on pure widening calls. Compare the separate Apple early-cse pass.

Next — Build isolated widening, identical text control and early-CSE archives. Test the actual 21-block loop on the GPU.

### 2026-12-15 05:13:58 · air · Isolated Resolve reduction disappears at final compile
Use the original 21-block Resolve loop. python3 air/scripts/rtcv_loop.py build then bench audit. Run both previously CPU-checked record tables with 12 masks in each order and compare all original payloads, guards, order and PSO hashes.

Next — Full-library archive panel in progress. Find out whether the result holds when register pressure and layout change in the full kernel.

### 2026-12-15 05:14:38 · air · Start full widening archive panel
python3 air/scripts/rtcv_native.py build completed. Running archive, with strict 32-wide PSO checks and separate control, local and early-CSE main extractions. WIDEN.md summarizes completed loop and IR work.

Next — Resume shell 98185 for the full panel, then python3 air/scripts/rtcv_native.py audit summary. Meanwhile inspect Gather resource and control safety without dispatch.

### 2026-12-15 05:16:42 · rt · Static Gather descriptor feasibility
python3 rt/scripts/whole.py evaluates resource expressions from the 32-byte constant block and inventories uses in rt/raw/whole/. Restrict to the two high-cost Gather programs with a single dynamic raw address.

Next — Build a host simulation with bounds checks and write tracking. Separate static evidence from replay claims. PSO job 98185 still active.

### 2026-12-15 05:18:07 · rt · Host instruction stream and static bounds
python3 rt/scripts/whole_code.py compiles each of the two local late SSA graphs to a host instruction stream and checks masks, alignments and offsets. See rt/raw/whole/*-memory.csv and *-texture.csv.

Next — Use one deterministic fixture generator for both the host and standalone Metal driver. Check the 70-element table, all image operations, loop counts and transitive writer uniqueness.

### 2026-12-15 05:18:57 · rt · Draft bounded host data for the two Gather variants
rt/src/whole_data.hpp defines the deterministic classification list and distinct test buffers and images for the 32 by 32 group limit. The 3 by 3 ownership test uses unique exact local extrema.

Next — Finish AIR archive audit. Return to the CPU interpreter for all dynamic controls before any dispatch.

### 2026-12-15 05:19:37 · air · All 124 Resolve widening controls preserve archived native bodies
python3 air/scripts/rtcv_native.py archive audit summary. All 372 new strict PSOs passed. air/raw/rtcv/native.csv contains all 620 hash records. See WIDEN.md.

Next — Continue the two whole Gather fixtures. rt/scripts/whole_code.py generates a checked SSA interpreter stream. CPU simulation is still required for the fixtures before running a kernel.

### 2026-12-15 05:21:22 · rt · First CPU traversal of both Gather paths
python3 rt/scripts/whole_run.py build pilot builds a local typed graph interpreter. Use ascending blocks, simultaneous phis, 32 active lanes and raw/image assertions. The shared C++ bindings use one unique winner within each 3 by 3 ownership region. See rt/raw/whole/pilot{0,1}.txt and CSV.

Next — Scale to all tiles for both hashes, add CPU input sensitivity and out-of-bounds negatives, then strict paired PSOs and guarded GPU runs on the bounded cases only.

### 2026-12-15 05:21:47 · rt · Scale CPU traversal to all 1,024 tiles
Call whole_run.cpu(h,mode,1024,h[:4]+"-full"+str(mode),save=True) for both programs and modes 0 and 1. rt/raw/whole and rt/artifacts/whole hold host trajectories and all ten output surfaces per fixture.

Next — Test rejection controls and the original programs against both host predictions. Add input variation for stronger coverage after the first device test.

### 2026-12-15 05:22:10 · rt · Adverse binding controls
python3 rt/scripts/whole_run.py build negative. Mutate the host inputs only. Controls make the 3×3 extrema nonunique, limit image width, introduce a NaN in the classification channel and duplicate a tile across workgroups.

Next — Create a local strict archive driver based on the earlier RT fixture ABI. Limit to individually host-checked, nonnegative test profiles and real table sizes.

### 2026-12-15 05:23:54 · rt · First whole unmodified Gather execution on synthetic resources
python3 rt/scripts/whole_device.py build then run tiny0 776d 0 1 1 on M5 Pro. Copy each unedited library into its own local area, require strict archived PSO, bind the original root plus 52 slots and eight static samplers. Check every output word at each repetition against the first dispatch.

Next — Run the active mode, use both orderings and both hashes, then stress more varied nonzero arithmetic and selective control paths.

### 2026-12-15 05:24:16 · rt · Active one-group control
python3 rt/scripts/whole_device.py run tiny1 776d 1 1 1. Lower the 1048-byte threshold in one table and retain fixed 3×3 ownership.

Next — Start the full 32,768-lane panel and inspect unvisited control blocks using only the synthetic host fixture.

### 2026-12-15 05:25:06 · rt · All tiles for two whole Gather programs, three builds
With PYTHONPATH=rt/scripts call whole_device.run for 776d and 8bbc, modes 1 and 0, n=1024, reps=9, both orders. Eight manifests under rt/raw/whole/whole-*. Separate outputs are compared to trial zero on every iteration. The host is run before every GPU invocation.

Next — Increase control and output coverage with additional bounded synthetic values. Design a GPU-resident comparison without readback between timed dispatches and with identical initial UAV values.

### 2026-12-15 05:26:57 · rt · Reject initial timestamp scale
python3 rt/scripts/whole_device.py run time-pilot1 776d 1 1024 9. Stage-boundary samples in one command buffer with GPU resets and snapshots. Compare begin/end stamps, device timestamp pairs, mach_absolute_time and command-buffer duration.

Next — Use the reported timestamp frequency and cross-check four independent boundaries. Add a small workload warmup and a balanced repeated counter trial.

### 2026-12-15 05:27:54 · rt · Clock calibration corrected, per-pass timing still noisy
Run time-pilot2 776d 1 1024 12. Timestamp set from MTLCounterSampleBuffer, encoder boundary data via resolveCounterRange. Calibrate with sampleTimestamps and verify equivalent nanoseconds against independently converted Mach ticks. Query device frequency separately.

Next — Batch independent dispatches per compute encoder. Keep UAVs disjoint within batches, restore only the two read/write inputs, and inspect identical-body controls.

### 2026-12-15 05:28:51 · rt · Reject overlapping stage timestamps
python3 rt/scripts/whole_batch.py. Run batch-pilot0 and batch-pilot1, 776d mode 1, 1,024 groups, eight private sets of textures per library, twelve measured trials per order. Check seriality directly from saved counter begin/end intervals.

Next — Serialize with the very same eight UAV sets across builds and a restore write dependency on the two read-modify-write textures between passes. Assert timestamp order and coverage.

### 2026-12-15 05:29:34 · rt · Ordered stage panel on whole 776d
python3 rt/scripts/whole_batch.py builds the serial alternative. Run serial-776d-1-{0,1}, 12 rotations of 8 disjoint output sets per pass. All variants reuse one common group of sets. Restore slots 285 and 290 on GPU, take comparison snapshots for each after measurement.

Next — Finish smaller control panel for both programs. Build a nontrivial branch-sensitive host fixture. Validate calibration again independently in a saved audit script.

### 2026-12-15 05:31:07 · rt · Independent whole replay and timing audit
python3 rt/scripts/whole_audit.py verifies recovered CPU and GPU data, SHA-256 bodies, PSO metadata, input labels, all 312 ordered counter intervals and four negative controls. Results under rt/raw/whole/{whole,serial,clock}.csv.

Next — Preserve the paired replay milestone. Use the interpreter to target branches with material nonzero output before exploring alternate lowerings.

### 2026-12-15 05:32:12 · rt · Controlled branch toggles on CPU
python3 rt/scripts/whole_search.py build pilot. Use an experiment-only interpreter copy with raw-word overrides and distinct-output diagnostics. Nine one-group combinations saved in rt/raw/whole/search-pilot.jsonl.

Next — Test bounded nonzero table distributions, score valid outputs and branch coverage. Freeze chosen fixtures in the shared experiment input generator before timing.

### 2026-12-15 05:33:18 · rt · Reject uniform and random raw table failures
python3 rt/scripts/whole_search.py scan. Test 147 fixed and varying dyadic floating table profiles and branch toggles on the CPU. Keep per-profile logs and binary words in rt/raw/whole/search-tables.jsonl.

Next — Restore integer texture extent words near slot 117 offset 2480 and adjust signed origin for the logarithm feeding the 1D texture sample.

### 2026-12-15 05:33:39 · rt · Recover finite sampled coordinates
python3 rt/scripts/whole_search.py tuned. Replace the three integer texture extent words with 8 and the corresponding float extents with 8.0. Move the signed origin at slot 292 byte 200 to −1. See rt/raw/whole/search-tuned.jsonl.

Next — Screen 1,024 groups across the best profiles and reject any unsafe columns. Freeze a subset for paired execution.

### 2026-12-15 05:33:57 · rt · A one-group pass does not establish grid safety
The search-large.jsonl results extend six tuned profiles to 1,024 workgroups, using whole_search.trial(tuned(seed,change),1024). A rejected case stops at the first failing group past the first five.

Next — Reduce the slot-116 scale and rescreen logarithm offsets across all tiles using whole_search.py grid.

### 2026-12-15 05:34:19 · rt · Six full-grid seed controls pass
python3 rt/scripts/whole_search.py grid. Test ten scale and origin settings across the entire tile list. Compare ownership, sample, first-lane and finite output checks and sum unique nonzero channel words per output.

Next — Screen a deeper 13 variant and freeze diverse deterministic profiles in shared test inputs. Pilot device comparisons with one group then full groups.

### 2026-12-15 05:34:41 · rt · Select stress data
rt/raw/whole/search-deep.jsonl. Call whole_search.trial(safev(seed,change,origin),1024) for the four 7 and 13 controls.

Next — Generate fixtures with the same dyadic pattern on CPU and GPU. Check lane operation counts against the search and gate all GPU runs individually.

### 2026-12-15 05:34:56 · rt · Freeze deterministic stress cases
Apply packed and dyadic table fixtures 2–5 in rt/src/whole_data.hpp. Rebuild whole_run, whole_device and whole_batch. CPU 1,024 tiles on both hashes and all four modes. Compare steps with earlier sparse input search.

Next — Launch single-group stress probes, check outputs and initial CPU discrepancy sizes, then test all groups.

### 2026-12-15 05:35:34 · rt · Full Gather stress pilots
whole_device.run(776d,tiny2 through tiny5,mode,1,1). Run one group of the four fixed full-grid-screened profiles. Keep separate exact GPU and numerical host comparisons per image.

Next — Check device equality at full grid size and diagnose slot 287 with intermediate values from the independent implementations.

### 2026-12-15 05:36:20 · rt · All ten full outputs identical across device paths on four new profiles
From whole_device.run use labels active-HASH4-MODE for modes 2–5, both hashes, n=1024 and 2 trials. Unmodified MSC, early-CSE and direct. Each output begins at the same initialized contents.

Next — Identify the exact lanes and channels. Instrument direct AIR into an unused synthetic heap record and compare intermediates at the worst lane while checking unchanged original output.

### 2026-12-15 05:38:06 · rt · One-tile value traces preserve output
python3 rt/scripts/whole_trace.py host and air/scripts/py rt/scripts/whole_trace.py build. Run and audit trace1 on M5. Write 140 selected SSA values to unused heap record 319. Select one original class entry for each worst lane and compare full 8×4 tile of slot 287.

Next — Trace the accumulation in iteration order, compare the operations feeding near-zero weights, and test a device scalar math oracle.

### 2026-12-15 05:39:17 · rt · Per-iteration exp2 in the actual Gather loop
air/scripts/py rt/scripts/whole_weights.py build and python3 rt/scripts/whole_weights.py run audit. Compare 19 observed values for the 32 lanes on each tile and up to 64 iterations. Require the instrumented and original output tile to match independently on both devices.

Next — Use output substitution on the CPU to check causality and a single-intrinsic GPU counterfactual. Separate host rounding from device fast math.

### 2026-12-15 05:40:17 · rt · Substitute only 54 measured exponential results
python3 rt/scripts/whole_exp.py build run audit traced. Collect the exact argument map for the 774 live observations then replace only these 54 input bit patterns at three unary sites in the CPU model. Recheck original path visit counts.

Next — Run a standalone exponential test on every argument. Cross-check hardware variants and a higher-precision reference. Repeat the CPU intervention with that table.

### 2026-12-15 05:41:39 · rt · Synthetic V_EXP control through WinMac
python3 rt/scripts/whole_exp_gfx.py rust. Copy the isolated WinMac test assembler and direct selector. Emit four v_exp_f32 operations between full resource loads and stores. Add precise opcode recognition to the private early selector.

Next — Convert with PR58, compare against MSL and AIR and measure an independent exp2 mapping over observed arguments plus synthetic neighbors.

### 2026-12-15 05:44:17 · rt · Independent exponential map explains whole-Gather numerical sensitivity
With MetalToolchain on PATH run python3 rt/scripts/whole_exp_gfx.py convert, air/scripts/py rt/scripts/whole_exp_gfx.py air, then python3 rt/scripts/whole_exp_gfx.py prepare and device e0 e1. Audit whole_exp_check.py table and whole_exp.py run audit observed. Compare nearest binary32 from 70-digit exponentials. CPU scaled errors consistently use the host denominator.

Next — Validate the small native exponential region with controlled kernel substitutions. Add timing for stronger full Gather profiles. Preserve numeric caveats and compare full outputs.

### 2026-12-15 05:45:35 · rt · Stress timing and independent audit
whole_device.run serial-<short>-<mode>-<rev> with 1,024 groups and nine rotations. All stress profiles 776d, plus mode 3 on 8bbc. python3 rt/scripts/whole_final.py active audit. See rt/raw/whole/{stress,stress-serial}.csv and active-audit.log.

Next — Save findings and numerical reproduction. Switch to AGX validation on the compact standalone math regions.

### 2026-12-15 05:46:39 · rt · Gather sensitivity milestone
Commands and interpretation in EXP.md, WHOLE-GATHER.md, REPRODUCE.md. The full profile reports, raw clock controls, stress runs, independent estimator and device archives remain local and ignored.

Next — Switch to native AGX. Validate the putative four scalar exponential regions with opcode and operand tests in controlled synthetic kernels only. Revisit a full Resolve synthetic fixture after that.

### 2026-12-15 05:48:12 · agx · Unary regions for the full exponential control
python3 agx/scripts/elementary.py pilot. Use feasibility-derived signed-probe with synthetic float4 values, all four components and an independent scalar style with preserved inputs. Two 64-thread datasets per variant. agx/raw/elementary/pilot.csv.

Next — Sweep live component positions and mixed-operation vectors, check against source before any substitution, verify predictions with strict cache hits.

### 2026-12-15 05:48:46 · agx · Operand pilot distinguishes live source from folded load
python3 agx/scripts/elementary.py components. Compare 63 additional scalar forms using one float4 component either retaining or dropping a copy of the input.

Next — Generate vector masks and offset held-outs. Test selective log/exp operation changes and live component moves.

### 2026-12-15 05:49:43 · agx · Mixed exponential controls and reciprocal layout
python3 agx/scripts/elementary.py held. Add fast::divide(1,x), 48 held output placements and 14 mixed log2/exp2 masks. Capture archives and two exact 64-thread response buffers per kernel.

Next — Predict full bodies from operand and operation changes. Verify with strict archive-only substitutions against new mixed operation and source-control compiles.

### 2026-12-15 05:52:30 · agx · Execute predicted reciprocal, exponential and operand substitutions
Hypothesis that exact saved-input and vector templates specify unary operation and component. python3 agx/scripts/elementary_edits.py then repeat with run. Require complete donor equality before executing under the original PSO.

Next — Recheck edits, test against independent kernels and cross-stage PSOs. Locate differential sites in intact Gather.

### 2026-12-15 05:53:36 · agx · Controlled unary cross-target and audit
Reused cross.py with the exact embedded libraries. With Metal toolchain on PATH run python3 agx/scripts/elementary_cross.py then python3 agx/scripts/elementary_check.py.

Next — Check transport through six GPU compiler paths and differential identification on whole shaders.

### 2026-12-15 05:54:51 · agx · Transport native edits across six synthetic PSOs
Reused EXP.md GFX10 and MSL archives and generated fresh direct and MSL donors. With Metal tools on PATH run python3 agx/scripts/elementary_paths.py build then run, audit.

Next — Now test the native A4/A5 field on large intact IR with compile-only differentials.

### 2026-12-15 05:56:00 · agx · Map three traced weight operations to native bytes in intact Gather
With Metal tools on PATH run python3 agx/scripts/elementary_sites.py 776d msc,direct v15211 v15213 v15215 7932 7934 7936. Hypothesis that one AIR operation change maps to the same A5→A4 selector as synthetic. Compile only. metal-opt verify failed on direct minimal module flags so use metal-as and pack for direct.

Next — Scale across both Gather hashes and representative Resolve, learn structural constraints and test on held-out files.

### 2026-12-15 05:57:08 · agx · All unary differentials in two matched Gather pairs
Run python3 agx/scripts/elementary_sites.py 776d,8bbc msc,direct with Metal toolchain on PATH. Compile one AIR call substitution at a time and compare the entire native main with the unedited archive.

Next — Check simultaneous swaps against those independent maps. Evaluate larger Resolve graph and retain nonlocal changes as negatives.

### 2026-12-15 05:57:49 · agx · Group attribution with independent checksums
python3 agx/scripts/elementary_codes.py 9a6e,776d,8bbc msc,direct build uses bit planes plus all-sites and two hash controls. Require exact original baseline, selector-only edits, a site number in range, two independent signatures and the correct operation.

Next — Collect clean segment changes to isolate nonlocal pairs. Use actual runtime pipeline archive for the unmatched MSC control.

### 2026-12-15 05:59:26 · agx · Bisected four interacting Resolve calls
python3 agx/scripts/elementary_segments.py 9a6e direct,msc build. Runtime archive for MSC, offline direct. Recursively split masks yielding nonlocal or wrong-count changes.

Next — Pair the two similar log inputs and exponentials across distant blocks. Test whether 164 calls map to 162 selector sites.

### 2026-12-15 06:00:24 · agx · 162 native sites for 164 Resolve AIR calls on each path
python3 agx/scripts/elementary_pairs.py msc,direct build. Pair 44+127 and 48+128, keep other calls independent, then predict all and eight bit planes plus two checksums and three isolated pair controls.

Next — Freeze a narrow recognizer from these 472 selector sites. Test against untouched shader hashes with all-sites compile-only controls.

### 2026-12-15 06:02:06 · agx · Freeze the six-program unary fit and start held-out panel
python3 agx/scripts/elementary_panel.py fit build then held build. SHA256 for the frozen scanner is in agx/raw/elementary/freeze.sha. New commands and evidence in UNARY.md.

Next — Keep session 28141 running. Begin Resolve input feasibility census while it compiles, then collect all remaining matched controls and score separately.

### 2026-12-15 06:03:45 · rt · Census of potential full Resolve replays
python3 rt/scripts/resolve_info.py 29be census 9a6e inventories all retained pre-serialization graphs using the Gather symbolic address evaluator and its example root. See rt/raw/resolve/inventory.csv.

Next — Identify a fully bounded Resolve path, preferably with observable texture output and no atomics. Continue the unary panel in session 28141.

### 2026-12-15 06:04:43 · rt · Short Resolve write paths identified
Inspected b0–b78 and final blocks of retained 9a6e pre-serialization graph, compared c8a9 and 29be and their inventories.

Next — Resume a bounded CPU path interpreter for 9a6e after repairing an offline control that reached missing AIR declarations.

### 2026-12-15 06:04:43 · agx · Resume held-out compiler comparison
First 130 rows completed before 29be metal-opt saw an undefined log2 intrinsic. This module uses just exp2. Mirror the matching declaration only where missing in elementary_codes.edits, preserving the frozen native scanner.

Next — Continue to complete all 256 held controls, then recover offline mismatches with runtime archive creation. Resume the Resolve CPU work concurrently.

### 2026-12-15 06:06:47 · rt · Bounded Resolve interpreter front end
python3 rt/scripts/resolve_code.py builds a host stream for the entry and early write of 9a6e, with a trap for each out-of-scope block. First-pass fixture declaration is rt/src/resolve_inputs.hpp.

Next — Run the CPU interpreter, instrument dynamic bounds and check a complete 32-lane write before building any active pipeline.

### 2026-12-15 06:07:46 · rt · Whole Resolve 9a6e bounded CPU walk
python3 rt/scripts/resolve_build.py build then trial 0 1 99999 and pilot256 0 256 0 1. Reuse the Gather interpreter to walk raw/typed loads, FP16, ballot, lane read and texture writes. Add traps for unknown control paths.

Next — Load all descriptor indices needed in entry and guard output. Recheck CPU postconditions, then try small device pilots.

### 2026-12-15 06:08:10 · agx · Offline held-out results complete
The resume command for elementary_panel.py held build finished in agx/raw/elementary/panel-resume.log. 256 pairs of unmodified and swapped IR were requested, stopping before swaps for unmatched originals.

Next — python3 agx/scripts/elementary_panel.py local build creates runtime PSOs on those 57 alone while the Resolve host is built. Score only controls equal to original M5 Pro archives.

### 2026-12-15 06:09:36 · rt · Intact Resolve dispatch on three compiler paths
python3 rt/scripts/resolve_device.py build then run probe 1 1. Reuse replay/archive.h and whole_device.mm with the 32×1 root, 7 uint views, raw buffers, static sampler table and 128-entry dynamic sampler buffer.

Next — Scale to 256 groups. Test a partly active, noncontiguous write mask and invalid fixture controls. Inspect deeper shading paths.

### 2026-12-15 06:10:39 · rt · Admission tests for partial and irregular lane masks
python3 rt/scripts/resolve_code.py then python3 rt/scripts/resolve_gate.py build. Added a checked return block b1371 after initial gate-1..4 tripped it. Compare every simulated grid with a closed-form permutation and write mask.

Next — Run all five with strict archives. Inspect whether the current active ballot has a proof of redundancy.

### 2026-12-15 06:11:15 · rt · Partial active Resolve execution verified
python3 rt/scripts/resolve_device.py run mask-N 256 2 N for N from 0 through 4. CPU-admitted grids with an odd permutation, partial last wave, two independent masks and their intersection. Use audit mask-0 ... mask-4 for retained checks.

Next — Make first-active data observable with varying input and a side table for the first Resolve ballot. Compare both AIR producers before considering an edit.

### 2026-12-15 06:12:38 · rt · Nonconstant first-active Resolve fixture
python3 rt/scripts/resolve_observe.py host. Supply per-x typed data and allocate enough raw slot 52 for every 14-bit address, including an unexpected source lane. Compare CPU trace against an independently computed mask, lane position, input and shuffle.

Next — Test the four words on the device after auditing the completed native panel.

### 2026-12-15 06:13:33 · agx · All 128 held-out unary pairs validated
Runtime PSOs for 57 failed offline controls reestablished byte equality. python3 agx/scripts/elementary_stats.py and panel held/local audit. Frozen hash unchanged.

Next — Resume full Resolve side-output checks. Potential native extension is an independent test on unseen AIR and non-RT shaders.

### 2026-12-15 06:15:30 · rt · Intact Resolve first-active trace
python3 rt/scripts/resolve_observe.py prepare and run 4 2 3 1 0. Capture mask, ctz, lane source and selected value after shuffle. Compare separate uninstrumented originals and reassemblies.

Next — Test an isolated broadcast-first transform and verify the selected value when ballot removal is real. Time uninstrumented versions only if differential passes.

### 2026-12-15 06:16:21 · rt · Broadcast-first substitution on real Resolve
python3 rt/scripts/resolve_first.py prepare then run 4 3 2 1 0. Replace only the ballot/ctz/shuffle chain with simd_broadcast_first. Leave result-only probes with no reads of the removed ballot.

Next — Run ordered MTL counters in both orders, uninstrumented libraries. Do not generalize a single branch proof.

### 2026-12-15 06:17:18 · rt · Initial Resolve timing on the early write
python3 rt/scripts/resolve_time.py build and run 4 0 3. Adapted Gather serial counter runner to the 256-group ABI. Twelve samples per variant per order, eight distinct outputs, uninstrumented. Inspect rt/raw/resolve/observe/time.log.

Next — Diagnose large entry descriptor-load counts with a single-graph test. Keep the existing short path and require a deep path before recommending new lowering.

### 2026-12-15 06:18:14 · rt · Whole early Resolve milestone
WHOLE-RESOLVE.md, UNARY.md and REPRODUCE.md record the CPU and GPU results and all scripts. Unmodified runtime. All previous tasks have exited.

Next — Use the existing ordered timer and mask oracle to test moving unused constant descriptor loads past b77 for this exact shader, stressing mask and dense grids.

### 2026-12-15 06:19:29 · rt · Late placement of constant descriptor loads in 9a6e
python3 rt/scripts/resolve_delay.py prepare renames numeric SSA, reconstructs CFG including switch cases and tests dominance. Move only constant space loads or their pure chain to b78 or MSC successor 1981. Used air/scripts/py llvmlite.binding.parse_assembly and verify on all six variants.

Next — Check unmodified rename baselines, device outputs and ordered counters for dense and combined masks.

### 2026-12-15 06:20:01 · rt · Control failure in named AIR
python3 rt/scripts/resolve_delay.py run 0 4 stopped after the first MSC panel because simply naming formerly unnamed values changed its native hash. Inspect rt/raw/resolve/observe/delay.log.

Next — Restore numeric labels and unnamed values to original style, require byte-for-byte identity of both no-op IR and library, then retest.

### 2026-12-15 06:21:15 · rt · Corrected controls separate address chains and leaf loads
python3 rt/scripts/resolve_renumber.py prepare and run 0 4 then python3 rt/scripts/resolve_delay_check.py. Normalize all unnamed values to original numeric style. metal-opt -passes=strip for a comparison only.

Next — Extend the CPU path to enter b78 and try an actual shading result. Keep the existing fixture and timer as controls.

### 2026-12-15 06:23:51 · rt · Deep Resolve host walker reaches dynamic typed data
python3 rt/scripts/deep_code.py then deep_cpu.py build, base 0 and deep1 1. Expanded the gate interpreter for every block, dynamic descriptor lookup, lane OR, texture sampling and explicit refusal of unmodeled typed stores.

Next — Bind R32Uint view for dynamic 302, trace subsequent accesses. Do not submit the deep graph without a full CPU pass.

### 2026-12-15 06:25:35 · rt · Deeper Resolve dynamic-address negatives
python3 rt/scripts/deep_cpu.py deep2 2 and deep2watch 2 1 99999. deep_report.py deep2watch 7760 7808 maps an indirect slot to buffer 97 word 1. Later CPU fixtures saved as deep3..5/input.cfg.

Next — Trace the zero divisor, zero logarithm and dependent NaNs back to uniform inputs. Preserve admission failures.

### 2026-12-15 06:26:26 · rt · First CPU pass through the full shade branch
Inputs in rt/raw/resolve/deep/deep6/input.cfg. Use deep_cpu.run with mode 2, one group, watch=99999. Slot 282 word 6 makes the normalization vector finite. Slot 65 words 439 and 448 give log2(2)=1. Width 4096 gives 16 lookup blocks.

Next — Produce nonzero colors with a controlled set of coefficients, check mapped resources and nonfinite control inputs before GPU.

### 2026-12-15 06:27:33 · rt · Controlled nonzero Resolve shading input
python3 rt/scripts/deep_search.py tests 59 bounded host input combinations. Generated configurations and complete traces reside under rt/raw/resolve/deep. The sweep uses only CPU.

Next — Isolate the minimal light response and verify full-grid addresses, finite branch uses, masked resource requirements and independent host calculations before GPU.

### 2026-12-15 06:28:38 · rt · Full-grid candidate and nonfinite flags
python3 rt/scripts/deep_search.py simple and python3 rt/scripts/deep_gate.py 1 16 256. Supply constant colors at dynamic texture 0, vary four channels and coefficient uniforms. Added diagnostics for nonfinite operands to float comparisons.

Next — Replace degenerate data with legitimate synthetic vectors and matrix rows. Track remaining exceptional operations before new GPU work.

### 2026-12-15 06:31:58 · rt · Finite comparisons on the deep branch
deep_uniform.trial with inputs(5) and inputs(1) plus matrix() then unsigned words 355..357 of slot 65 set to 2. See alpha1, ident, rot, dims1 and dims2. deep_report.py alpha1 39807 39826 traces b573 reciprocals to raw dimensions.

Next — Check finite uses and resource classes across all lanes. Test alternative colors and the ordered displacement experiment on this deeper workload.

### 2026-12-15 06:33:47 · rt · All-lane admission on 15 Resolve fixtures
python3 rt/scripts/deep_code.py then deep_cpu.py build and deep_admit.py cpu 1 16 256. Added 209 handle checks, all-lane nonfinite comparison, reduction, active-mask and descriptor-range logs. Retain rt/raw/resolve/deep/admit-1-16-256.csv.

Next — Build isolated Metal bindings for the typed and untyped reads. Verify strict archive and all 8192 output pixels at each size before comparing time.

### 2026-12-15 06:35:29 · rt · First nonzero shading on intact Resolve across three paths
python3 rt/scripts/deep_device.py build, run probe01 1 1 then audit probe01. Adjusted arrays, cubes, depth, static and dynamic sampler sets, typed guard, shared typed/raw view and full root tables. Initial Python digest reader took bytes instead of a path and was fixed without resubmission.

Next — Scale to five cases on 16 and 256 groups. Obtain short ordered timestamps on uninstrumented libraries once those outputs pass.

### 2026-12-15 06:36:41 · rt · Five nonzero cases and three group counts
python3 rt/scripts/deep_panel.py grid run then grid audit. Independent 1,16,256 group repeats, five synthetic RGBA inputs, checked heap and typed UAV sentinel. deep_route.py finite-1-1 maps missing OR paths.

Next — Measure two shader paths with ordered MTL timestamps, then vary CPU conditions to reach paired OR.

### 2026-12-15 06:38:01 · rt · Cost of descriptor scheduling on active shading
python3 rt/scripts/deep_panel.py run then audit. Two cases, both orderings, 12 panels × 48 recorded intervals, eight copies per interval. Strict PSO, previous native hash checks and all final snapshots. See rt/raw/resolve/deep/timing.csv.

Next — Test the alternate root mode on CPU only. The last OR loop needs a different root flag and may use a different output ABI.

### 2026-12-15 06:38:29 · rt · Branch steering toward actual OR reductions
deep_route.py finite-1-1, route1 and route2. Trials change slot 296 byte 200 to float 1, slot 286 channel R to bits c4000000, or slot 52 byte 84 to float 1. Configs saved as route0 through route2.

Next — Fork the CPU inputs and stream to handle typed output 292 and enable the alternate root on the CPU. Verify conditions before any more GPU work.

### 2026-12-15 06:40:40 · rt · Typed Resolve reaches the last OR mask loop
python3 rt/scripts/typed_cpu.py build sweep. Set root word 7 to 7, bit 27 at slot 93 stride 12, and one of bits 8,9,16,31 in typed view 89. Retained rt/raw/resolve/typed/{route-7,flag,flag2,mask-*}. Host only.

Next — Remove zero vector normalization in b556 and use per-pixel typed data. Test all 8192 written addresses, OR and guards before any device execution.

### 2026-12-15 06:42:31 · rt · Finite mask traversal and intermediate contributions
typed_cpu.simulate with saved angle0..10, lamp0..7 and glow0..3 configurations. Rotate matrix from identity by 90 degrees. Place a synthetic record in slot 73 and a float4 color in slot 77.

Next — Follow the last visible difference to its next modulation or branch. Require mask-dependent final results.

### 2026-12-15 06:43:58 · rt · Mask-dependent final packed output on host
Compare gain4, gain5, gain6, gain7 in rt/raw/resolve/typed. Set first half of typed 278 per pixel to one and four-float records around 199 byte 1840 to 0.5. Initial attempt to supply 128 columns overran the CPU vector. Restrict to 32 in this test.

Next — Enlarge 278 to cover the transposed index. Test additional masks and nonuniform inputs. Add typed Metal outputs and GPU guard checks once admitted.

### 2026-12-15 06:45:10 · rt · Typed CPU coverage from zero to 31 lights
python3 rt/scripts/typed_cpu.py build then typed_cases.py cpu 1 and cpu 256. Nine recipes with nonconstant depth, multiple mask words and 65536 words allocated for the transposed 278 input. Source recipes and rt/raw/resolve/typed/grid-*.csv.

Next — Use these exact configurations for a checked GPU grid and save both typed outputs. Test the existing sparse-mask candidate.

### 2026-12-15 06:46:16 · rt · Mask-dependent whole-shader execution on the M5 Pro
python3 rt/scripts/typed_device.py build and run test-one one 1. Reuse both one-site AIR variants from mask-panel. Use the previously checked 290/292 bindings and untouched 294. Save full buffers and archive bodies.

Next — Run all masks on 256 groups and check both buffers before timing. Seek spatially varying mask selection.

### 2026-12-15 06:47:43 · rt · Checked five-path traversal on the complete 9a6e shader
python3 rt/scripts/typed_grid.py run and audit. All nine CPU cases over 256 groups plus one-group probe. Audited full buffers, unused texture, guard bytes, archive hashes and repeated outputs for five variants.

Next — Derive v74335, v74338 and v74455 from varying positions. Test lane-distributed masks against separate single-mask references, then measure both distributions.

### 2026-12-15 06:48:42 · rt · Steering per-lane mask ownership
CPU typed sweep tile0..3, tile-d*, read0..3, ramp-*, ok-* includes offending and passing inputs. Vary s65[1772,1784] grid sizing, change the second word per structure at slot 93 to alter x, use an 8-way mask table and per-record intensity.

Next — Check exact equality with independent lane traversal on the CPU, then run the five GPU paths. Measure union density at constant total active records.

### 2026-12-15 06:49:40 · rt · Eight typed table cells at fixed view geometry
python3 rt/scripts/typed_lane.py build search. Preserve a separate SSA walker with an own-mask option and per-lane records of actual cell, selected bits and visits. Test eight position ranges.

Next — Choose positions centered within the eight valid cells. Cross-check per-lane and coherent cases, with a separate single-cell panel for full outputs.

### 2026-12-15 06:50:32 · rt · Independent single-cell and per-lane controls
python3 rt/scripts/typed_mix.py cpu 1. Two CPU modes and coherent references. Select position-dependent table records with individual intensities and log selected bit order, hit counts and skips per lane.

Next — Scale to 256 groups. Verify both CPU bypass and coherent controls at each address. Submit a divergent GPU case.

### 2026-12-15 06:50:58 · rt · M5 Pro divergent mask probe
PYTHONPATH=rt/scripts python3 with typed_device.run7("fan8-probe","fan8",1,admission=typed_mix.verify_both), after typed_mix.assemble("fan8",1). Strict pipeline and every output byte.

Next — Time 256 groups using serial stages, calibrated intervals and guarded output copies.

### 2026-12-15 06:51:15 · rt · Full-grid control composition passes
python3 rt/scripts/typed_mix.py cpu 256 then audit 256. In each case compare original union traversal with own-mask CPU walk. For five single-record distributions compose the observed result from eight coherent full-grid references.

Next — Run the independent post-cleanup direct variant, original MSC and mask corpus variants on admitted cases.

### 2026-12-15 06:53:24 · rt · Whole Resolve per-lane execution on both compiler paths
python3 rt/scripts/typed_direct.py prepare with the Metal PATH. Then run and audit. Manual direct AIR removal at v78399, v78401 and v78440 after final cleanup. The preexisting MSC variant qualifies one loop. Test seven libraries on each of nine 8192-lane inputs.

Next — Measure five paths on each input in both orders using 8 independent typed buffer pairs per interval, warmed samples and final per-path verification.

### 2026-12-15 06:54:48 · rt · First whole-shader mask timings
python3 rt/scripts/typed_time.py build and run. First four paired panels in rt/raw/resolve/typed/time.log. Each interval covers eight dispatches. C++ verifies clocks and all final output copies.

Next — Finish remaining panels and audit native identities. Check disjoint versus overlapping distributions and actual branch effects.

### 2026-12-15 06:56:01 · rt · Whole-shader traversal saves about 12 percent on disjoint triples
python3 rt/scripts/typed_time.py run, audit and typed_results.py. 810 stage intervals, 9 samples × 5 paths × 2 orders × 9 cases, 8 distinct outputs each. See rt/raw/resolve/typed/ratio.csv.

Next — Hold 24 union bits and 32 records across eight cells fixed while raising the maximum popcount from 4 to 24. Compare both paths and validate all bytes before proposing a generic rule.

### 2026-12-15 06:56:44 · rt · Four controlled distributions reach identical aggregate work
python3 rt/scripts/typed_balance.py cpu. Same positions, records, union of 24, 32 records per eight cells. Maximum lane populations 4/8/16/24. Verify two independent host walks.

Next — Measure the original and per-lane mask in both compilers. Check calibrated timestamps and final snapshots.

### 2026-12-15 06:58:00 · rt · Peak lane work is an effective cost signal
python3 rt/scripts/typed_balance.py run then audit. Reverse both panel sequence and library order. See WHOLE-MASK.md for the updated eligibility and timing evidence.

Next — Checkpoint before pre-DXIL work. Assess whether the proven shape is recognizable directly on live WinMac SSA. Keep the production compiler untouched.

### 2026-12-15 06:59:29 · msc · Before serialization, OR result census
python3 rt/scripts/ssa_masks.py scan. Use WinMac live instruction layout after folding on 131 retained graphs. Inspect the actual DXIL-building Module before serialization.

Next — Build an independent structural filter with per-edge checks, side-effect rejection and payload preservation. Compare to the existing AIR filter after freezing decisions.

### 2026-12-15 07:02:01 · msc · Independent pre-DXIL split-latch filter
python3 rt/scripts/ssa_guard.py all. 457 used ORs checked before serialization. Require exact ownership and state transfer, only immutable entry-rooted raw loads, pure operations, static caps and closed subgraphs. Save split.csv before extending.

Next — Add a combined-latch case using its own cap predicate. Test rejection on mutated predicates, escapes and opcodes before code generation.

### 2026-12-15 07:03:32 · msc · Pre-serialization and AIR loop counts align
python3 rt/scripts/ssa_guard.py all with split and combined latches. Saved combined.csv intermediate where the inverted self loop still failed. Count eligible tuples by program, number of raw reads and distinct handles against mask-effects.csv.

Next — Test rejection on structural counterexamples. Add a disposable WinMac compiler adapter, scoped to opt-in research builds, and verify fresh generated DXIL against the hardware reference.

### 2026-12-15 07:04:34 · msc · Mutation controls reject 81 invalid applications
python3 rt/scripts/ssa_negative.py. Feed in-memory live layouts to the same stdin selector planned for the compiler. Exercise 27 code perturbations each in single, multi-site and combined-latch modules. None of the malformed inputs is submitted to Metal.

Next — Drive the selector from a disposable WinMac compiler copy just before final uses and serialization. Check disabling it leaves baseline DXIL identical.

### 2026-12-15 07:06:04 · msc · First Rust emitter test and root signature control
python3 rt/scripts/ssa_build.py build and emit 9a6e off inspect first local owned compact. Preserve the first outputs under bare/. Compared all DXBC chunks by offset and SHA.

Next — Insert the existing with_root_signature call used by the profile builder. Require byte identity in the disabled and inspect-only controls.

### 2026-12-15 07:06:35 · msc · Corrected emitter baseline is byte-identical
Restore with_root_signature in the private example. python3 rt/scripts/ssa_build.py build then emit 9a6e off inspect first local owned compact.

Next — Convert revised graphs through PR58 and direct AIR. Compare strict archives, correctness and measured costs.

### 2026-12-15 07:07:21 · msc · Both routes recompile from the generic pre-serializer hook
air/scripts/py rt/scripts/ssa_air.py direct 9a6e, python3 rt/scripts/ssa_air.py msc 9a6e, then check 9a6e. Verify through the adapted PR58 converter and the direct backend independently.

Next — Use the mixed fan8 fixture to verify all ten libraries and compare archived mains to hand edits. Test several distributions with ordered clocks.

### 2026-12-15 07:07:55 · msc · Compiler-generated local masks match both manual native bodies
python3 rt/scripts/ssa_device.py probe run then probe audit. Ten strict libraries, two repeated fan8 passes, 8192 lanes and two guarded typed outputs.

Next — Run both orderings, all five modes in each compiler. Test the selector over the complete corpus including untouched shaders.

### 2026-12-15 07:10:52 · msc · Corpus isolation and intact 5-way device timing
python3 rt/scripts/ssa_series.py emit re-emitted 237 paths in the isolated compiler. python3 rt/scripts/ssa_device.py run and audit compared 5 modes, two backends, both orders, 5 admitted fixtures. See rt/raw/ssa-mask/{emitted,time}.csv.

Next — Audit both routes in all 53 modified modules, including equivalence to previous manual AIR versions.

### 2026-12-15 07:12:16 · msc · Matched live SSA, DXIL, MSC AIR and direct AIR
air/scripts/py rt/scripts/ssa_series.py direct and python3 rt/scripts/ssa_series.py msc then python3 rt/scripts/ssa_compare.py ir. Compare call multisets to the independently retained unedited programs in rt/raw/ssa-mask/intrinsics.csv.

Next — Check strict PSOs and compare 212 archives to the original and prior post-MSC experiment. Archive runs in progress.

### 2026-12-15 07:13:29 · msc · Every local mask loop can be revisited
python3 rt/scripts/ssa_tail.py run computes unpruned CFG reachability from the exit of each candidate. See rt/raw/ssa-mask/future.csv.

Next — Track remaining convergence operations excluding the rewritten loop, and add dynamic participation controls to the admitted program. Waiting for strict archive compilation.

### 2026-12-15 07:17:14 · msc · All 53 MSC candidates reproduce the hand-edited native body
python3 rt/scripts/ssa_series.py archive msc and archive direct then python3 rt/scripts/ssa_compare.py native. Strict archive tests and all hashes in rt/raw/ssa-mask/{comparison,msc-bodies,direct-bodies}.csv.

Next — Validate participation on instrumented copies. rt/scripts/ssa_observe.py build emit, msc and direct produced all six variants with two extra ballots.

### 2026-12-15 07:17:31 · msc · The inner ballot distinguishes compiler paths
python3 rt/scripts/ssa_participation.py run triple. Diagnostic XORs the last owned ballot into 290 and the intersection of all exit ballots into 292. Undo with exact uninstrumented CPU outputs.

Next — Run remaining 7 cases including unequal lengths, then audit and document.

### 2026-12-15 07:18:35 · msc · Participation controls through two serialization routes
python3 rt/scripts/ssa_participation.py run and audit. Eight distributions, 6 diagnostic libraries and two XOR-recovered ballot results per lane. Compare union bit and local rank prediction for the final owned visit.

Next — Challenge with zero-ownership lanes skipping the entire first inner loop, then retain a milestone before moving to more modules.

### 2026-12-15 07:19:39 · msc · First zero-mask trial leaves before entering the outer loop
python3 rt/scripts/ssa_zero.py cpu initially failed the union-visit assertion. Inspected mixed-zero0-256-{local,union}/cpu.csv and b1109..b1115 in the private graph. No GPU run.

Next — Test both existing pre-gated cells and explicitly present zero-mask cells. Predict participating subsets before any device submission.

### 2026-12-15 07:20:44 · msc · Admitted both zero-cell encodings
python3 rt/scripts/ssa_zero.py cpu and rt/scripts/ssa_holes.py. Observed cells, mask-bit order, second-word visits, full handle set, output addresses and byte references. rt/raw/ssa-mask/holes-host.csv.

Next — Instrumented and stock GPU runs active in holes-gpu.log. Audit expected exit subgroups, native hashes and original outputs separately.

### 2026-12-15 07:21:33 · msc · Reachability after actual compilation
python3 rt/scripts/ssa_residual.py run. Re-read local-mode live graph. Duplicate OR disappears during dead instruction elimination once expressed as a pure operation. Recomputed CFG reachability in remaining.csv.

Next — Determine what controls b1342 in the original. Keep the wider zero-cell checks running.

### 2026-12-15 07:22:20 · msc · All partial participation diagnostics agree
python3 rt/scripts/ssa_zero.py run. Prior to uninstrumented controls the 60 instrumented runs wrote rt/raw/ssa-mask/participation-holes.csv.

Next — Stock jobs in progress. In parallel on CPU only, try a slot 275 and 297 flag pair to enter the first reachable broadcast after the loop.

### 2026-12-15 07:24:02 · msc · Full zero-cell device control and compiler milestone
python3 rt/scripts/ssa_zero.py audit, SSA-MASK.md and reproduction commands. Recheck retained digests, archive main hashes and CPU guards for all uninstrumented controls.

Next — Move to the two remaining uniform-descriptor loops on the intact 9a6e path. Three CPU-only probes late-a,b,c retained under typed.

### 2026-12-15 07:24:34 · rt · Reached both residual resource-selection loops on CPU
Typed host trials late-a,b,c use synthetic view 275 bit 14 and negative buffer 297 word 17. The first trial only entered b1191 with one lane. Set structured entry 52 flag 65536 and supply a valid 1D descriptor to reach b1342 and b1344 in late-b,c. See rt/raw/resolve/typed/late-*/cpu.*.

Next — Vary texture identity, width, max mip and per-lane choice in synthetic bindings. Check host access bounds and whether observed output depends on query results.

### 2026-12-15 07:26:32 · rt · Late CPU trace separates descriptor choice and mask ownership
python3 rt/scripts/water_build.py prepare build host and python3 rt/scripts/water_cpu.py. New isolated runner under rt/{raw,artifacts}/water. Set view 275 record by index mod 8 or index shifted by 7 and mod 8. Use distinct width and level counts.

Next — Construct explicit subscript dependence on texture width. Check whether the second mip query has an observable consumer before applying any change.

### 2026-12-15 07:27:13 · rt · Width-dependent addresses in a live mask workload
PYTHONPATH=rt/scripts from water_cpu import probe,buf. index-word and index-word12 set buffer 84 offset 0 to 7 and 12. index-half varied structured field 112. Same width series 512+256*i, levels 1+i%4 and nonconstant texels.

Next — Use a repeated structured-record sequence and periodic descriptor mapping to control distinct choices. Validate output, bounds and late queries at 256 groups.

### 2026-12-15 07:28:15 · rt · Four independent host executions for 14 dimension fixtures
python3 rt/scripts/water_cases.py run 1 checks both predicate traversal policies crossed with first-lane or direct dimension lookup. Check active masks, subscript order, handles and all written data. One-group results under rt/raw/water/host-* and admit-1.csv.

Next — Larger CPU admission under way. Add a controlled post-MSC AIR change on the dimension path, plus the equivalent in direct AIR and a wrong-uniformity control.

### 2026-12-15 07:29:28 · rt · Complete host panel and resource AIR controls
python3 rt/scripts/water_cases.py run 256 and python3 rt/scripts/water_air.py. Metadata repacked with existing typed AIR round trip. Full host table rt/raw/water/admit-256.csv.

Next — One-group GPU pilot with unchanged and round-trip controls. Restrict wrong-width diagnostic to u32 with the smallest image first.

### 2026-12-15 07:30:30 · rt · Validation failure before pilot dispatch
python3 rt/scripts/water_device.py pilot run. All 16 strict PSOs created. Metal texture validation rejected a descriptor before any dispatch. Failure logged under rt/raw/water/pilot and original tester under rt/artifacts/water/depth-failure.

Next — Rebuild only the isolated device and timer host with explicit levels. Reuse all host proofs and libraries.

### 2026-12-15 07:30:37 · rt · Paired dimension queries in every retained Resolve graph
python3 rt/scripts/water_survey.py run. Inspect address ancestry and field extraction on 428 live getDimensions calls. See rt/raw/water/shapes.csv.

Next — Validate the actual pilot and measure separately. Use the larger coverage to prioritize the proof if timing warrants.

### 2026-12-15 07:31:41 · rt · Pilot verified width sensitivity and dead mip loop
python3 rt/scripts/water_device.py pilot run using corrected host, then water_runs.verify and negative. Inspect rt/raw/water/pilot2/results.csv. Uniform-width negative uses u32 only with the smallest texture first. Related host control binds every width as 512.

Next — Run ordered stage measurements on all four distinct correct mains in each compiler. Compare one to 32 textures and independently vary earlier owner masks.

### 2026-12-15 07:33:12 · rt · One and 32 descriptor measurements
python3 rt/scripts/water_runs.py run in progress. See rt/raw/water/measure-u{1,32}-{msc,direct}-a. Four distinct strict pipelines, ordered timestamps and eight independent outputs per interval.

Next — Check reverse orders. Trace rejection at the resource proof in a new isolated compiler based on ssa-mask.

### 2026-12-15 07:35:23 · rt · Field extraction, not an explicit size instruction
python3 rt/scripts/water_emit.py build base and then build check. Both traces preserve original SSA and DXIL. Read 9a6eb0b35e956927-check.log around blocks 870 and 872 plus descriptor_data in emit/lower.rs.

Next — Test default resource proof with the vector extraction counted as the access. Keep the scalar path unchanged.

### 2026-12-15 07:36:13 · rt · Existing proof accepts descriptor-data width extraction
python3 rt/scripts/water_emit.py patch inspect then width width-local. Compare live ssa, layout and DXIL in rt/artifacts/water. The only additional defined pattern is v_alignbit extracting two words with an associated 1D read on the same address.

Next — Apply the isolated candidate to all 131 graphs, recording refusals. Compare actual libraries and GPU results against the prior AIR changes.

### 2026-12-15 07:36:59 · rt · Width timings and wrong-uniformity control complete
python3 rt/scripts/water_runs.py run then control run. All 44 ordered panels in rt/raw/water/time.csv. Both compiler routes and reverse orders for eight cases. Wrong case limited to defined accesses with narrowest texture first.

Next — Cross-check the actual compiler outputs and include negative proof perturbations.

### 2026-12-15 07:36:59 · msc · Resource extension hits every paired query program
python3 rt/scripts/water_series.py emit. Compare emitted graphs, layouts, roots and flags. See rt/raw/water/emit.csv.

Next — Compile 125 variations via direct and MSC, compare 250 new archives. Exercise controls in the existing checker.

### 2026-12-15 07:38:18 · msc · Every proposed DXIL index is marked nonuniform
air/scripts/py rt/scripts/water_series.py direct and python3 rt/scripts/water_series.py msc. python3 rt/scripts/water_archive.py ir compares against original DXIL disassembly and both AIR graphs. Table in rt/raw/water/calls.csv.

Next — Run positive and negative tests on isolated compiler. Strict archive collection running under rt/raw/water/archive.log.

### 2026-12-15 07:40:30 · msc · Counterexample in the inherited retry proof
python3 rt/scripts/water_synth.py prepare test. Check synthetic changed s_andn2_wrexec_b32 s21,s23 instead of s21,s21. The checker accepted it. See rt/raw/water/retry-open.log, rt/artifacts/water/open-retry.rs. Never dispatch this control.

Next — Require the existing experimental inner_retry recurrence proof, recompile all 124 and compare to saved products. No runtime modification.

### 2026-12-15 07:41:30 · msc · Strengthened retry condition and minimal GFX10 corpus
Require the prior inner_retry SSA recurrence check in the private extension. python3 rt/scripts/water_emit.py patch then python3 rt/scripts/water_synth.py prepare test kernels all. python3 rt/scripts/water_rerun.py counter reproduces the alternating masks.

Next — Recompile all affected programs against saved bytes and execute the 6 synthetic tests on 32 textures. Strict archive and recurrence jobs still active.

### 2026-12-15 07:42:12 · msc · All compiler products survive the new guard
python3 rt/scripts/water_rerun.py run regenerated 132 products, including seven negatives and the combined candidate. python3 rt/scripts/water_archive.py direct msc then audit checked all 250 strict archives.

Next — Re-run 5 key distributions with actual generated compiler libraries. Then execute synthetic shader controls and compare alternate paths.

### 2026-12-15 07:43:10 · rt · Actual compiler libraries match all device controls
python3 rt/scripts/water_final.py run then report. Rechecked generator outputs against the pilot library hashes and admitted host references. Tables compiler.csv and deltas.csv.

Next — Continue synthetic controls across equivalent generation routes, including direct compiler export. Test broad-program transfer beyond the focus case after this milestone.

### 2026-12-15 07:46:36 · rt · Six routes on the same synthetic GFX10 inputs
python3 rt/scripts/water_synth.py live msc, air/scripts/py rt/scripts/water_backend.py, python3 rt/scripts/water_paths.py host post metal pilot. Test joint tag and width across 32 textures and the same indirect resource ABI.

Next — Run two orders, six texture counts and larger dispatches, then compare archives and elapsed times.

### 2026-12-15 07:47:11 · rt · One dispatch per interval is frequency sensitive
python3 rt/scripts/water_paths.py run. Single-dispatch 65536 lanes, six routes by six image counts and two rotating orders.

Next — Time batches of independent groups in a larger dispatch to separate timing overhead, then check AGX control flow.

### 2026-12-15 07:47:58 · rt · Larger independent groups isolate a real width cost
python3 rt/scripts/water_paths.py larger big, or review to re-audit. 32768 groups of 32, separate outputs. Same six paths and two orders.

Next — Compare the existing displacement recognizer across each archive and the broad screen. Keep candidate edges distinct from decoded execution.

### 2026-12-15 07:49:23 · agx · One fewer backward distance in all 248 Resolve pairs
python3 rt/scripts/water_edges.py. Read only. Apply the existing signed-distance screen to four repeats of each six-way test and each original / width main.

Next — Finalize the width milestone and investigate coverage on distinct complete programs. No control-flow patching.

### 2026-12-15 07:51:39 · rt · Width investigation audited and documented
sh rt/scripts/water_audit.sh and WIDTH.md, REPRODUCE.md#texture-width. Recomputed all CPU admissions, stage, output, clock and edge checks.

Next — Port the admission runner to another intact Resolve graph, starting from the other 70-read candidates. Keep all executable tests behind CPU checks.

### 2026-12-15 07:53:08 · rt · Other intact graphs need distinct layouts
python3 rt/scripts/sibling_scan.py first. Reuse typed CPU bytecode builder for all five 70-read Resolve candidates. No GPU submission.

Next — Survey all other retained Resolve programs. Diagnose incompatible static and dynamic layouts. Try validated CPU input transfer first.

### 2026-12-15 07:53:55 · rt · Static sampler counts split otherwise compatible root layouts
python3 rt/scripts/sibling_scan.py all tests the remaining 119. Compare layout lines to direct/scripts/rt_air.py.

Next — Separate root signature from sampler extent. Require the bound table and every active access to fit before GPU use. First reuse the two near neighbors.

### 2026-12-15 07:54:52 · rt · Typed scanner finds a 24-program set
python3 rt/scripts/sibling_scan.py more. Match the actual root signature separately from the static sampler extent.

Next — Construct a CPU-only runner with per-graph IDs from the scans and dynamic checks on all view and sampler selections. Use the same typed Metal host only if these pass.

### 2026-12-15 07:55:48 · rt · One-group CPU pilot reaches both other 70-read programs
python3 rt/scripts/sibling_cpu.py build pilot. Reuse typed host bytecode and walk.cpp, pass selected sites from the two scans and validate all executed descriptor types.

Next — Extend to 22 compatible slot sets. Check predicted visits, typed writes, guarded alternatives and entry layouts.

### 2026-12-15 07:56:22 · rt · Unchanged input fails early type checks on sixteen programs
python3 rt/scripts/sibling_cpu.py all. Follow the failing 1D handle back to its selector in 2302 and 6a20, then compare read sites in CPU logs.

Next — Test moving the synthetic first width index from word 1 to 2. Keep all failed logs, no device execution yet.

### 2026-12-15 07:56:46 · rt · Changed selector offset recovered four more programs
python3 rt/scripts/sibling_cpu.py next. Change buffer 97 word 2 on the 16 refused programs. Inspect sampleCmpLevelZero via Resolve.slots.

Next — Adapt the private eight-sampler host profile, bind comparisons only where the compiler declares them and use an ordinary dynamic sampler. Require checks again.

### 2026-12-15 07:57:45 · rt · All 22 candidate paths now complete one host group
python3 rt/scripts/sibling_case.py review build8 dual host. Validate annotated sampler uses and depth classes, use static 0 and 3 for comparisons, dynamic entries copy the ordinary sampler in 1.

Next — Independently predict projected masks and retry histories. Compare all four simulated policies per program, then dispatch small native checks.

### 2026-12-15 07:58:28 · rt · Twenty-two one-group host admissions
python3 rt/scripts/sibling_admit.py run all u32 1. Compare original, width-only, local-only, both. Leave the distinct scalar query untouched. Check live handles, repeated visits, output ownership, typed buffer pairs and guard image.

Next — Start larger CPU checks. Build combined products from the guarded compiler and run the three representative profiles first.

### 2026-12-15 07:59:49 · msc · Combined compiler products for twenty-two programs
python3 rt/scripts/sibling_series.py emit, air/scripts/py rt/scripts/sibling_series.py direct, python3 rt/scripts/sibling_series.py msc check. Reuse width-only and local-only controls.

Next — Run eight compiler libraries per admitted program. The larger CPU admissions are in progress.

### 2026-12-15 08:00:37 · rt · Eight-thousand-lane admission across 22 programs
python3 rt/scripts/sibling_admit.py run all u32 256. Cross-check only the first width selector as in compiler code. All paths record ordered cell visits and every late read.

Next — Follow small device profiles, then compare full dispatches in rotating order.

### 2026-12-15 08:01:14 · rt · Three resource profiles pass initial GPU controls
python3 rt/scripts/sibling_device.py run 8c99,6a20,2302,896c u32 1 probe. Compare MSC and direct at all four settings. Strict reload, saved outputs and independent CPU.

Next — Run larger rotating comparisons across all 22. First earlier mask is 39 control edges from the current path. Inspect its input predicate without modifying device code.

### 2026-12-15 08:02:25 · rt · Original timing host declines eight simultaneous libraries
python3 rt/scripts/sibling_device.py run all u32 256 a initially used 9 rounds. See rt/raw/siblings/clock-a.log and run-9a6e-u32-256-a/device.log.

Next — Use six rotating rounds in a private eight-library copy, add per-path image snapshots and keep the 48 interval cap.

### 2026-12-15 08:03:16 · rt · Found an input that executes the earlier traversal
Follow the predecessor CFG to b251 in 2302 and inspect v9152. Three necessary conditions include an ordered greater-than compare to a saturated float. Test 2.0 at record-zero byte 84 in buffer 52 via sibling_cpu.scenario early-u32.

Next — Quantify coverage on all profiles, check any missing late queries, then independently validate both sites on device.

### 2026-12-15 08:04:05 · rt · Earlier path provides both positive and placebo controls
python3 rt/scripts/sibling_early.py run. Use identical late width queries along both control paths. Inspect mask header counts.

Next — Admit all early profiles with the exact width and computed mask visit model. Reuse the archive from panel a for subsequent runs.

### 2026-12-15 08:05:51 · rt · Earlier branch confirmed across the larger dispatches
python3 rt/scripts/sibling_admit.py run all early-u32 1 and 256. For two-site candidates permit only the first eligible site to run. For the others expect no visits to a selected loop.

Next — Check sensitivity to light selection as a separate test.

### 2026-12-15 08:05:51 · rt · Inactive selected masks do not imply inactive lighting
python3 rt/scripts/sibling_sense.py run. Test shared triples, empty cells and eight-unit intensity in 132 CPU controls. Inspect both outputs.

Next — Confirm device sensitivity at fixed load and locate unselected traversals with the same behavior. Warm archive reader built for later measurements. First GPU panel active.

### 2026-12-15 08:07:22 · rt · All 176 strict program configurations pass the first large panel
python3 rt/scripts/sibling_timer.py then python3 rt/scripts/sibling_device.py run all u32 256 a. Six rotating rounds of eight dispatches per point, one snapshot for each of eight copies and guard per library.

Next — Strictly reopen identical archives for reverse order, earlier path with seven inactive controls and shared triples. Shared-triple CPU passes underway.

### 2026-12-15 08:08:09 · rt · Shared triples retain all useful visits
python3 rt/scripts/sibling_admit.py run all shared32 1 and 256. All eight cells now store 7, so there are still three useful bits per lane.

Next — Cross-check the measured comparisons including the bypass and shared controls. Probe nested first-lane dependencies in the bypassed loop on 9a6e.

### 2026-12-15 08:08:48 · rt · Reverse and early panels separate active and inactive loops
python3 rt/scripts/sibling_cache.py then sibling_device.py run all u32 256 b and run all early-u32 256 a then b. python3 rt/scripts/sibling_summary.py review u32 early-u32. Reopen archives from the first panel, fail on miss and compare each body.

Next — Compare shared triples and audit every program and snapshot. Begin host-only tests of the three nested selections in an earlier non-selected loop.

### 2026-12-15 08:09:55 · rt · Shared bits eliminate almost all local-mask benefit
python3 rt/scripts/sibling_device.py run all shared32 256 a then b. python3 rt/scripts/sibling_summary.py review. Check cached archive identities and compare view 292.

Next — Finish the stored-data audit and commit the multi-program milestone. Keep the three inner first-lane calls in b516 as the next candidate.

### 2026-12-15 08:11:28 · rt · Multi-program Resolve experiment audited
sh rt/scripts/sibling_audit.sh. See RESOLVE-PANEL.md and REPRODUCE.md#resolve-panel. Host bytecode, 48-interval panels, cached PSOs, snapshots and rejections under rt/{artifacts,raw}/siblings.

Next — Next investigate the three nested first-lane values in b516 reached through b488 on early 9a6e. Inputs depend on the traversal bit, fixed root 73 and outer counter. Never assume first-lane is pure without proving its argument is uniform at the original use.

### 2026-12-15 08:12:53 · rt · Nested scalar selection reached and differentiated on CPU
python3 rt/scripts/nested_cpu.py build plain first all. Early 9a6e, type 3 set in slot 73 word 6 and two unit directions in half pairs. Record lanes, masks, first values and selected byte offsets. See rt/raw/nested.

Next — Find an observable counterexample and verify finite operands. Determine what dependency proof can make the combined replacement safe.

### 2026-12-15 08:13:20 · rt · Three nested reads depend on the current record
python3 rt/scripts/nested_cpu.py shared unit shift plus tilt. Trace b516 and its input slice. Compare raw inputs to what the inner selection returns.

Next — Inspect payload formation and find inputs that propagate the internal mismatch to an observable word. Keep conditional uniformity distinct from purity.

### 2026-12-15 08:14:17 · rt · Observable failure when traversal moves without its consumers
python3 rt/scripts/nested_cpu.py lit-shift lit-plus lit-tilt lit-all. Slot 73 packed field pairs at bytes 12,28,40 raise otherwise zero attenuation. Check complete 292 writes.

Next — Match per-lane access and handle footprints including later participation. Prepare three AIR substitutions on each backend and compare edited GPU outputs. Isolate later optimization as an independent factor.

### 2026-12-15 08:15:40 · rt · Independent address and predicate checks for eight nested inputs
python3 rt/scripts/nested_admit.py audit 1. Trace operand, first lane, active mask, per-lane position and record offset at three nested sites, with the altered outer controls and their original.

Next — Scale to 8192 lanes and replay the eight one-group pilots with the compiler-generated controls edited only in AIR.

### 2026-12-15 08:16:35 · rt · Manual AIR variants rebuilt for both routes
With the Metal tools on PATH use python3 rt/scripts/nested_air.py prepare host. Match six calls in both versions and reassemble via the earlier AIR packer.

Next — Verify strict archive hits, then compare complete buffers against stock and the known wrong model. Time only paths with validated results.

### 2026-12-15 08:17:08 · rt · Device confirms the exact nested mask counterexample
python3 rt/scripts/nested_admit.py run 256 and python3 rt/scripts/nested_device.py run 1 check. 8 inputs, 2 backends, 4 variants. Separate strict pipeline lookup per run.

Next — Check all larger outputs and compare directional times. No compiler extension before hardware evidence.

### 2026-12-15 08:17:43 · rt · Larger execution exactly reproduces both models
python3 rt/scripts/nested_device.py run 256 check. Inspect compare-256-check.csv for 64 cases.

Next — Measure corrected variants on both paths. Never score the incorrect control as an improvement.

### 2026-12-15 08:18:23 · rt · The combined nested fix saves GPU time
python3 rt/scripts/nested_device.py run 256 a then b. python3 rt/scripts/nested_audit.py review. All 128 timing rows match their individual models, including known wrong controls, across 768 stage intervals.

Next — Investigate a guarded compiler implementation only for operands uniform inside the original bit iteration. Prove dependencies, challenge lane/loop/record and floating-point assumptions.

### 2026-12-15 08:22:19 · rt · Narrow uniformity screen finds twelve extra sites
python3 rt/scripts/nested_guard.py screen. Require a converged eight-word induction plus an independent watchdog, ctz of the broadcast, closed literal and arithmetic dependencies, and a single fixed typed raw view. Initial empty-preheader screen retained in rt/raw/nested/empty.csv.

Next — Inspect nonempty preheaders and reversed latch separately. Challenge the test with malformed graphs and lane inputs. Compare compiler products with manual edits.

### 2026-12-15 08:22:59 · rt · Latch and preheader variants expose nine external terms
Repeat nested_guard.py screen allowing the paired exit tests ==8 or >=16384, or continue tests !=8 and <16384, plus straight-line arithmetic before the word loop. Retain preheader.csv.

Next — Trace those adds to their definitions. Accept only when all inputs also pass the original uniformity proof.

### 2026-12-15 08:23:53 · rt · Uniform word arithmetic raises conditional coverage to nineteen
python3 rt/scripts/nested_guard.py screen [empty|preheader] reproduces earlier screens. Default traces preheader additions and shifts to the same two roots. Check all nested inputs together.

Next — Run negative controls. Perform private live compiler emission, compare AIR and AGX for both backends and retest admitted programs.

### 2026-12-15 08:24:32 · rt · Selector rejects all 237 graph mutations
python3 rt/scripts/nested_negative.py. Reparse mutated text for five structural classes and generate no device submission. Change a root to lane mask, one nested operand, exit, stride, bounds, read, overload, bypass, side effect or state use.

Next — Require one indivisible compiler record per site and verify unchanged off-target hashes.

### 2026-12-15 08:25:03 · rt · Private WinMac compiler emits the nested unit
python3 rt/scripts/nested_emit.py build then emit 9a6e. Diff live graph against original. Corrected the audit to account for exactly three dead values.

Next — Emit all 131 programs. Verify edits and no-hit hashes. Recreate libraries and archives on both paths.

### 2026-12-15 08:25:53 · rt · Nineteen nested compiler hits with 112 unchanged controls
python3 rt/scripts/nested_emit.py emit. Fix the CLI hash resolver for full Gather IDs and compare all available reference hashes, binding layouts, live edges and definitions.

Next — Test the 38 converted products and compare manual reference native bodies. Establish which subset can be replayed with nonzero nested branches.

### 2026-12-15 08:26:22 · rt · Both backends drop precisely the planned calls
With Metal tools on PATH, air/scripts/py rt/scripts/nested_series.py direct, python3 rt/scripts/nested_series.py msc, then python3 rt/scripts/nested_series.py calls. Reuse the PR58 adapter and WinMac SSA emitter.

Next — Archive 38 strict pipeline controls. Verify native hashes for the manual reference and compare candidate results against CPU over the previously admitted seven.

### 2026-12-15 08:27:53 · rt · Guarded compiler reproduces manual native bodies
python3 rt/scripts/nested_series.py archive native. Save strict standalone archives and extracted functions, compare against the same backend and manual combined edit.

Next — Check all seven admitting earlier loop controls against per-program host evaluation. Avoid performance claims from the archive sizes.

### 2026-12-15 08:28:09 · rt · Counterexample crosses all seven compatible programs
python3 rt/scripts/nested_panel.py build and run 1. Instrument program-specific word, ctz and offset operands derived from the selector, verify full masks, stored words, unchanged guards, visits and admissible handles.

Next — Run 256 host groups. Reuse admitted synthetic fixtures and strict PSOs for unmodified vs compiler-changed hardware execution.

### 2026-12-15 08:29:24 · rt · All eighty-four compiler replay controls agree
python3 rt/scripts/nested_replay.py build then run check. Reuse exact strict archives for four-way MSC and direct, before and after the compiler edit. One group in each of seven programs and three workloads.

Next — Check the larger host panel and time in two orders with stage timestamps and output snapshots.

### 2026-12-15 08:30:10 · rt · Large nested host panel admitted
python3 rt/scripts/nested_panel.py run 256. Require the same handle, visit, sample, address and sentinel checks on all 8192 lanes.

Next — Measure the 7 x 3 x 4 panel twice. Re-read archived hashes and guard data from every submitted variant.

### 2026-12-15 08:30:32 · rt · First ordered compiler measurements
python3 rt/scripts/nested_replay.py run a. Use the preloaded archives and four-way timing harness.

Next — Test reversed order b and verify the saved outputs independently.

### 2026-12-15 08:30:52 · rt · Reversed nested replay also matches
python3 rt/scripts/nested_replay.py run b. Reverse the four libraries and rotate twelve rounds, each over eight independent output sets.

Next — Recompute paired deltas from saved rows. Record dependence on ownership diversity.

### 2026-12-15 08:31:44 · rt · Nested panel verification and directional benefit
sh rt/scripts/nested_verify.sh. Cross-check raw negative cases, stage counts, archive hashes, input and output files and 2016 timestamp intervals in the new compiler series.

Next — Document. Test the word-index assumption on one or more nonzero words, including an empty gap, before widening claims.

### 2026-12-15 08:33:32 · rt · Trace the record selector beyond word zero
Inspect b468 through b488 of the original live graph and typed input recipe. Slot 89 uses eight uints per cell, first seven flags in word 0 and 24 high bits for direct records.

Next — Extend only the local trace arrays to eight positions per lane. Test empty words, bounded shifts, branch membership and the last possible record.

### 2026-12-15 08:34:46 · rt · Nine multiword host pilots
python3 rt/scripts/word_cases.py build and pilot. Use the nested interpreter headers before the earlier Resolve ops header. Add per-word counters and record-specific packed data. Reuse the same live graphs and compiler builds.

Next — Independently reconstruct every active mask, operand and offset. Check handle ranges when secondary typed loads enter.

### 2026-12-15 08:35:29 · rt · Independent CPU check for nonzero words and partial exits
python3 rt/scripts/word_check.py audit 1 focus. Derive active sets from table flags, per-lane rank and bit. For each word recompute first owner, source operand, offset and membership independently. Check later texture partitions too.

Next — Exercise the same nine controls on all seven typed programs. Keep the known incorrect implementation host-only in this panel.

### 2026-12-15 08:35:47 · rt · All seven programs admit every mask position test
python3 rt/scripts/word_check.py run 1 all. Require valid reads, eight-word visits, first lane equality before transformation, bit-correct payloads and representative addresses.

Next — Use the exact prior PSOs for all one-group cases. Measure the high-iteration, gap, skew and shared variants at 8192 lanes on 9a6e.

### 2026-12-15 08:36:08 · rt · All-word and gapped workloads ready at larger scale
python3 rt/scripts/word_check.py run 256 focus. 8192 lanes, four inputs, all host positions and downstream checks.

Next — Run one group with every admitted program. Submit only previously verified exact libraries and archives for timing.

### 2026-12-15 08:36:52 · rt · All 252 one-group GPU results match the multiword model
python3 rt/scripts/word_replay.py run check. Load frozen stock and changed archives for both routes across seven shaders and nine cases.

Next — Time four profiles in both orders. Recompute per-interval effects.

### 2026-12-15 08:37:33 · rt · About 22 percent faster with eight populated words
python3 rt/scripts/word_replay.py run a and b then summary. 32 timed variants, 384 stage intervals at 8192 lanes. Compare stock against previously checked paired compiler bodies.

Next — Test held-out word patterns against a prediction frozen from these four training cases, using per-word union count minus maximum owner count. Compare against lane-visit estimate.

### 2026-12-15 08:38:30 · rt · Freeze two cost predictions before further device trials
python3 rt/scripts/word_forecast.py plan. Prior 4 inputs fit two zero-intercept estimates pooled over routes and orders. Lock predictions.csv before dispatch, SHA-256 a6b192566f38053b47819e3c530374f4b85027d7023260ab6f26428b8c1dd7c8.

Next — Check all eight input hashes and CPU models. Test unmodified compiler products on the held-out trials.

### 2026-12-15 08:39:12 · rt · Eight prediction controls pass device output checks
python3 rt/scripts/word_forecast.py cpu run 1 and run check. Fix the imported sweep scope after its eight intended panels tried to locate a ninth CPU record. Re-read with audit check, no further submission.

Next — Verify large host cases and both orders against the frozen costs.

### 2026-12-15 08:39:18 · rt · Frozen fixture hashes and model visits matched at 8192 lanes
python3 rt/scripts/word_forecast.py cpu run 256. Check every saved config digest against the predeclared inputs.

Next — Measure two orders and compare paired time differences against both fixed predictions.

### 2026-12-15 08:39:58 · rt · Ownership permutation distinguishes two cost models
python3 rt/scripts/word_forecast.py run a then b and summary. Compare medians of four paired differences per unseen input. Keep raw intervals.

Next — Retain unmodified results. Check a fresh order at fixed profile set with the same archives once, without refitting. Record spread.

### 2026-12-15 08:40:43 · rt · Third timing panel detects a large change in GPU conditions
python3 rt/scripts/word_repeat.py run. Different order of profiles and libraries, all inputs, archives and output checks unchanged.

Next — Check timestamp calibration and within-panel ranges. Retain all orders and pause further timing if the machine is contended. Return to compiler artifact analysis.

### 2026-12-15 08:41:30 · rt · Independent clocks confirm the timing change
python3 rt/scripts/word_clock.py recomputes all 1152 held-out interval durations, verifies sample calibration against Mach and CPU time, and compares the span with command-buffer time. Read only pmset -g therm and aggregate AGXAccelerator statistics after submission.

Next — Preserve the timing failure with the two earlier orders. Close the checkpoint and focus on native code analysis without timed GPU load.

### 2026-12-15 08:42:28 · rt · Multiword milestone and switch to native analysis
Read WORDS.md and NESTED.md. sh rt/scripts/word_audit.sh plus python3 rt/scripts/word_clock.py pass using retained artifacts. Keep all orders.

Next — Switch to AGX. Use the previous 914 unrecognized selector regions to improve recognition and operand framing. Freeze before independent compile-only testing. Retain original recognizer and earlier held-out result.

### 2026-12-15 08:43:41 · agx · Expanded exp and log training set recovered
Read holdout.csv under agx/artifacts/elementary/sites, including all 262 paired MSC and direct archive comparisons from the previous attribution study. Inventory independent .metallib.archive.bin files under msc/artifacts.

Next — Fit a revised static region recognizer, verify no training misses or extra matches, hash before executing held-out tests.

### 2026-12-15 08:44:23 · agx · Expanded selector detector frozen on all prior RT observations
python3 agx/scripts/exp_fit.py. Compare selector positions and direction against prior differential offsets and hashes plus synthetic layouts. Lock exp_window.py at d29679a36a2891596a896c3304264bd6d9a97ef58f7e9855a3b02af693f9e689.

Next — Inventory independent panels without touching this fit. Count potential controls, check original bytes before joint log/exp swaps. Avoid timing.

### 2026-12-15 08:44:49 · agx · Independent archive and AIR inventory confirmed
python3 agx/scripts/exp_corpus.py. Prefer one available reference configuration per previously unseen hash, derive geometry from DXIL, require library, original AIR, and native archives.

Next — Compile controls and joint log/exp swaps. Separate mismatched or perturbed controls before scoring.

### 2026-12-15 08:45:46 · agx · An independent program has more selectors than targeted AIR calls
Inspect 1c4b in the new exp_score.py offline run. Inspect 0452 misses. Both controls recompile to their original bodies.

Next — Complete offline differential comparisons, check baseline mismatches via runtime PSO archives and use individual log↔exp controls for 1c4b.

### 2026-12-15 08:46:45 · agx · One AIR call reaches four native offsets
python3 agx/scripts/exp_one.py run 1c4b fd46 with the Metal toolchain on PATH. Compile individual sign-independent log/exp changes only after a matching control.

Next — Inspect enclosing AIR loops, the four matching native regions and independent pairs. Test any further joint surplus cases.

### 2026-12-15 08:47:23 · agx · A second program maps one exp call to six selectors
python3 agx/scripts/exp_one.py run ff6f. Verify that all individual edits change only jointly attributed selector bytes and no target is counted twice.

Next — Recover natural loops in the input AIR, test unroll control metadata where evidence supports it, and check paired perturbations for fd46.

### 2026-12-15 08:47:57 · agx · Shared operands resolve the seven-to-five case
python3 agx/scripts/exp_group.py run fd46. Try all six pairs of calls whose single edits changed length. python3 agx/scripts/exp_score.py offline run now complete.

Next — Recompile those ten with runtime archive creation and no dispatch. Inspect the last two positive-count mismatches and all copied selector regions.

### 2026-12-15 08:48:36 · agx · Two further controls show a single log lowering twice
python3 agx/scripts/exp_one.py run 17af 5567. Verify all singletons jointly cover the seven AIR sites and nine selector changes.

Next — Compute CFG dominators and loops from every named LLVM label. Check conditions controlling duplication and exact target sets, including a negative control.

### 2026-12-15 08:49:37 · agx · Runtime PSOs recover ten mismatched controls and reveal two unstable edits
python3 agx/scripts/exp_score.py runtime run on only unmatched baselines followed by python3 agx/scripts/exp_cfg.py. Require each named predecessor set and compute dominators, natural loops, explicit cycle reachability.

Next — Use masked branch controls at a four-predecessor upstream join. Check joint perturbation on each smaller masked body, and narrow the unstable pair of larger programs.

### 2026-12-15 08:50:36 · agx · Upstream edge interventions change noncyclic duplication
python3 agx/scripts/exp_fanin.py run. Force true, false or unchanged predicates along the source path to AIR b6660 on 1c4b. Recompile both forms of value 6941 on every variant.

Next — Test terminal exp triples as an explanation for two unscorable full-module swaps, then isolate other groups if necessary.

### 2026-12-15 08:51:33 · agx · Ninety-nine percent selector recall and a full negative set
python3 agx/scripts/exp_score.py offline audit and runtime audit. python3 agx/scripts/exp_metrics.py. Compare exact archive digests and per-window novelty against frozen training windows.

Next — Inspect isolated prefix swaps for the excluded hashes. Extend to independent synthetic and compute controls if feasible.

### 2026-12-15 08:51:44 · agx · Terminal exp triples are independent of the length failures
python3 agx/scripts/exp_chunks.py run tail prefix. On 4a55,6a19 hold the final three calls fixed or swap only them.

Next — Partition by source op and by contiguous call groups to find an independent stable subset.

### 2026-12-15 08:52:43 · agx · Instability persists across large subsets, missed exp calls have a sign input
python3 agx/scripts/exp_chunks.py run exp2 log2 r1-96 notr1-96. python3 agx/scripts/exp_one.py run 0452 cbf9 73ac. Inspect the adjacent AIR definitions and one-to-one evidence.

Next — Test the constant separately and in the complement. Test removing fneg without touching the unary op. Use independent positive, negative, abs and negative-abs compiler donors for validation.

### 2026-12-15 08:53:20 · agx · Zero-input log is independently unstable
python3 agx/scripts/exp_chunks.py run r29-29 notr29-29. Change the single zero-argument log or all other operands in both outliers.

Next — Keep the full-module exclusion. Focus on operand signs and distributed independent evidence where unchanged controls exist.

### 2026-12-15 08:53:53 · agx · Six compiled sign interventions change one bit each
python3 agx/scripts/exp_sign.py run. Bypass the defining fneg only for the chosen exp input and compare with its exact-baseline main.

Next — Test the apparent 0x40 field on signed synthetic inputs, including complementary absolute-value and negative-absolute cases and active components.

### 2026-12-15 08:55:08 · agx · Sign and magnitude pilot separates three encodings
python3 agx/scripts/sign_controls.py run pilot and audit pilot. Execute 28 unary cases with two raw dyadic datasets, sign-correct domains and strict archive reloads. Compare all 512 words.

Next — Freeze predictor. Test other component indices, several output offsets and independent four-channel mixtures. Only execute synthetic substitutions that exactly reproduce a compiled donor.

### 2026-12-15 08:55:41 · agx · Freeze 194 additional signed predictions
python3 agx/scripts/sign_test.py prepare pilot other mix. Hash full proposed native bodies for 72 scalar and 122 mixed candidates from unmodified controls. Use plan pilot for exact match without execution.

Next — Run other and mix donors, compare frozen whole bodies then execute only exact changed donor predictions against both signed datasets.

### 2026-12-15 08:56:36 · agx · Frozen signed controls predict all supported donors
python3 agx/scripts/sign_controls.py run other mix then python3 agx/scripts/sign_test.py plan other mix. Also extend exp_one.py to 87bf,9f01 and rerun exp_sign.py.

Next — Execute 186 changed compiler-donor matches on two datasets. Inspect if WinMac GFX10 directly generated the ten negative operands.

### 2026-12-15 08:57:19 · agx · Signed modifiers verified by 372 strict edited archive executions
python3 agx/scripts/sign_test.py run pilot other mix. Re-read all controls and edits with sign_controls.py audit and sign_test.py audit. Every edit is in a synthetic library, tagged entry, two signed input datasets.

Next — Switch to msc in a private compiler copy. Determine whether ten fneg sources can be identified as GFX10 operand modifiers and confirmed through full rebuild. Then finish sign attribution documentation.

### 2026-12-15 08:58:48 · agx · Signed selector milestone and compiler handoff
sh agx/scripts/exp_verify.sh. See MODIFIERS.md and REPRODUCE.md. Preserve the earlier masks, the new frozen score, and the unresolved length failures.

Next — Switch to msc. Inspect source GFX10 operands of 0452, 87bf, 9f01, cbf9 and 73ac via a local extension of the earlier sign mapper. Keep inputs unmodified.

### 2026-12-15 08:59:54 · msc · Ten source negations recovered on Wave64 GFX10
Compile msc/src/sign_pcs.rs against the existing private debug winmac_shader rlib and inspect the five local inputs in agx/raw/elementary2/fneg.csv. Direct rustc linking to release LTO objects failed due to LLVM23 versus Apple LLVM21.

Next — Apply in-memory edits in a disposable WinMac copy before range analysis. Re-decode all and compare every field. Verify the same five unedited DXIL hashes before conversion.

### 2026-12-15 09:02:32 · msc · Five DXIL controls reproduce with all 75 perturbations distinct from baseline
Toggle the negation and absolute input fields of two decoded v_exp_f32 sites before analysis in a private Rust copy. python3 msc/scripts/sign_trace.py pcs build emit verify

Next — Convert all 80 with the existing adapter, compare exact variants at each layer.

### 2026-12-15 09:03:40 · msc · 256 source-to-IR chains preserve both fields
Reuse PR58 converter and DXC dump, follow definitions from DXIL unary 21 and AIR fast_exp2 through sign and fabs back to operands. python3 msc/scripts/sign_trace.py msc && python3 msc/scripts/sign_score.py start ir

Next — Compare unchanged libraries compiled by metal-nt for G17g and G17S and by runtime archive creation with the ten previous one-call AIR controls.

### 2026-12-15 09:04:39 · msc · All 240 full mains match a prediction from two source fields
Compile each original MSC metallib for applegpu_g17s and g17g and create PSOs with the existing runtime archive helper. python3 msc/scripts/sign_score.py start g17s g17g runtime && python3 msc/scripts/sign_score.py audit ir g17g g17s runtime

Next — Record sign transfer separately from the frozen score, check another independent family of traces for a practical device experiment.

### 2026-12-15 09:05:14 · msc · Source attribution complete, move to intact Gather
Run both sign audits above. MODIFIERS.md records the program offsets, predicted XORs, controls and limits.

Next — Profile costs on complete Gather replays, checking which controls and resource operations can be isolated safely. See WHOLE-GATHER.md and EXP.md.

### 2026-12-15 09:07:40 · rt · A sparse volume-store loop dominates modeled Gather texture visits
Add population histograms to the existing host SSA interpreter. python3 rt/scripts/gather_flow.py run then audit. Count each non-phi interpreter operation once per visiting 32-lane group. Keep per-lane totals and per-block histograms.

Next — Try a local unroll control then a cooperative 32-lane rewrite with original bounds and a fallback for partial participation. Confirm both volume outputs and untouched cells.

### 2026-12-15 09:09:35 · rt · First store controls assembled for MSC and direct AIR
Parse the two write-only volume operations and their induction variables, reuse the body for a zero-start specialization and four-way unroll. python3 rt/scripts/column.py run noop u1 u4

Next — Run unedited, neutral reassembly and both interventions on resident inputs, build a separate cooperative alternative.

### 2026-12-15 09:10:24 · rt · Zero-start specialization did more work on first resident test
Keep normal fallback and compare 1× vs 4× copies of two stores, preserving all ten texture outputs. python3 rt/scripts/column_replay.py run start-0 776d 0 8 msc msc-noop msc-u1 msc-u4

Next — Gather order and active controls and test changing lane use.

### 2026-12-15 09:10:34 · rt · Unroll regression survives order reversal and direct emission
python3 rt/scripts/column_replay.py audit start-0r start-0d start-3. Full exact comparison with prior synthetic stock after 8 rotated trials per case.

Next — Check the distinct cooperative alternative on both routes. Include forced fallback and confirm all variants against original device surfaces.

### 2026-12-15 09:11:40 · rt · Full-group column sharing regressed by up to 8× despite exact outputs
At a reconvergence require an all-ones ballot and zero start for every writer. For each writer shuffle its coordinates, six color values and threshold. Lanes store z, z+32 and a four-lane tail. Force a failed ballot in a separate control. python3 rt/scripts/column.py run team reject && python3 rt/scripts/column_replay.py audit team-0 team-3

Next — Isolate the cause using equivalent MSL and permuted physical volumes. Distinguish shader structure and write locality before any broad pass.

### 2026-12-15 09:13:19 · rt · Changing physical axes isolates most of the cooperative slowdown
Increase both test output depths to 86 for a square X/Z plane, reset both volumes between builds, transpose all 3D destinations only in selected builds and inverse transpose on readback. python3 rt/scripts/column.py run noop-axis team-axis && python3 rt/scripts/column_axes.py. Audit axis-0 axis-0r axis-3 with column_replay.py.

Next — Check the retained physical image bytes, and separate storage effects, scheduling and data layouts with single-command runs and MSL.

### 2026-12-15 09:14:10 · rt · Physical image guards survive the transpose test
Compare raw images to the previous stock GPU result using independent strided byte streams before host transposition. python3 rt/scripts/column_physical.py axis-0 axis-0r axis-3

Next — Repeat inside separate compute-only commands for private and shared outputs, preserving 8 independent working sets.

### 2026-12-15 09:15:33 · rt · Isolated GPU command durations confirm the layout sensitivity
Use one compute-only command with eight independent sets. Blit all resets outside timing. Run shared vs private output volumes on otherwise identical geometry. python3 rt/scripts/column_command.py, column_replay.py audit axis-iso{0,1}-m{0,3}, column_physical.py with the same arguments.

Next — Make a uniform dynamic axis choice in one native main and test alternative traversal with identical logical storage on the device. Use a standalone MSL store reference.

### 2026-12-15 09:17:04 · rt · Identical native code still shows a large change with one coordinate bit
Reserve the unused first root word of these two fixtures as a uniform switch. Select XYZ or ZYX at each store. python3 rt/scripts/column.py run switch squad && python3 rt/scripts/column_toggle.py host. After dispatch check column_toggle.py and column_physical.py on axis-iso1-toggle{0,3,D}.

Next — Try reordering the classification list alone for identical original shader and layout. Follow with MSL controls.

### 2026-12-15 09:18:09 · rt · Tile order alone moves GPU time by several times at fixed shader and output layout
Use unchanged PR58 MSC output at original dimensions. Permute only the 1,024 classification entries. python3 rt/scripts/column_order.py host then audit order0-776d-{0,3} order1-776d-{0,3}r via the same script.

Next — Follow up with matched tile shape tests and an isolated MSL volume writer. Check how upstream work lists are built before applying any reordering.

### 2026-12-15 09:19:19 · rt · The first full volume suite passes all retained checks
Regenerate the 20-case index then audit saved clocks, executable and library hashes, output images, list permutations and runtime switch pairs. python3 rt/scripts/column_suite.py audit.

Next — Preserve the first milestone and isolate the volume writes in a synthetic MSL writer using the validated host program and prior stock outputs.

### 2026-12-15 09:20:55 · rt · The volume fixture reconstructs from a compact column record
Instrument the existing Gather interpreter at both volume stores. python3 rt/scripts/store_records.py run and audit. Save writer, pixel, alpha threshold and original GPU colors for an isolated schedule reference.

Next — Use direct MSL texture arguments and replay the same logical writes for isolated timing evidence.

### 2026-12-15 09:23:11 · rt · MSL store-only replay reproduces the expensive schedules
Use 48-byte input records, direct texture parameters and a single MSL PSO. Dispatch matching 1,024 groups, time eight sets on an isolated command, compare every voxel. python3 rt/scripts/store_bench.py audit pilot second.

Next — Test the same native writer with physical X/Z changes. Distinguish dense packing vs order and test sparse, nonuniform ownership when scheduling equivalent writes.

### 2026-12-15 09:23:49 · rt · MSL inversion separates direction of stores from lane population
Use the same MSL main with a uniform switch between XYZ and ZYX, modes 3 private and 0 shared in reverse order. python3 rt/scripts/store_bench.py audit layout layout-rev.

Next — Try a guarded emission of records to a temporary buffer and a dense end pass. Include clearing, a dependency, both dispatches, archive capture and full 10-image comparison. Preserve original single-pass fallback.

### 2026-12-15 09:25:12 · rt · Twelve two-pass producer variants assemble and keep the original slow path
Replace the edge before the final 68-layer loop in private AIR, require bounded XY, zero start and nonnegative cutoff, store a 48-byte record through slot 319. python3 rt/scripts/defer_volume.py build and audit.

Next — Bind eight distinct 178,176-byte arrays with guards. Time and verify complete outputs and intermediate records on all, partial and nearly rejected cases.

### 2026-12-15 09:26:35 · rt · Dense second pass wins the first complete synthetic test
Add eight guarded temporary arrays at heap record 319. Use one clear, first encoder, tracked dependency and MSL writes to unchanged 86×43×72 textures per measured command. python3 rt/scripts/defer_run.py run pilot 776d 0 0 row 8 msc msc-clear msc-first msc-half msc-emit

Next — Try both compilers and programs on divergent modes, shuffled inputs and private storage. Compare performance only after exact validation.

### 2026-12-15 09:27:02 · rt · Timing gain survives direct AIR, private volumes and a second complete shader
Run and audit five panels via python3 rt/scripts/defer_run.py audit heavy sibling reverse dense stride. Time a zero fill and both compute encoders together. Compare final images and all eight producer lists with original outputs.

Next — Evaluate the other validated modes. Find nonzero and sparse depth ranges by tracing the preceding store loop and controlling input tables. Establish how many graphs have this shape.

### 2026-12-15 09:27:43 · rt · All six synthetic modes improve with complete zero-start deferral
Complete the remaining four profiles with both routes, one row list, alternating build order and both volume storage modes. python3 rt/scripts/defer_run.py audit mode1 mode2 mode4 mode5.

Next — Set nonzero depths through the original table. Record all real store intervals from the host interpreter before authorizing any modified synthetic dispatch.

### 2026-12-15 09:28:55 · rt · Two short probes expose an earlier interval and nonzero starts
Trace the pair of loops in the independent interpreter. Leave the shader unchanged. Vary distance, scale and slope at raw table 24 bytes 576,592,596. python3 rt/scripts/depth_profile.py build then run 776d 32.

Next — Check 1,024 groups at additional small distances to push more work into the first loop. Preserve negative cases and constrain the new tests to checked ranges.

### 2026-12-15 09:29:16 · rt · The first loop can issue almost all writes
python3 rt/scripts/depth_profile.py run 776d 33 high high2 full mix mid2 units short2 tiny. Sweep distance below one within scale log bounds. Track start, end, cutoff, pixel owner and overlap separately.

Next — Run the full grids and check interval counts and overlap. Test tail-only first, then an ordered multi-interval strategy if indicated.

### 2026-12-15 09:29:43 · rt · Thirteen full synthetic grids contain one to five runs per owner
python3 rt/scripts/depth_profile.py run 776d 1024 base short b1 b4 curve high high2 full mix mid2 units short2 tiny. Group the observed records by column and expand every half-open interval in issue order.

Next — Check the modified original table on the device and measure split costs using single dispatches. Preserve ordered intervals with explicit fallback for overflow or invalid bounds.

### 2026-12-15 09:31:09 · rt · Single-dispatch tail path is ready for variable starts
Use depth_tail.py build. Check all observed intervals in order before dispatch. Reserve zero for an empty record and use start+1 for nonempty. Keep the previously tested original fallback for out-of-domain starts.

Next — Cross-check stock vs split at nonzero starts and recover actual device intervals independently from recorded stores.

### 2026-12-15 09:32:13 · rt · Variable tails are correct in a single-command replay
python3 rt/scripts/depth_replay.py run head 776d short tail 0 row 1 12 msc msc-clear msc-emit msc-tail direct-tail. Use one group grid per pass. Compare all original surfaces and re-evaluate every emitted record against stock.

Next — Check short and long tails and repeat a subset on the sibling program. Select next intervention using the end-to-end costs.

### 2026-12-15 09:32:54 · rt · Tail-only cost depends on the interval distribution
12 one-dispatch trials per build for t-base t-b1 t-b4 t-curve t-high t-high2 t-full t-mix t-mid2 t-units t-short2 t-tiny via depth_replay.py. Run depth_profile.py run 8bbc 1024 base short high full mix curve before sibling dispatch.

Next — Test bounded interval lists for both loops using the same profiles. Isolate overflow cost. Verify a subset with eight-dispatch timing.

### 2026-12-15 09:36:33 · rt · Both volume loops can emit bounded lists in AIR
Compile spans.metal and use python3 rt/scripts/depth_spans.py build span6 span1. Add an ordered header per column and two uint4 records per range. If full or invalid, block further appends and preserve later in-place stores via a 68-bit write mask.

Next — Evaluate a profile with 172,105 earlier writes. Validate emitted colors, ranges, masks, sentinels and complete images including an intentional one-slot overflow.

### 2026-12-15 09:36:52 · rt · All intervals and the one-slot fallback execute correctly
python3 rt/scripts/depth_replay.py audit coverage overflow. On the high profile verify all 13,128 records and 242,760 voxels or limit to one event per column. Include a stock-with-empty-list control.

Next — Vary the interval pattern, separate producer and consumer timing, and replace per-range counter round trips with SSA state if the producer is expensive.

### 2026-12-15 09:37:30 · rt · The initial range list loses its benefit when writes split repeatedly
python3 rt/scripts/depth_replay.py audit span-base span-short span-full span-mix span-b4 span-mid2 span-tiny. Use matching independent sets, unmodified and two-pass MSC and direct libraries on seven fixtures.

Next — Instrument the two compute encoders with timestamp counters and retain enclosing durations. Isolate producer state traffic and post-pass scheduling.

### 2026-12-15 09:39:03 · rt · The second encoder is the main source of the multi-range regression
Record counter pairs for both compute encoders with identical producer/post binaries. python3 rt/scripts/span_time.py build span6. Audit clock-base clock-short clock-high clock-full clock-b4 via depth_replay.py and span_time.py.

Next — Test a layer-synchronous walk and parallel layer blocks against the same native producer and records. Keep an order-safe path for overlapping ranges.

### 2026-12-15 09:40:31 · rt · Five alternatives compiled for identical producer records
python3 rt/scripts/layer_build.py metal host. Keep the six-slot producer, vary the second grid between one voxel per thread, 4 or 17 depths, six simultaneous selection operands or an ordered cursor with reverse lookup on disorder.

Next — Compare producer bytes, exact records and output bytes in a single ordered trial panel with command clocks and per-stage timestamps.

### 2026-12-15 09:41:14 · rt · One thread per voxel recovers the writer cost without changing the producer
Run the five layer-{short,b4,full,base,high} panels and audit via depth_replay.py and span_time.py. Match producer SHA and whole raw records across every consumer. Change only post pipeline and grid height.

Next — Keep the voxel consumer fixed. Test device counter loads vs SSA indexing, scratch footprint and overflow. Require full active single-invocation controls before expanding to a generic rewrite.

### 2026-12-15 09:41:56 · rt · All 32 variable-depth cases are recoverable
Generate panel-scores.csv and panel-stages.csv with python3 rt/scripts/depth_suite.py index. Verify matching local libraries, inputs, previous GPU outputs, per-encoder counters, CPU intervals, first-order timing and record fingerprints.

Next — Commit the bounded split and negative controls with reproduction commands. Then compare alternate producer strategies against the stable voxel consumer.

### 2026-12-15 09:44:03 · rt · Apple mem2reg produces three counter phis on MSC input
Replace device counter reads with a private per-thread alloca initialized to zero and mirrored at early writes. Test metal-opt -S -passes=mem2reg and Homebrew LLVM opt on both forms. Save rt/artifacts/depth/promote-metal-opt-msc.ll.

Next — Try a temporary target-neutral verifier input with stock opt and copy only SSA merge nodes back. Compare each tool’s phi graph on the same input.

### 2026-12-15 09:44:55 · rt · Target-neutral LLVM finds matching phis on both IR paths
python3 rt/scripts/queue_promote.py probe and audit. Use the original typed text for device binaries. Remove target triple and layout in a temporary stock LLVM input for finding integer phis only, normalize names and require exact Apple phis on MSC.

Next — Run the original and promoted producer with one identical voxel consumer. Require byte-identical headers and all final surfaces.

### 2026-12-15 09:46:11 · rt · Counter promotion preserves all records with mixed timing evidence
Use six reg-{short,high,full,b4,tiny,base} panels with identical voxel post library and distinct producer variants. Measure both compute stages with span_time.py and compare directly to the counter-load version of the same route.

Next — Check overlapping writes with an intentionally missing overflow mask and validate fallback order independently of the ordinary non-overlap cases. Then assess the source-level generalized proof.

### 2026-12-15 09:48:08 · rt · An overlapping write makes the overflow mask observable
Force the later interval to begin at zero in a controlled copy of the high profile and compare to expected pixels reconstructed from the unedited final color, cutoff and earlier ranges. python3 rt/scripts/queue_overlap.py build, run, audit. Restore the original input by selecting stock.

Next — Verify gains on fresh single dispatches with alternate list orders and a simultaneous direct control. Begin a family-wide structural proof if the cost advantage transfers.

### 2026-12-15 09:51:57 · rt · Paired single-dispatch test across eight input and list combinations
Use queue_cases.txt once-* with python3 rt/scripts/depth_replay.py run, then python3 rt/scripts/queue_results.py index. Compare each promoted split with the same route unsplit. One CPU wall bracket included 301 µs beyond the samples. Both CPU/GPU timestamp pairs match exactly for every run, so check containment and actual timestamp equality separately.

Next — Commit the controlled counter and overlap experiments. Test whether both loops can be recognized safely across all seven Gather programs.

### 2026-12-15 09:54:16 · rt · All seven store pairs match, three MSC signatures move the heap
Run python3 rt/scripts/family_screen.py index or audit. Cross the pre-DXIL texture types, XY and block IDs with the narrow existing AIR emitter and actual entry signatures. Save rt/raw/family/screen.csv.

Next — Prove the store semantics, reject unsafe mutations and use a new direct Metal buffer argument instead of the experimental heap slot. Check strict device PSOs and extend whole replay.

### 2026-12-15 09:56:31 · rt · Store and exit checks reject 322 local mutations
Run python3 rt/scripts/family_check.py index or audit. Walk both AIR loops, predecessor sets, induction, exits, users, XY and vector definitions. Verify both exact store calls and whitelist known operations. Save rt/raw/family/mutants.csv.

Next — Build 14 libraries with a dedicated buffer at index 3. Use pipeline reflection plus an execution check to validate the changed ABI.

### 2026-12-15 09:57:28 · rt · Build a heap-independent pair of producer variants for every Gather
Use Metal toolchain PATH and python3 rt/scripts/family_air.py build. Append an addrspace(1) uint4 pointer at buffer 3, extend the function type and argument metadata, run the guarded rewrite and splice promoted count phis. Save probes in rt/artifacts/family.

Next — Probe Metal reflection with strict archive reload before dispatch. Compare the two old and new scratch paths byte-for-byte.

### 2026-12-15 09:58:30 · rt · Metal reflects the new range argument after strict archive reload
Build and run python3 rt/scripts/family_reflect.py build run for all 28 PSOs. Audit with family_reflect.py audit. Use the Metal archive helper, reload strictly with binding info, then extract the native main and save reflection.

Next — Reuse the checked host with direct buffer 3, disable heap 319, compare two previously checked fixtures and extend guarded execution to the additional programs.

### 2026-12-15 09:59:36 · rt · Dedicated buffer ABI reproduces saved images and range bytes
Build and run python3 rt/scripts/family_trial.py build run. Use the checked two-stage host with an empty descriptor 319 and the new binding 3, one shared and one private output fixture, 8 timed rotations. Verify archive hashes against the independent reflection pass.

Next — Extend the checked pre-DXIL CPU interpreter to the other five programs. Start with static layouts and the smaller programs, then verify lane operations for 87df.

### 2026-12-15 10:02:21 · rt · Static layouts differ in sampler, constant and indirect reads
Reuse the whole_code.py host encoder with a 16-word instruction record and additional lane, arithmetic and half operations. Run python3 rt/scripts/family_model.py build or audit. Locate induction, cutoff and store registers automatically per graph.

Next — Check dynamic accesses and ownership with the extended model and uniform zero light masks before submitting additional GPU work.

### 2026-12-15 10:03:29 · rt · CPU rejects the initial 64-layer auxiliary mask texture
Run python3 rt/scripts/family_cpu.py build then family_cpu.py run 1 0 base short. Model the 32 active lanes, reductions, typed loads, dynamic offsets, table lengths and store intervals. Preserve rt/raw/family/pilot.log.

Next — Trace lane operands and texture coordinates, enlarge only the generated auxiliary input volume or constrain its producer, then run full host walks. Keep pilot outputs for comparison.

### 2026-12-15 10:04:35 · rt · Auxiliary mask bounds explained and checked on 33 groups
Inspect SSA and run python3 rt/scripts/family_cpu.py run 33 0 short. Use 198 layers for the synthetic mask and recognize the specific entry broadcast when its only consumer clears five low bits. Keep the prior pilot inputs available under audit-pilot.

Next — Check all 1,024 groups with the widened input and probe the limits of nonempty masks.

### 2026-12-15 10:04:50 · rt · Full host walks cover exactly 3,570 columns on all seven programs
Run python3 rt/scripts/family_cpu.py run 1024 1 short and retain references under rt/artifacts/family/model. Reconstruct each range, per-lane ownership, image extents, dynamic buffer offsets and all auxiliary accesses.

Next — Match the sampler choice and bind the typed resource at 21. Run the intact device paths, validating each against unmodified MSC and measuring host deviations separately.

### 2026-12-15 10:05:07 · rt · Positive and negative dynamic mask controls
Call family_cpu.observe for 87df, 8a7b and bc6c on two short groups with mask 1 and mask 0x3f800000. Model typed 21 with four zero uint components. Save all issue logs, even the deliberately bad inputs.

Next — Test bit 0 across 1,024 groups. Compare nonempty and empty masks with device readbacks, including an observable payload control.

### 2026-12-15 10:05:48 · rt · One-bit selector passes full host access checks
Run family_cpu.observe for the three programs on short, mask 1, 1,024 groups. Verify the exact bit pattern in the synthetic texture and initialize all four components of typed 21 to zero.

Next — Use the strict pipelines and check all outputs. Preserve host deviations separately. Validate sensitivity to mask and payload.

### 2026-12-15 10:06:16 · rt · First full executions of 87df and 84ea match across GPU paths
Run python3 rt/scripts/family_device.py build then run 84ea 87df with the earlier slots, adaptive compare sampler, explicit read-write scratch, and optional RGBA32Uint texture buffer 21. Compare each image, list and native hash. Keep CPU comparisons separate.

Next — Run remaining checked paths. Isolate projection error using the existing exp2 table and measure whether mask 1 actually changes output.

### 2026-12-15 10:06:58 · rt · All seven complete Gather programs now execute through both backends
Run python3 rt/scripts/family_device.py run or audit. Ten short profiles include three empty and bit-zero selector pairs, both storage modes, four builds and eight timed rotations. Check rt/raw/family/grid.csv and host.csv.

Next — Check independently sampled exp2 substitution for surface 287. Verify actual dynamic reads on hardware by recording typed indices on separate diagnostic runs.

### 2026-12-15 10:08:12 · rt · Observed exponential table explains 87df, misses smaller siblings
Run python3 rt/scripts/family_exp.py build run. Apply the existing independently measured exp2 table at the last triple feeding a subtraction, match exact inputs, and preserve original branch totals and interval events. Compare the revised host to MSC.

Next — Use the existing standalone kernels to measure 5,965 unseen exp2 inputs and retest. Instrument additional typed loads directly because zero payload hides their execution.

### 2026-12-15 10:09:05 · rt · All six exp2 kernels agree on the additional 5,965 inputs
Use python3 rt/scripts/family_more.py measure to reuse whole_exp_gfx.device, the existing libraries and 14 rounds of a 1,048,576-word tape. Only the initial 4 × 5,965 operands change. Check the remaining output independently against the earlier tape.

Next — Replay only the six host grids missing coverage, then verify actual typed resource payloads on hardware.

### 2026-12-15 10:09:18 · rt · Expanded exp2 lookup reduces smaller-shader errors to six words
Run python3 rt/scripts/family_more.py run then audit. Recompute six full host images sets using just the three selected exponentials with independently tabulated results, retaining the 5496 initial inputs.

Next — Verify additional typed resource operations with a device-side diagnostic. Isolate diagnostic timings from performance measurements.

### 2026-12-15 10:11:16 · rt · Per-lane typed-read traces match across 12 diagnostic PSOs
Run family_typed.py build cpu, run, audit. Keep the three used components of RGBA32Uint 21 zero. Stamp its otherwise unused fourth component by index. Add a private per-group/per-lane uint4 accumulator in a new buffer 3. Compare host and M5 on both paths and check every original output.

Next — Commit the new coverage and replay checks. Stress-test the split for sparse classification lists and cost of clearing scratch. Keep unmodified MSC as fallback.

### 2026-12-15 10:12:37 · rt · Full-family audit passes, move to sparse dispatch costs
Run sh rt/scripts/family_audit.sh and read FAMILY.md. The check reconstructs AIR, validates 322 negative cases, host pilots, reflected PSOs, lists, surfaces, numerical controls and typed diagnostic probes.

Next — Compare clear policy and the effect of 16 through 1,024 classification groups. Test packed and sparse lists and force untouched columns to retain nonzero initial values. Review guard cost before outlining an automatic compiler pass.

### 2026-12-15 10:15:21 · rt · Sparse prefixes expose a cost crossover and little benefit from a smaller clear
Compile sparse_grid.py build then run 776d-0-0. Compare 16/64/256/512/1024 groups in packed rows and a permutation. Reconstruct all partial images from full outputs over original sentinels. Clear the full 772096 bytes or just 59392 bytes of headers, leaving poison in unused records.

Next — Repeat for 87df private and 84ea. Test a workgroup-indexed consumer with the same ownership validation and measure scaling independently of the old dense dispatch.

### 2026-12-15 10:16:08 · rt · Both sparsity and order determine the value of deferred volume writes
Run sparse_grid.py run 87df-1-1 84ea-0-1. Compare with the 776d trial under rt/raw/family/sparse, 30 panels and 1,080 measured commands.

Next — Move the records to eight slots per active group. Verify address uniqueness and compare the same data via dense and list-local consumers.

### 2026-12-15 10:17:04 · rt · Eight candidates per tile suffice for the checked geometry
Use Metal PATH and python3 rt/scripts/sparse_tiles.py build. Enumerate all 8×4-to-3×3 source tiles, assign column slots by X modulo 4 and Y modulo 2, pack absolute XY into the promoted header and group data in 32-column blocks. Build a matching MSL writer.

Next — Verify all active coordinates, pointer limits and poison regions with old dense results as controls. Measure every cost including zeroing.

### 2026-12-15 10:18:33 · rt · Compacting the writer restores the scattered-store cost
Run sparse_dispatch.py build then run 776d-0-0-msc. Within each panel, validate the packed scratch against dense records in a new layout and every output against masked references. Include 1 and 17 groups for boundary coverage.

Next — Check transfer to 87df direct and 84ea MSC, then isolate ordering using a GPU prepass with the existing unmodified main.

### 2026-12-15 10:19:18 · rt · Compaction penalty reproduces on direct 87df and MSC 84ea
Run sparse_dispatch.py run 87df-1-1-direct 84ea-0-1-msc. Include both unsplit controls on the direct path. Audit compact mapping, headers, all planes, poison, padding and every original surface.

Next — Try a separate GPU reorder stage into a new typed list with unchanged stock PSO. Preserve the original resource list, compare every sorted key and output against CPU predictions and measure order costs independently.

### 2026-12-15 10:22:15 · rt · GPU list ordering recovers most of the locality loss with unchanged MSC
Run list_order.py build and run 776d-0-0-msc. A 256-thread occupancy bitset plus SIMD prefix sum, bitonic network, copy-only pass and presorted control all use a separate typed buffer. Verify every key, input byte and guard on each command, strict PSOs and all output surfaces. Include the dense split.

Next — Test 87df direct and 84ea MSC. Seek a cheap locality predictor or safe bypass and validate sorting against less artificial permutations.

### 2026-12-15 10:23:37 · rt · GPU ranking transfers to private 87df direct and private 84ea MSC
Run list_order.py run 87df-1-1-direct 84ea-0-1-msc. Validate strict PSOs against unsorted baseline and include secondary stock MSC on the direct route. Compare the three raw tables in rt/raw/family/order.

Next — Change destination layouts on identical random input and then change the source permutation using fixed seeds and intact chunks. Keep an unmodified control.

### 2026-12-15 10:25:12 · rt · Holding tile membership fixed separates order from workload
Use list_targets.py build and run 776d-0-0-msc. Shuffle only the first 256 or 1,024 selected tiles with fixed seed 20261215 in chunks of one, 16 or the full list. Compare four GPU rank destinations with independent sorted arrays and unchanged stock output across chunks.

Next — Check layout results on direct 87df and 84ea MSC. Inspect how to detect an unordered producer in the original compiler and how many candidates have the required shape.

### 2026-12-15 10:26:15 · rt · Order controls transfer at fixed membership
Run list_targets.py run 87df-1-1-direct 84ea-0-1-msc. Validate the exact same set of 256 or 1,024 selected keys at three chunk sizes, including raw references and untouched regions. Keep aggregate tables in rt/raw/family/order/layouts.

Next — Check the structural assumptions across the additional inactive Gather programs in the local cache. Inspect classification producer candidates and report whether list ordering is known.

### 2026-12-15 10:27:14 · rt · Order controls audited, expand static scope beyond active Gather variants
Run sh rt/scripts/list_audit.sh then read SPARSE.md. Inspect first-seen compute names in the retained stock log independently of measured profile costs.

Next — Inventory and translate the unmeasured Gather inputs using the existing isolated graph exporter. Check group dependence, class offset and disjoint-writer conditions for a reusable proof.

### 2026-12-15 10:28:42 · rt · Static coverage expands from seven timed to 32 registered Gather variants
Run python3 rt/scripts/class_graph.py run or audit. Use first-seen compute records and retained CDXIL containers. Reuse existing SSA for measured Gather hashes and export the others in default mode 0 from the isolated study compiler.

Next — Add atomic serialization in an isolated exporter copy. Test both backend recognizers on the 25 extra Gather programs and trace plausible writers without assuming them to be the producer.

### 2026-12-15 10:31:47 · rt · Atomic effects recovered in ten producer candidates
Would recording RMW and CAS SSA restore all helper graphs? python3 rt/scripts/class_atomic.py build run then audit. Copy previous compiler to rt/artifacts/classification/compiler and preserve failures in rt/raw/classification. Logs and hashes in atomic/.

Next — Match actual packed list bits and index structure, including programs sharing the Gather name suffix. Test unrelated atomic candidates as negative controls.

### 2026-12-15 10:34:16 · rt · Live-plan inventory covers 2666 of 2682 compute registrations
Would name matching miss other list producers? python3 rt/scripts/compute_census.py run. Reuse 248 graphs, join existing compiler-next/census.csv and compile the 2434 remaining local containers with saved hot options. See rt/raw/classification/{registered.csv,registered/}.

Next — Recover two anonymous CAS results without retrying the other graphs. Match packed output fields and compare against costs from the six retained windows.

### 2026-12-15 10:35:29 · rt · All 1490 writer graphs and all 635 timed compute hashes recovered
python3 rt/scripts/compute_more.py build run then audit. Isolated second adapter for anonymous tuple types. Use launcher descriptor_as_data on its one specific failure. Join profile cost from the 531-frame retained cost.txt. See rt/raw/classification/graphs-all.csv.

Next — Identify packed XY producer candidates among live typed and raw stores, including all relevant measured and unmeasured entries.

### 2026-12-15 10:37:06 · rt · One close classification writer among 25680 buffer payloads
python3 rt/scripts/store_candidates.py run. Scan every live buffer writer for a nearby X plus Y shifted by 8 or 16 and an atomic result feeding the store index. Distinct uncast values within each store, depth cutoffs 5 and 10, tables in rt/raw/classification/stores.csv.

Next — Prove the address/packing relation structurally on both sides. Emit the intact classifier. Bound its inputs, execute it and pass real GPU-generated lists to a consumer using synthetic resources.

### 2026-12-15 10:38:27 · rt · Classifier and 25 extra consumers compile on both routes
python3 rt/scripts/class_compile.py emit, air/scripts/py rt/scripts/class_compile.py air, python3 rt/scripts/class_compile.py convert run then audit. Reuse direct/scripts/rt_air.py and the stock emitter with the PR58 converter. See rt/raw/classification/compile.csv and compile/ in artifacts.

Next — Create strict PSOs for the 52 new libraries. Check whether the earlier Gather proof also transfers to the other 25.

### 2026-12-15 10:39:19 · rt · Frozen volume pass accepts all 50 new consumer modules
python3 rt/scripts/class_holdout.py build with MetalToolchain PATH. Reuse family_air.separate, proof, promote and compile_air without new acceptance rules. Slots and logs under classification/slots in both raw and artifacts.

Next — Validate 102 strict archives and reflection records. Build structural address proof and controlled ClassifyRayTiles dispatch.

### 2026-12-15 10:39:57 · rt · 102 out-of-sample strict pipeline lookups and reflections pass
python3 rt/scripts/class_holdout.py reflect. Use the prior family reflection helper, archive reload with fail-on-miss and the feasibility extractor. Retain every binary in rt/artifacts/classification/native, table rt/raw/classification/slots/native.csv.

Next — Check exact list and consumer indices and safely run the classifier with deterministic inputs.

### 2026-12-15 10:42:13 · rt · 34 candidate list address and coordinate relations checked by solver
python3 rt/scripts/class_relation.py run. Lift the selected integer SSA slice, two typed list reads, dynamic masks and counter expressions to 32-bit bit vectors with Z3. Keep reduced SMT-LIB and hashes in rt/raw/classification/relation and relation.csv.

Next — Preserve unsimplified SMT, test counterexamples to malformed shifts, counters and offsets. Exercise independently generated nonzero list bases and high-half payloads.

### 2026-12-15 10:42:54 · rt · Unreduced solver cases and 100 negative controls
python3 rt/scripts/class_witness.py run. Preserve 102 independent SMT-LIB jobs, z3 -T:5 results including models, and a negative extra-use trial per class. See rt/raw/classification/relation-full.csv and its sibling folder.

Next — Bound raw, texture and list access under explicit synthetic bindings. Execute original classifiers and compare unordered list membership.

### 2026-12-15 10:45:14 · rt · Checked host classifier with complete synthetic bindings
python3 rt/scripts/class_model.py build run then audit. Extend the retained whole-program interpreter in an isolated generated copy for lane OR/max, atomic append, 2D dispatch and typed stores. Inputs in rt/src/class_inputs.hpp. Raw host outputs under rt/artifacts/classification/producer.

Next — Dispatch both archived classifiers, preserve per-repeat list order and compare all keys as sets per class, including guards and counter padding.

### 2026-12-15 10:47:25 · rt · 184630 classifier records match the CPU on M5 Pro
python3 rt/scripts/class_device.py build then run. Reopen the strict archives for both compiler routes. Four measured trials plus warmup for all 15 fixtures. Guard both sides of five buffers. Compare full 32-bit keys unordered in each class, all padding and unused capacity. Preserve rt/raw/classification/producer/{device,order}.csv and 600 output blobs.

Next — Link classifier and consumers with nonzero bases. Compare GPU-generated order against GPU sorting, copy controls and split output. Check the high half of both streams.

### 2026-12-15 10:50:40 · rt · Direct sharing of a GPU-produced list validates 840 Gather surfaces
python3 rt/scripts/class_link.py build then run. Bind the classifier output texture and GPU address directly in the consumer heap with W, H and the true class base. Freeze the GPU permutation for 12 paired rotations after warmup. Reuse the sparse image and range-record oracles. See rt/raw/classification/link/results.csv and rt/raw/family/link-*.

Next — Time fresh classifier and count-driven indirect consumer in the same command buffer. Check for a crossover and whether sorting or split holds up. Preserve compact reproduction instructions.

### 2026-12-15 10:53:24 · rt · Fresh classification plus GPU indirect dispatch retains large-grid gains
python3 rt/scripts/class_indirect.py build then run. One timed command resets counter headers, dispatches 690e, passes its count to the rank/copy kernel and dispatches Gather indirectly. Verify full lists, guards, every key, all final images and dense scratch. See rt/raw/classification/indirect/results.csv, family/indirect-*/classify.csv and artifact stream.bin.

Next — Measure the fixed cost with paired direct/indirect and shared command controls. Reuse multiple actual class programs per classifier and test a count-aware reorder policy.

### 2026-12-15 10:54:37 · rt · Classification checkpoint and standalone audit pass
sh rt/scripts/class_audit.sh rechecks 13 recorded studies and the independent solver cases without GPU execution. See CLASSIFICATION.md, REPRODUCE.md and rt/raw/classification/audit.log.

Next — Use fresh known-count versus indirect commands with shared and distinct encoders, tracking command time separately from encoder time.

### 2026-12-15 10:56:25 · rt · Matched indirect controls reject a 240 us explanation
python3 rt/scripts/class_dispatch.py build then run. Six configurations on the same PSO object, CPU count, preset indirect, or GPU count each with separate encoders or one encoder plus a memory barrier. 8 checked profiles. See rt/raw/classification/dispatch/results.csv.

Next — Amortize one classification across all seven tracked consumers. Compare sorted large buckets only with unconditional reorder and dense write deferral.

### 2026-12-15 10:58:21 · rt · Seven-class composite reference closes every output column
python3 rt/scripts/many_model.py build run. Derive six partitions from synthetic textures passed through the 690e interpreter. Compose a CPU membership oracle and reference GPU bytes from the seven checked full-grid results. Data in classification/many/{pattern}/.

Next — Verify a guarded parallel reordering stage and test one clear and one final writer shared across all active classes.

### 2026-12-15 11:00:20 · rt · Bounded GPU reorder across seven or more classes passes fault controls
python3 rt/scripts/many_rank.py build (Metal PATH) then run. Compare guarded input and output, full payload, counters and decisions with seed 840912 across width 32, 31, 19. See classification/many/rank/result.csv and rank-data in artifacts.

Next — Share one texture heap for seven stages after checking layout inclusion. Preserve the two different comparison sampler indices and a distinct root table per index.

### 2026-12-15 11:04:31 · rt · One classification feeds seven complete Gather programs
python3 rt/scripts/many_device.py build then run. One typed list and GPU counter array, 7 indirect active-or-zero dispatches, 2 sampler contracts, 6 treatments per compiler route, one optional shared range clear and writer. Check every command against CPU partitions and compare first and last surfaces to the preassembled references. See rt/raw/classification/many/results.csv.

Next — Control GPU clocks and host readback effects using back-to-back rotated passes with checked bookends. Test column ordering and one deferred writer without host gaps.

### 2026-12-15 11:07:01 · rt · Queued rotations confirm the spatial cost and reject a count-only model
python3 rt/scripts/many_queue.py build then run. Queue each rotation of 12 without waiting. Snapshot buffers and first/last images in separate GPU commands. See rt/raw/classification/many/burst/results.csv with per-scenario device data.

Next — Record the shared-writer contract, probe disjointness and alias guards, and follow up on generic pass eligibility.

### 2026-12-15 11:10:09 · rt · Classifier milestone and upstream review handoff
Checked saved CPU partitions, GPU rank guards, isolated and queued encoder results with python3 rt/scripts/many_{model,rank,device,queue}.py audit individually. See CLASSIFICATION.md and REPRODUCE.md.

Next — Refresh upstream research and PRs before selecting the next compiler experiment. Check opportunities for static ownership proofs, physical stores and guarded compiler lowering.

### 2026-12-15 11:12:48 · replay · Replay and research refresh through PR 182
gh api repos/sahib453/WinMac/pulls (updated order, both pages) plus path commits, PR59 files, PRs 45/59/69/71/158/162 and babyjiang7 branches. Saved replay/raw/{pr-refresh*,pr59-*,pr-info-*,pr-comments-*,replay-*.tsv}. git ls-tree 8d32b8d:tools/metal/frame-replay.

Next — Compare the guarded PR59 kernel, its actual CPU and GPU routing, compiler candidates and raw MSL using the same retained PR58/71 inputs and dispatches.

### 2026-12-15 11:15:09 · replay · Guarded PR59 and compiler comparison pilot
python3 replay/scripts/guarded.py build pilot. Adapt a copy of the guarded PR71 build with the verified PR59 header. Exercise stock, source pass, postprocessed AIR, direct SSA, raw tiled AIR, Metal and two guarded fallbacks under the same concurrent encoder. See replay/raw/guarded/pilot/.

Next — Run forward and reverse plus a deliberate descriptor comparison miss without changing bindings. Check exceptional data before comparing inferences.

### 2026-12-15 11:15:45 · replay · Guard hit and miss costs under one descriptor layout
python3 replay/scripts/guarded.py forward back miss. Paired eight-arm schedule, reverse trials and forced GPU mismatch of snapshot only. Strict new PSOs and extracted archives. See replay/raw/guarded/{forward,back,miss}/results.csv.

Next — Probe all output half words and exceptional operand data on supported grids. Distinguish missed guards from numerical limitations.

### 2026-12-15 11:16:40 · replay · Exceptional inputs on supported mixed-kernel grids
python3 replay/scripts/guarded_edge.py run. Eight eligible fixtures sweep every initial half word, seven more cover random finite and unrestricted patterns, tiny values, NaNs, signed zeros, infinities and a K520 segmented case. See replay/raw/guarded/edge/{deltas,results}.csv.

Next — Record the eight-mode comparison and investigate a cross-path format or store optimization.

### 2026-12-15 11:17:57 · replay · Guarded matrix milestone to native image stores
python3 replay/scripts/guarded.py check-pilot check-forward check-back check-miss and python3 replay/scripts/guarded_edge.py audit. See GUARDED.md and raw tables.

Next — Return to AGX using synthetic texture writes and strict donor controls. Locate what can be attributed to the deferred 3D store without trusting byte consumption.

### 2026-12-15 11:19:46 · agx · M5 store signature misses a related form
python3 agx/scripts/image_scan.py. Compare the exact byte gates in the bundled c677ff9 EXP-M5-22 against a looser even-address scan of 131 pairs. Upstream head confirmed by gh api. See agx/raw/image/screen*.csv.

Next — Validate dimensions, store data and descriptor operands independently with the feasibility archive harness. Include argument-buffer objects, control loads, alternate slots and CPU image checks.

### 2026-12-15 11:22:25 · agx · 36 control programs for native store framing
python3 agx/scripts/image.py build and python3 agx/scripts/image.py run. Reuse the study probe and extractor on 2D, 3D, 2D arrays, 1D and texture buffers. Compare all outputs to CPU. See agx/raw/image/pilot.csv and agx/artifacts/image.

Next — Introduce constrained live inputs and permute data and descriptors. Check for exact one-field donor pairs and reproduce the extended descriptor form.

### 2026-12-15 11:23:48 · agx · Destination permutation isolates different stages
python3 agx/scripts/image_fields.py run. Vary slot assignments, color sources and coordinates independently with four values kept live and a second strict-load input. Compare every byte outside 18-byte candidates and diff the extracted objects. agx/raw/image/perms*.csv.

Next — Predict synthetic donor text with a fixed field rule in main or constant_program. Run edited archives on both inputs with the original MSL, retaining only exact donor predictions.

### 2026-12-15 11:24:51 · agx · Main versus constant program destination fields change execution
python3 agx/scripts/image_swap.py run and audit. Predict destination permutations using +8 bit 0 and +10 bit 2 for direct four-image stores or two-bit indices in a four-load constant-program pattern for heap writes. Require exact donor __TEXT,__text, unique source and zero relocations. See agx/raw/image/switch.csv.

Next — Check unseen dimensions, formats and assignments. Generate the 0x81 variant via controlled descriptor pressure and investigate the coordinate operand.

### 2026-12-15 11:25:52 · agx · Four-image destination predictor on unseen formats
python3 agx/scripts/image_hold.py run and audit. Add uint, int and half source values, a 1D case and new slot permutations. agx/raw/image/{held,unseen}.csv.

Next — Increase the number of live descriptors. Check prior same-main conclusions against full text and metadata before attributing the remaining signature.

### 2026-12-15 11:26:55 · agx · Descriptor pressure breaks two more public byte gates
python3 agx/scripts/image.py build and python3 agx/scripts/image_pressure.py run. Raise independently checked textures to 8–32 on three ABIs. See agx/raw/image/pressure*.csv.

Next — Separate mask effects from width. Hold out formats and non-power-of-two counts. Increase live uniform pressure to test +9. Revisit same-main panels with the constant program.

### 2026-12-15 11:28:47 · agx · Unobservable high-bit swap rejected by test oracle
python3 agx/scripts/image_index.py run compiled 64 unseen controls. See agx/raw/image/index-pilot*.csv and index.log. At nine destinations the first high-bit exchange matched its donor but exchanged equal colors.

Next — Use a discriminating palette for each tested address bit and preflight that every swapped destination differs. Reuse checked controls where the inputs are unchanged.

### 2026-12-15 11:29:35 · agx · Thirty-two bound textures and two extended store forms
python3 agx/scripts/image_index.py run then audit. Predict native text from selector fields +3 bit 0, +8 bits 0,3,4 and +10 bit 2. Require discriminating source colors. agx/raw/image/index-check.csv.

Next — Check whether the constant program or relocation changes any earlier main equality conclusions. Then pursue +9=81 in heap cases.

### 2026-12-15 11:30:03 · agx · Audit complete GPU text and relocation symbols in 453 earlier pairs
python3 agx/scripts/program_pairs.py. Compare original to typed copy, same-block reuse and early CSE on 124 Resolve, plus 81 LDS pairs. Reuse archive section reader, check extracted main suffix and parse text relocations, including external names. See agx/raw/image/text-pairs.csv.

Next — Generate +9=81 via preamble pressure, then check if the 9a6e link metadata or a different build flag accounts for the existing offline/runtime mismatch.

### 2026-12-15 11:31:01 · agx · Live constant sweep does not reproduce 0x81
python3 agx/scripts/image.py build and python3 agx/scripts/image_uniform.py run. Bind the same input coordinates read-only in another constant slot. Keep 1–64 uint4 inputs live through a CPU-verified recurrence, with four heap destinations. agx/raw/image/uniform.log.

Next — Check explicit mip level, operand placement and the MSC heap layout, using the exact Apple intrinsic arguments and another synthetic bridge.

### 2026-12-15 11:32:57 · agx · Mip level isolates byte 14 independently of heap stride
python3 agx/scripts/image.py build and python3 agx/scripts/image_layout.py run. 56 2D, 3D and buffer controls varying 8 vs 24-byte descriptors, heap offset 0–6144 bytes, write-only vs read-write access or level 0–2. agx/raw/image/layout-codes.csv.

Next — Test +14 via exact synthetic edits against identical three-level resources, checking untouched mip levels too. Explore per-handle uniform placement to drive +9.

### 2026-12-15 11:33:49 · agx · All-level mip edits verified on identical resources
python3 agx/scripts/image.py build and python3 agx/scripts/image_mips.py run then audit. CPU checks all three levels of each 32² or 32³ texture including unmodified texels. agx/raw/image/mip-edits.csv.

Next — Study heap controls with per-resource uniform pressure and compare complete G17g/G17S text for the new synthetic corpus.

### 2026-12-15 11:34:00 · agx · Mip artifact recheck caught filename collisions
The first on-device pass checked each edit in memory. A later python3 agx/scripts/image_mips.py audit failed on the saved archive. Path.with_suffix removed the decimal level inside the experiment key. Switched to appended extensions.

Next — Repeat only the mip edits under unique names and count them. Require a separate subsequent audit before using these records.

### 2026-12-15 11:34:25 · agx · Mip edit evidence restored with unique names
python3 agx/scripts/image_mips.py run && python3 agx/scripts/image_mips.py audit. Reused 12 compiled controls. New filenames append the extension to the full key. agx/raw/image/mip-edits.csv.

Next — Test resource placement and use the existing offline compiler driver for complete text comparisons.

### 2026-12-15 11:36:05 · agx · Full image controls agree on both offline targets and local archive
Use the Metal toolchain on PATH. python3 agx/scripts/image_cross.py run. Extract original AIR from each control archive. Reuse cross.py and compare complete __TEXT,__text including the prefix after checking object subtypes 339/355. agx/raw/image/cross-programs.csv.

Next — Publish a local methods checkpoint and test target triple, AIR options and uniform descriptor addressing in additional controlled kernels.

### 2026-12-15 11:37:05 · agx · Texture store methods and corpus check
python3 agx/scripts/image_cross.py audit and python3 agx/scripts/image_index.py audit. See IMAGE.md and REPRODUCE.md. Restrict the direct selector to validated bits and compare dimensional and operand classes against all synthetic source programs.

Next — Isolate HEAP +9 bit 0 using larger synthetic controls and known AIR calls. Follow up on any stronger bound for offline vs runtime differences in 9a6e.

### 2026-12-15 11:38:31 · agx · Extended descriptor reproduced at selector 64
python3 agx/scripts/image.py build then python3 agx/scripts/image_many.py run. Increase the synthetic heap to 40–128 active images at 8 and 24 bytes per entry. agx/raw/image/large.csv and large.log.

Next — Fix the first 68 writes inside a branch and vary one live write on the complementary lane set. Test if that changes only +9 bit 0 and redirects the destination.

### 2026-12-15 11:39:14 · agx · A repeated heap slot is hoisted
python3 agx/scripts/image_heap.py run. Split the 64 lanes, 32 write all 68 images and 32 write one. Alternate the lone destination across the bank boundary. See agx/raw/image/heap.log.

Next — Keep every slot live on both sides of the branch and swap the destinations in only one side. This removes the descriptor frequency difference.

### 2026-12-15 11:40:02 · agx · Equal frequencies isolate main, prefix still moves
python3 agx/scripts/image_balance.py run. Hold all 68 textures live in both arms, swap slots 64 apart only in the second arm. Compare both text regions separately. agx/raw/image/balanced.log.

Next — Swap the first arm instead, leaving the second arm and descriptor assignment fixed. Check that only the first-arm values move.

### 2026-12-15 11:40:38 · agx · Opposite-arm schedule stabilizes the preamble
python3 agx/scripts/image_reverse.py run. Place all permuted accesses in the first arm and leave final uses identical. agx/raw/image/fixed.log and fixed.csv.

Next — Execute predicted high-bit changes, then extend to all seven bits and 3D. Require exact full text, both CPU input sets and an independent change in each intended image.

### 2026-12-15 11:41:19 · agx · The 0x81 store variant selects across 64 entries
python3 agx/scripts/image_select.py run then audit. For each of six pairs toggle +9 bit 0 in two predicted stores, require exact full text of the donor, then compare all 68 textures and saved values. agx/raw/image/upper.csv.

Next — Hold out 3D, other formats and all address bits. Compare recognized regions in actual WinMac and deferred programs.

### 2026-12-15 11:42:33 · agx · Packed seven-bit selector passes independent 2D and 3D edits
python3 agx/scripts/image_bits.py run. Choose two first-arm indices one selector bit apart, keep second-arm uses intact, check full GPU text, then validate two seeds against CPU and donor. agx/raw/image/seven.csv.

Next — Use this restricted form to compare complete Gather outputs before and after splitting the volume writes. Check whether +5 bit 4 correlates specifically with changes to 3D stores.

### 2026-12-15 11:43:42 · agx · Matched volume writes in all complete Gather pairs
python3 agx/scripts/image_winmac.py. Scan 32×2×2 original and split Gather and 124×2 Resolve main bodies using upper-selector support. Verify input archive provenance and AIR calls. agx/raw/image/{regions,winmac}.csv.

Next — Close the image milestone then test controlled per-loop unroll metadata in the intact Gather replay to attribute the fourfold replication.

### 2026-12-15 11:44:24 · agx · Large-heap corpus cross-target validation
python3 agx/scripts/image_more.py run. Reuse the same 26.6 deployment and 27 SDK pipeline for all 88 high-pressure and two-arm controls. agx/raw/image/more-programs.csv.

Next — Document limits and hand off to AIR. The practical question is how unroll choices affect the 16 regions in each Gather.

### 2026-12-15 11:44:50 · agx · Native destination milestone to AIR
See IMAGE.md and REPRODUCE.md. Rechecked synthetic predicted bytes and stored GPU results with python3 agx/scripts/image_bits.py audit and image_more.py audit.

Next — Switch to AIR and test independent unroll hints for the two volume loops, the original output guard and short paired GPU performance on the complete shader.

### 2026-12-15 11:46:56 · air · First unroll probe stopped at the ordering harness
python3 air/scripts/volume.py build and run. Existing order1 host assumes every row-order library is named msc. All five PSOs strict loaded. See rt/raw/flow/order1-vol-776d-0-msc-test-0/run.log.

Next — Generate a private copy recognizing the experimental names. Check the 1024 raw keys are byte-identical in every variant and rerun in air/artifacts/volume.

### 2026-12-15 11:47:16 · air · Apple unroll intervention isolates 8+8 native writes
python3 air/scripts/volume.py host run. Existing byte comparison now checks identical list contents. Use llvm.loop.unroll.disable on the early loop, late loop or both, changing only metadata on typed AIR. See air/raw/volume/{retry.log,order1-vol-776d-0-msc-test-0}.

Next — Check independent hints, counts 2 and 8 and opposite orders with matched original and no-op. Reuse short, long and branch-active inputs. Compare both routes.

### 2026-12-15 11:50:24 · air · Late unroll hint vs explicit factors
Test the native fourfold duplication on two intact shaders. Run python3 air/scripts/volume_panels.py build then run or audit. Eight ordered and reversed factor panels, four off panels, 8 grids per command. See air/raw/volume/panels.csv.

Next — Exercise the early loop with depth controls and compare both loops together against the split strategy across seven programs.

### 2026-12-15 11:52:57 · air · Seven Gather programs with active early and late loops
Do the two loop hints compete with a dedicated dense writer? python3 air/scripts/volume_family.py build then run or audit. Compare each route against its own input, the original MSC images and prior short-depth references with typed extra reads. See air/raw/volume/grid.csv and per-run counters.

Next — Prepared four CPU-authorized distributions on 776d via volume_depth.py build. Compare early-dominated vs late-dominated intervals in repeated batches, forward and reverse, two orders at fixed total voxels and mode.

### 2026-12-15 11:53:51 · air · Loop shape does not predict a general speedup
python3 air/scripts/volume_depth.py run or audit. One shader, fixed lighting and 242,760 voxel pairs, four early/late distributions, two orderings including a deterministic permutation. Reversed 8-copy batches. See air/raw/volume/depth-{events,delta}.csv.

Next — Save control code and summaries. Check whether a DXIL producer can communicate loop metadata to MSC using the private research emitter and original pipelines.

### 2026-12-15 11:54:30 · air · Matched native evidence across backends and configurations
Audit body hashes, nested branch spans and number of 3D writes in all non-split archived programs using python3 air/scripts/volume_native.py run or audit. Raw air/raw/volume/loops.csv.

Next — Document this AIR milestone before switching to DXIL metadata propagation.

### 2026-12-15 11:55:28 · air · Loop probe checkpoint to DXIL
Completed VOLUME-LOOP.md and reran all five audit commands in REPRODUCE.md. The successful test path is isolated and every retained comparison reproduced.

Next — Move to msc. Use a private copy or record writer on unabridged LLVM 3.7 bitcode, require DXC listing and metadata verification. Compare identical ASTs and downstream artifacts.

### 2026-12-15 11:57:42 · msc · DXC reads genuine WinMac loop attachments
python3 msc/scripts/loop_dxil.py build then emit 776d. Append metadata nodes, kind 14 and function attachment records in the private LLVM 3.7 writer. DXC dump with existing msc/artifacts/dump and DXC_LIB. Raw msc/raw/loop and artifacts in msc/artifacts/loop.

Next — Validate the entire disassembly except new metadata on all seven, independently convert via existing PR58 converter and compare AIR and native effects.

### 2026-12-15 11:58:30 · msc · All 28 WinMac DXIL listings differ only by design
python3 msc/scripts/loop_dxil.py emit and python3 msc/scripts/loop_check.py dump. Compare both branches separately and together in each of seven source programs. Require identical listing after stripping the attached records, their definitions and shader hash.

Next — Check converter preservation and explore IDxcValidator availability for the DXIL variants.

### 2026-12-15 11:59:20 · msc · Converter carries both Gather loop hints into AIR
Run python3 msc/scripts/loop_check.py convert. Isolated copy of PR58 conversion and typed extraction. Original family 1010 and flags 0x696. Compare msc/raw/loop/msc.csv and convert.log.

Next — Check exact placement and normalized AIR. Use the local DXC validator and compare strict PSO outputs to equivalent AIR edits.

### 2026-12-15 11:59:36 · msc · Full local validator accepts attached DXIL
Use xcrun clang++ -std=c++17 -I "$HOME/WinMac/reports/compiler-next" -arch x86_64 -O2 msc/src/loop_validate.cpp -o msc/artifacts/loop/check then call with DXC_LIB and the 28 DXIL files. Read msc/raw/loop/validator.csv and validator.log.

Next — Verify that a compute shader outside the allowed thread-count range fails validation. Compare post-serialization native mains and original-ABI replay.

### 2026-12-15 12:00:22 · msc · Independent negative DXIL validation
python3 msc/scripts/loop_validator.py run or audit. Private copy changes only the compute dimensions metadata to 1024×4×1 with the same disassembled function. Run original and oversize through default validator. Do not send the intentionally invalid control to MSC or Metal.

Next — Use the original Gather host to dispatch all DXIL hints and compare bodies with the AIR edits.

### 2026-12-15 12:01:19 · msc · All post-MSC Gather hints reproduced from DXIL
python3 msc/scripts/loop_device.py setup then run or audit. Validate attachment on the corresponding AIR backedge. Dispatch unchanged ABI with prior short-depth listings and every checked payload type. Compare original archive mains and 21 previous AIR edits. See msc/raw/loop/bodies.csv.

Next — Explore the positive case from SYNC.md. Does a two-way count survive, and can fixed LDS arithmetic loops be selected on the WinMac representation without any DXIL disassembly?

### 2026-12-15 12:03:38 · msc · Live WinMac loop detection and count emission
python3 msc/scripts/loop_tile.py build then run. Insert msc/src/study_tile.rs only into a private copy of study-lds. Require a single fixed self-loop with a constant induction variable on each exit term, LDS reads, arithmetic whitelist and no side effects. Count all emitted instructions to the branch.

Next — Run IDxcValidator and PR58 MSC conversion. Verify counts, hashes and actual device effect. Scan the same 770 variant profile for selectivity.

### 2026-12-15 12:03:49 · msc · DxcValidator accepts fixed two-way counts
Same IDxcValidator command on msc/artifacts/loop-matrix/*.dxil. DXC dump all matched h0 layouts. See msc/raw/loop-matrix/validator.csv and validator.log.

Next — Compile the four matched inputs through the standard PR58 conversion and pair with independently selected AIR metadata.

### 2026-12-15 12:04:52 · msc · Emitter matches independent two-way AIR placement
python3 msc/scripts/loop_matrix.py convert and build. Run the prior tile.py selection independently on the four original MSC outputs, repackage them. The first diagnostic attempted to read the comparison before its build. The build creates it.

Next — Compare original, emitter and AIR routes across short and long K. Scan all 770 inputs in the retained profile against original proof hashes.

### 2026-12-15 12:06:11 · msc · Two provisional matches, one final changed container
python3 msc/scripts/loop_census.py run then audit. Compare against the 770 prior LDS-optimized DXIL hashes and preserve per-invocation diagnostics in msc/raw/loop-matrix/census.

Next — Check emitted module stream for fd46. Measure all four h0 matrix comparisons against original and AIR and through direct and MSL references.

### 2026-12-15 12:06:37 · msc · Byte-checked candidate selection at return
python3 msc/scripts/loop_modules.py run or audit. Record the complete bitcode stream for each translation and compare every module to DXIL returned from WinMac, with and without the hint.

Next — Run PR71 MatMul replay on each actual returned 16×16 profile. Continue to check both directions.

### 2026-12-15 12:07:49 · msc · Two-way count has little residual benefit with proven ranges
python3 msc/scripts/loop_replay.py run or audit. Use previous scoped PR71 runner on identical six fixtures, four proof/view pairs and 48 trials. First original vs DXIL hint, reverse same hint from AIR vs original, both with direct AIR and MSL references. See msc/raw/loop-matrix/{native,replay}.csv and replay/raw/loop-matrix.

Next — Before recommending the hint, run all four retained 16×16 group shapes at K128, including M=50/200 excluded from PR58.

### 2026-12-15 12:09:02 · msc · K128 frequency-weighted loop comparison
python3 msc/scripts/loop_shapes.py run or audit. Adapt native-abc shape sweep for four retained h0 dimensions, separate A and C, eleven kernels, both directions, 15×32 timed repetitions and untimed 1/3-chain edge tests. See msc/raw/loop-matrix/shape.

Next — Write the loop metadata report and record precise reruns. Review remaining native and binding priorities.

### 2026-12-15 12:11:00 · msc · Loop controls complete to offline native discrepancies
Documented DXIL-LOOPS.md and full commands. sh msc/scripts/loop_audit.sh completed on retained inputs including both replay routes, inactive selection and the validator control. Runtime remains untouched.

Next — Switch to agx. Investigate 9a6e runtime vs metal-nt 66-byte difference using preserved cross-target controls, reprints, descriptors and cohort comparisons. Prior exact post-link limitation still stands.

### 2026-12-15 12:12:45 · agx · Cross-target cohort started and 9a6e reprints checked
python3 agx/scripts/cohort.py with the Metal PATH. Keep process running for 127 missing pairs after three reprints. Read incremental agx/raw/cohort/extra.csv. metal-nt -i and --help in that directory. --help-hidden unsupported.

Next — Run independent compiler option and platform probes while cohort.py appends. Audit every object and localize reordered bytes conservatively.

### 2026-12-15 12:14:02 · agx · Official translator pass traces without native disassembly
python3 agx/scripts/nt_flags.py run on the saved rsum reduction. Read metal-nt -mllvm -help-hidden with the prior script from cross.py. Save native hashes and diagnostics in agx/raw/cohort. -mtranslator -help was unsupported.

Next — Test targeted pass dumps and platform versions on 9a6e and one target size change. Follow concurrent cohort through completion.

### 2026-12-15 12:15:47 · agx · Displacement pilot finds remote changes with matching targets
Compare distance.offsets on runtime 9a6e, ccb2 and a5dc vs metal-nt G17S in the growing cohort. Match ordered branches and inspect source, target and local offsets before interpreting zip-based differences.

Next — Use paired branch boundaries for alignment, check all displaced targets and preserve original bytes. Continue platform panel and full cohort.

### 2026-12-15 12:16:41 · agx · Operating system and descriptor controls
Run python3 agx/scripts/nt_platform.py run or audit. Five libraries including 9a6e, a length-changing case, a smaller disagreement and two controls. Raw platform and platform.csv in agx/raw/cohort. First argv check corrected to exclude -N and resumed the saved compile.

Next — Finish cohort alignment and compare retained AIR for equivalent programs across the two paths.

### 2026-12-15 12:18:40 · agx · Apple-built offline archive runs on the M5 Pro
metal-tt -target air64-apple-macosx26.6 -arch applegpu_g17s -pack-metallibs -pack-scripts -disable-disk-cache -verbose agx/artifacts/cross/rsum.mtlp-json agx/artifacts/cross/rsum.metallib -o agx/artifacts/tt/rsum.archive. Reuse corpus.run in load mode. Logs agx/raw/tt.

Next — Test opposite-key failure, standalone entry loading and 9a6e strict lookup. All 130 offline pairs finished. Run alignment with explicit subtype 339 reader alongside 355.

### 2026-12-15 12:19:19 · agx · Full 131 MSC target panel and three reprints
Finished cohort.py. python3 agx/scripts/nt_align.py run. Reuse the object reader with the expected subtype 339 on G17g and 355 on G17S. Compare main, prefix, __TEXT, relocation tuples and GPU sections. Separate three copies of 9a6e for reporting. Raw extra-*.csv in agx/raw/cohort.

Next — Isolate both count exceptions and 5 target windows. Direct AIR cohort in progress. Verify Metal replay with the official 9a6e archive.

### 2026-12-15 12:19:19 · agx · Offline packaging preserves disputed 9a6e region
Use the metal-tt command from the reduction test with agx/artifacts/cross/9a6e*.mtlp-json and the original rt/artifacts/9a6e*.metallib (exact 16-character stem) into agx/artifacts/tt/resolve.archive. Extract via corpus.extract.

Next — Compare these two archived inputs via strict offline PSO load, same library and resource ABI. Include a strict miss control.

### 2026-12-15 12:20:50 · agx · Standalone native slice and descriptor matrix
Build agx/src/tt_hit.mm. Pass the original 9a6e library, 32 and first rsum, resolve, original device, G17S, then unfixed device, G17g and unbound G17S. Logs hit and extra in agx/raw/tt. All 21 tests require NewComputePipelineState with fail-on-miss and perform no dispatch.

Next — Use saved unfixed runtime, packaged and thin with the same max-only descriptor to dispatch the previously checked deep Resolve fixtures. Recover the fixed descriptor script if supported.

### 2026-12-15 12:21:48 · agx · Required shape is a hidden difference in exported scripts
Run metal-source --extract=metal-scripts --flatbuffers=json on rt and unfixed 9a6e archives. Compare agx/artifacts/tt/{rt,uf} scripts after label normalization. Add required_threads_per_threadgroup=[32,1,1] to the minimal -N script and compile G17S via metal-nt. Repeat tt_hit.

Next — Rebuild the unedited exported script and a repaired export. Use exact shape and max-only controls for deep device tests.

### 2026-12-15 12:22:55 · agx · Original script now reproduces the archive key after one field
Run metal-nt with -N on the metal-source export and on a copy with required_threads_per_threadgroup added. Test agx/src/tt_hit.mm against both compiled files using all three descriptors. Raw agx/raw/tt/recover.csv.

Next — Keep explicit shape in recovered scripts. Compare untouched archive outputs on admitted 9a6e inputs.

### 2026-12-15 12:24:09 · agx · Direct AIR 131-program offline comparison
python3 agx/scripts/nt_direct.py run or audit. The initial running interpreter retained the older strict subtype reader. After it finished writing all 131 pairs the updated audit read them without recompiling. See agx/raw/cohort/direct*.csv.

Next — Investigate the large 57 vs 1 contrast without assuming its cause. Preserve the direct route and MSC tags for every comparison.

### 2026-12-15 12:24:09 · agx · Prebuilt G17S archives dispatch the complete Resolve program
python3 agx/scripts/tt_device.py build and run or audit. Adapt only the load section of the existing deep input host. Both max-only and fixed groups 32×1×1 at dispatch, eight copies of 256 groups. Five prior CPU-admitted fixtures, reversed orders on 1 and 5. Raw agx/raw/tt/device.csv.

Next — Resolve 9dc1, d013 and branch evidence, and look for stable causes of offline mismatches. Record reusable strict-hit commands and output controls.

### 2026-12-15 12:26:37 · agx · Correction — same-key PSOs followed the first body
python3 agx/scripts/tt_identity.py build then run. Synthetic controls only. Hold one MTLFunction and descriptor, vary only byte 46 with compiler donors for sum/min/max in device, packaged and thin archives. Load nine strict PSOs before dispatch, issue both orders, three processes with different initial bodies.

Next — Run fresh-process synthetic controls with separate descriptors, functions and libraries to localize caching. Dispatch each 9a6e variant separately and inspect archive keys in prior studies. Use new process per key collision.

### 2026-12-15 12:29:00 · agx · Isolated Resolve archive dispatches
Test the 7 pristine 9a6e archives per fixture with one strict PSO per fresh process. python3 agx/scripts/tt_isolate.py run and audit reuse the deep replay checks. See agx/raw/tt/isolated.csv and isolated/.

Next — Run first-loaded-archive controls with new descriptors, functions, source and file libraries. Test independently keyed controls.

### 2026-12-15 12:30:07 · agx · New function requests vs actual function identity
python3 agx/scripts/tt_cache.py build, run, audit. 24 processes, 252 GPU outputs. Vary descriptor, function request, source compile, equal files with distinct URLs, distinct original libraries. Compare actual object identity. Raw agx/raw/tt/cache.csv.

Next — Check a repeated URL vs equal copies, in-memory loads and the actual deep host. Verify the function identity condition and earlier measurements before interpreting performance.

### 2026-12-15 12:31:14 · agx · Object lifetime predicts the first-body effect
python3 agx/scripts/tt_lifetime.py build, run, audit. 378 additional synthetic dispatches plus 14 strict PSOs reusing the real deep host through PSO creation. See agx/raw/tt/{lifetime,observe}.csv.

Next — Separate function lifetime from key fields with the same MTLFunction and three descriptor shapes. Check behavior with explicit miss options and report scope.

### 2026-12-15 12:32:16 · agx · Descriptor lookup vs dispatch identity
Synthetic reductions only. python3 agx/scripts/tt_shapes.py build, run, audit. Keep a single function. Alternate three descriptor requests times three known bodies. 27 strict open controls plus 54 outputs. See agx/raw/tt/shapes.csv and shape-hits.*.

Next — Test unmodified dynamic and fixed-size code with actual threadgroup size input. Check if a normal Metal workflow can observe a correctness difference.

### 2026-12-15 12:33:19 · agx · Fixed width must match the declared maximum in this offline path
python3 agx/scripts/tt_size.py build, initial script requesting required 16×1×1 with a max of 64. Save failed descriptor and diagnostics as ts16-reject.*.

Next — Retry matching maximum and required widths. Add fixed 2D layouts with different X and equal 64 total to compare specialization on one maximum.

### 2026-12-15 12:33:39 · agx · Unmodified thread count queries
python3 agx/scripts/tt_size.py build and run. Four unpatched offline archives. Hold one function, issue 24 creation orders and two execution orders including dynamic PSOs with 16/32/64 threads. Raw agx/raw/tt/ts{,-archives}.csv.

Next — Run the equal-count 2D control and finish the descriptor matrix audit.

### 2026-12-15 12:34:36 · agx · Constant thread count with three distinct 2D layouts
python3 agx/scripts/tt_size.py build xy then run xy. Corrected the output path before the first dispatch. 64×1, 32×2, 16×4 and a dynamic descriptor. Compare 64×8 words, including four sentinel words per lane. See agx/raw/tt/xy.csv.

Next — Consolidate lookup keys, packaging and entry controls. Analyze two remaining branch-count exceptions.

### 2026-12-15 12:35:34 · agx · Strict key recovery and diagnostic field audit
python3 agx/scripts/tt_prepare.py build, run, audit reuses packaged binaries, exports and 30 hit tests. python3 agx/scripts/tt_shapes.py audit checks the 27 synthetic controls and groups outputs by maximum. See agx/raw/tt/{prepare,controls}.csv.

Next — Return to two extra runtime branch candidates. Compare relocation sites and candidate alignment without imposing a decode.

### 2026-12-15 12:36:34 · agx · Two ambiguous alignments and all sampler relocations
python3 agx/scripts/nt_exceptions.py run or audit. Allow one extra runtime candidate, preserve layout classes and compare target neighborhoods. Compare all ordered relocation records, metadata and first eight bytes at each site. See agx/raw/cohort/{candidates,relocs,metadata}.csv.

Next — Probe GPU metadata and runtime statistics against controlled kernels before assigning meaning. Record reproducible cohort and archive tests.

### 2026-12-15 12:38:14 · agx · Metadata table hypotheses
Inspect the little-endian root and vtable offsets in __GPU_METADATA on rsum, steps1/4/8, MatMul, HairOnly and Resolve. Check installed metal-source, metal-objdump, metal-readobj help. See subsequent agx/scripts/meta.py for the parser.

Next — Document and commit the completed archive-control work. Then test independent variable, private-array, shared-array and register-pressure controls and classify any stable fields.

### 2026-12-15 12:39:53 · agx · Native cohort and archive control audit
sh agx/scripts/nt_audit.sh checks the retained command records, tables and outputs across both studies. See OFFLINE-ARCHIVES.md, REPRODUCE.md and agx/raw/cohort/nt-audit.log.

Next — Build controlled GPU_METADATA field tests and test for private memory accesses and live-range pressure.

### 2026-12-15 12:42:15 · agx · Known shared sizes separate two metadata quantities
python3 agx/scripts/meta.py build then python3 agx/scripts/meta_trials.py run arrays-small. Generate 24 MSL kernels with random integer words, dynamic indexing and strict archive loads. Compare MTLComputePipelineState.staticThreadgroupMemoryLength and 512 output words. agx/raw/meta/arrays-small.csv.

Next — Try scalar register pressure with no arrays, then independent held-out sizes, stack opcode probes and a counterexample search.

### 2026-12-15 12:42:53 · agx · Array-free live values reproduce private field growth
python3 agx/scripts/meta_trials.py run pressure-small. Load independent scalar values at 64-lane strides from volatile uint words. Synchronize, then use all scalars in reverse order in a noncommuting hash. Repeat with ushort truncation. agx/raw/meta/pressure-small.csv.

Next — Add dense near-threshold and held-out scalar/array widths. Check allocation plateaus and private address semantics via controlled integer substitutions.

### 2026-12-15 12:44:13 · agx · Private array and array-free thresholds
python3 agx/scripts/meta_trials.py run arrays and run pressure. Add 117 array and 94 live-scalar tests, then tabulate all 245. Model f14=align16(source bytes+4) when a private array has a frame. f0=min(126, uint count+2) for the live-uint program.

Next — Test unseen sizes around each threshold, vary scheduling and data width independently. Search for per-thread stack candidate encodings and validate predictions on non-training programs.

### 2026-12-15 12:46:02 · agx · Held-out private and allocation field predictions
Before dispatch, python3 agx/scripts/meta_validation.py predict saved 164 rows with SHA256 3eb1a64044c7ba5f0e0f538b1fab35052f383452e6c64cce85e7094d81ef3602. Then run and audit. Includes 33–35 ushort, 249–251 live ushort, non-power-of-two shared storage, and 28 new uint pressure counts. agx/raw/meta/{predicted,held,checks}.csv.

Next — Look for stack load/store candidates with stable framing and independent validation. Check if f0 has the same units in other programs. Compare optimized and reference program metadata.

### 2026-12-15 12:46:40 · agx · Reject direct reuse of the published stack matcher
Inspect all even positions in live-uint-(120..320) and private uint controls after pressure appears. Compare first-byte gates for Mesa AGX2.xml stack_load and stack_store. Check candidate deltas across live counts.

Next — Force private reads and writes at known constant offsets into a dynamically initialized array. Predict held-out bytes and use only whole compiler-confirmed substitutions.

### 2026-12-15 12:47:40 · agx · Two constant private memory access forms found
python3 agx/scripts/private.py run sample. Initialize 128 private uints with a dynamic rotation. Return one constant entry or replace one entry and hash the whole array. Vary k, compare complete mains. agx/raw/meta/idx-sample.csv.

Next — Train the high bits and compact threshold at 1024 uint, test hold-outs before compiling, then load only exactly compiler-matched substitutions.

### 2026-12-15 12:48:25 · agx · Eleven private-slot displacement bits
python3 agx/scripts/private.py run powers. Two 1,024-word private arrays, one access varying by compiler build. Compare offset k+1 at 27 indices per mode. agx/raw/meta/idx-powers.csv.

Next — Save the two bit maps, predict both full bodies for held-out indices before compilation and execute confirmed equal-length donor controls.

### 2026-12-15 12:49:25 · agx · Private slot predictions matched all 128 new main sections
python3 agx/scripts/private_fields.py predict wrote SHA256 57fce75b4e2fc7f720a375a19bbc36f55acc0022719b4dea973039eb4ac14825 before the test. python3 agx/scripts/private.py run test and python3 agx/scripts/private_fields.py audit. See agx/raw/meta/idx-{predictions,test}.csv.

Next — Run separate-process synthetic archive substitutions using an equal-width reference. Check spill access patterns and marker specificity.

### 2026-12-15 12:49:57 · agx · Execution-verified private uint offset substitutions
python3 agx/scripts/private_swap.py run or audit. In each fresh process use k=0 for writes and short reads, k=63 for long reads. Replace only a four- or eight-byte window, require exact donor main and identical metadata and no relocations. See agx/raw/meta/idx-swaps.csv.

Next — Test the offset bit maps on automatic scalar spills using written slots, equal register contexts and complete CPU hash references. Validate before scanning captured programs.

### 2026-12-15 12:51:23 · agx · First automatic spill substitutions and a negative control
python3 agx/scripts/spills.py run pilot. For 144 independently loaded uints, swap two already emitted 8-byte read windows for slots 0 and 7, exchange writes or do both. Test duplicating slot 1 in place of slot 0 separately. See agx/raw/meta/spill-pilot.csv.

Next — Keep slots one-use and in bounds. Try independent single and double permutations on additional panels. Check the zero explanation on all outputs and determine which byte fields denote register selection.

### 2026-12-15 12:52:20 · agx · Slot permutations across six pressure levels
python3 agx/scripts/spills.py run round. Require paired written and read slots and two existing compiler windows identical outside slot bits. Exchange whole donors with no invented instruction. agx/raw/meta/spill-round.csv. Also invert the final uint multiply for the prior duplicate trial.

Next — Cross-check offset range and visibility on programs with private frame field zero, independent arrays and the stored 72 pressure cases. Avoid counting arbitrary candidates as instructions.

### 2026-12-15 12:53:59 · agx · Compiler loads differ by one bit for repeated scalar uses
python3 agx/scripts/reuse.py run pilot. Volatile loads once, then two or three full dependent hashes in repeated or alternating order. Inspect known scalar read slots. See agx/raw/meta/reuse-pilot.csv.

Next — Replace the earlier read with its compiler-emitted 22 variant before a duplicate. Check against both the original and zero prediction with complete arrays.

### 2026-12-15 12:54:40 · agx · One bit restores the missing scalar
python3 agx/scripts/keep.py run pilot. Replace the first slot-1 read by the exact earlier-use window from the two-use compiler body. Keep the original slot-0 instruction for one control. Separately repeat the original slot-1 final read there. Compare the latter archive directly to the failed duplicate image.

Next — Check other positions and live sizes. Look for syntactic gates and safe upper bounds on the controlled patterns before transferring to real programs.

### 2026-12-15 12:55:02 · agx · Repeated-use transfer to more operand pairs
python3 agx/scripts/keep.py run more. Twenty pairs across the 144- and 160-value kernels. For each clear the bit via the two-use compiler donor, keep or substitute the later slot. agx/raw/meta/keep-more.csv.

Next — Build conservative read/write signatures with the measured slot bits. Tabulate against independent zero-frame and pressure programs, including both frontends on all 131.

### 2026-12-15 12:56:31 · agx · Narrow scalar signatures on 1,735 synthetic objects
python3 agx/scripts/spill_view.py controls run. Calibrate AND/OR of slot-masked windows from 52 uint and four repeated-use programs. Require eight-byte windows at even offsets. Count separate exact tested contexts. Scan retained controls including all 72 earlier live group exchanges.

Next — Apply unchanged masks to 262 reference programs then the unduplicated paths of retained variants. Report false positives, zero hits and frame conflicts.

### 2026-12-15 12:56:53 · agx · Original RT and direct libraries match the pressure hypothesis
python3 agx/scripts/spill_view.py originals run. Same bit masks across all 131 paired original and direct archive mains. agx/raw/meta/scan-originals.csv includes exact-context and wider candidate counts and per-program checks.

Next — Finish retained variant sweep and correlate with earlier optimizations for counterexamples. Extend width and private-field validation.

### 2026-12-15 12:57:13 · agx · Retained variants and false-positive controls
python3 agx/scripts/spill_view.py retained run or audit. Freeze 4703 local archive paths in agx/raw/meta/cohort.txt. Deduplicate by main hash. Compare inferred frame size, shared memory words and visible in-frame slot windows independent of performance.

Next — Identify a useful pressure experiment from actual programs. Check matched variants for counterexamples and measure the same controlled live integer workload across spill onset.

### 2026-12-15 13:00:10 · agx · Same volatile load set and hash, opposite direction
python3 agx/scripts/meta_clock.py build, compile normal and run normal 512. Reuse RT timestamp code, PCG data, 32,768 lanes, fresh buffers, 48 intervals, two orders, 64 to 320 values, four schedules. See agx/raw/meta/clock/normal*.csv.

Next — Repeat with a shared working output and per-sample GPU snapshots between encoders. Check ordering and the volatile/AIR operation order before extrapolating.

### 2026-12-15 13:01:00 · agx · Independent load order changes pressure and GPU time
python3 agx/scripts/meta_ordered.py build, compile normal, run normal 512. Shared output cleared then copied out by separate GPU blits. Three warmups, discard first timed rotation, 11 measured rotations, two orders. agx/raw/meta/ordered/normal-512.csv.

Next — Test nonvolatile distinct addresses, width controls, loop-free repeated inputs and equivalent AIR order edits on pure reads. Inspect retained real-program pressure patterns.

### 2026-12-15 13:02:02 · agx · Ordinary immutable loads remove the large order effect
python3 agx/scripts/meta_pure.py compile pure then run pure 512. Remove only volatile in the MSL generator, retain one barrier and identical PCG inputs. agx/raw/meta/ordered/pure-{inputs,512}.csv.

Next — Test barrier-free and restricted-value controls. Inspect real DXIL and AIR for volatility, resource loads and scheduling barriers before deciding what transfers.

### 2026-12-15 13:02:45 · agx · Fence-free pure loads show the same negative result
python3 agx/scripts/meta_pure.py compile free then run free 512. Four schedules without the synthetic barrier. agx/raw/meta/ordered/free-512.csv.

Next — Inspect the 16-bit restricted-domain panel and the ordering of embedded AIR.

### 2026-12-15 13:02:45 · agx · Known narrow values reduce storage without changing load order
python3 agx/scripts/meta_pure.py compile narrow then run narrow 512. Supply identical uint input words masked to 16 bits on the host. Compare full and ushort live values in a reverse hash. Four routes, unchanged 32-bit addresses and output, no reordering of the baseline loads.

Next — Audit AIR order, resource attributes and read widths in WinMac. Look for bounded values carried across high-pressure regions.

### 2026-12-15 13:03:23 · agx · Compiler stage evidence from 112 AIR modules
python3 agx/scripts/meta_pure.py profile run. Use archive_ir.ir on the same captured PSOs. Count volatile loads, XORs and which instructions precede first use. agx/raw/meta/ordered/schedule-ir.csv.

Next — Consolidate a GPU-free audit and a reproducible native pressure report. Then check which memory restriction or bounded values actually exist in WinMac.

### 2026-12-15 13:05:49 · agx · Pressure milestone and audit
sh agx/scripts/meta_audit.sh. Full retained verification, including load address sequence reconstructed from all 112 AIR modules. See PRESSURE.md and agx/raw/meta/audit.log.

Next — Move to MSC/DXIL analysis. Count volatile and resource operations on the retained programs. Prioritize provably narrow values crossing high-pressure regions. Keep the existing emitter and replay implementation untouched.

### 2026-12-15 13:07:52 · msc · Volatile scheduling effect has no direct counterpart in the retained IR
python3 msc/scripts/memory_ir.py run. Three stages for 131 hot programs, DXIL and MSC for current matrix and both lighting captures. Count load flags, address spaces, atomics and resource calls. See msc/raw/lifetime/{memory,intrinsics}.csv and crates/winmac-shader/src/emit/bitcode.rs:1763.

Next — Compute phi-edge-aware liveness and observable width candidates on the retained AIR. Measure the pressure overlap and narrow only proven values in an isolated variant.

### 2026-12-15 13:09:38 · msc · First pressure peaks in SSA
python3 msc/scripts/live_ir.py run pilot. Reuse the RT graph parser, assign phi inputs to their incoming predecessors, iterate live sets to convergence and verify the backward local walk. Count simple 16-bit integer range facts and peak SSA name classes. See msc/raw/lifetime/peaks-pilot.csv.

Next — Extend the census. Inspect the 21 integer ranges in HairOnly and provenance of long-lived loads. Restrict changes to pure complete-width reconstructions, verify actual device behavior.

### 2026-12-15 13:11:16 · msc · Liveness coverage and table-driven arithmetic opportunity
python3 msc/scripts/live_ir.py run all. Reuses pilot rows. msc/raw/lifetime/peaks-all.csv. Inspect the peak graph in 9a6e and compare the existing 21-block independent CPU/GPU slice.

Next — Confirm shared shape, independent address proofs and full input reuse. Use a controlled slice before any compiler change.

### 2026-12-15 13:11:45 · msc · Checkpoint before the Resolve selector experiment
Inspect the 9a6e loop via rt/scripts/slice_memory.py and slice_build.py and compare the peak to the independently exercised 21-block loop. Preserve its CPU oracle, all mask and geometry controls and existing baseline. No writes to original study libraries.

Next — Move to an isolated AIR PoC. First prove which source loads correspond to each row on the independent synthetic bounds. Compare selected addresses and finite loop peeling with untouched replay.

### 2026-12-15 13:14:53 · air · Checked eight-row lookup model in the retained Resolve slice
python3 air/scripts/rows_model.py run. Match four independent selector chains by data flow, enumerate all 16,384 indices for each, and re-evaluate the addresses for every legal record. air/raw/rows/layout.csv.

Next — Build read-on-demand, peel-seven, wrong-fallback and original strict pipelines. Probe mismatches before timing.

### 2026-12-15 13:15:42 · air · Three alternate libraries with preserved scalar operation order
python3 air/scripts/rows_build.py run with the Apple toolchain on PATH. Reuse the union and lane slices unchanged as controls. Compile scalar address selection, a single vector load, seven guarded specialized iterations plus default tail and intentional all-default errors. metal-opt dce,verify. air/artifacts/rows.

Next — Run the strict GPU probe with both traversal baselines and check sensitivity of the negative controls.

### 2026-12-15 13:16:24 · air · M5 Pro strict probe catches incorrect row choices
python3 air/scripts/rows_run.py probe 16. Preserve strict archives and 512-thread mask runner inputs, outputs, trial, CPU and extraction files at air/raw/rows/probe16-probe. Compare full payloads and native bodies.

Next — Increase to 4,096 lanes with both program orders, three count domains and repeated timings. Check CPU traces and paired latency against each parent.

### 2026-12-15 13:17:29 · air · Lookup and guarded peeling timings
python3 air/scripts/rows_run.py sweep 4 16 64 and python3 air/scripts/rows_check.py run. Six independent orders, 4,096 lanes, synthetic mixed record types, all 12 masks. air/raw/rows/sweep*-{times,native,cpu}.csv.

Next — Test a split tail and factor reuse to isolate the gain. Audit constant counts, fallback and early exits. Profile recurrence in full programs before extending an exact variant.

### 2026-12-15 13:18:56 · air · Selector boundary control and three additional schedules
python3 air/scripts/rows_tail.py build run then python3 air/scripts/rows_tail.py gpu edge. Separate the fallback tail without peeling, peel with predicated updates, or precompute eight pure factors. Table includes counts 0, 1, 2, 7, 8, 9, 254 and 255. air/raw/rows/tail-edge*.

Next — Compare all four schedules on the same short, exact-boundary and longer synthetic count patterns with both program orders. Check actual count coverage where the nested block executes.

### 2026-12-15 13:19:32 · air · Predicating a finite prefix and letting Apple peel a bounded loop
python3 air/scripts/rows_tail.py gpu single all8 r9 r64. Compare 10 strict pipelines across both orders and 12 masks. Check AGX body SHA per order at air/raw/rows/tail-*-native.csv.

Next — Instrument CPU entry and inner visits for exact counts. Try one early-exit then predicate the other six iterations. Keep a direct check against both original libraries.

### 2026-12-15 13:20:13 · air · Host histograms explain count coverage and quantify fallback work
python3 air/scripts/rows_hist.py run. Add counters before the zero-count branch and at each retained step, verify every saved CPU byte and join loop hits from the unmodified host. See air/raw/rows/*-counts.csv. First preheader-only counts are preserved separately as *-hist.csv.

Next — Measure one early exit with identical schedules elsewhere and test an allocation-economical hybrid. Retain the unspecialized baseline.

### 2026-12-15 13:21:06 · air · Retained exit placement and stable middle split
python3 air/scripts/rows_windows.py build run then python3 air/scripts/rows_windows.py gpu single all8 r9 r64. Reuse all table, input and CPU bytes from the previous comparison. Retain exits at 1, at 1 and 4 or at 3. air/raw/rows/windows-*.

Next — Freeze the middle split. Test on held-out low/boundary/uneven counts, include full and sparse controls. Measure recurrence and execution in intact Resolve programs.

### 2026-12-15 13:21:44 · air · Held-out bypass control
python3 air/scripts/rows_hold.py gpu inactive. CPU counters record all 843,112 decisions and zero inner steps. Resolved a missing CSV import in the final assertion and audited without re-running the GPU.

Next — Continue held-out tiny, mid, past, rare and uneven cases with exactly the same third-step exit.

### 2026-12-15 13:22:21 · air · Held-out record types, data and count distributions
python3 air/scripts/rows_hold.py gpu tiny mid past rare uneven. Keep only exit three before the default tail. Replace record arm assignment, coefficients and counts independently. Recheck host histograms. air/raw/rows/hold-*.

Next — Audit the complete slice results and document the limited inference. Before porting, map actual repeated chains from source to both AIR outputs. Check the CPU path on the intact programs.

### 2026-12-15 13:23:53 · air · Reproduced selector study and checkpoint for source coverage
bash air/scripts/rows_audit.sh with Apple PATH. Rechecked all alternate libraries, extracted native hashes, outputs and CPU counters. MSC memory audit and both pilot and all liveness audits passed. See SELECTORS.md, REPRODUCE.md and air/raw/rows/audit.log.

Next — Switch to source and intact-program analysis. Map all occurrences of this selector in MSC and direct outputs. Establish which are CPU-reachable with the current full Resolve fixtures before changing any full program.

### 2026-12-15 13:25:52 · rt · The intact replay can expose coefficient-selection errors
python3 rt/scripts/coeff_cases.py run. Join 182 retained typed CPU walks against the five direct AIR selector blocks, then feed the existing complete interpreter slot 73 word 6 bit 24 and word 15 high byte per 512-byte synthetic record. rt/raw/coeff/{previous.csv,probe-*}.

Next — Establish all-site counts and exact provenance. Add an isolated guarded transform for the selected loop and cross-check CPU owners and GPU references before timing.

### 2026-12-15 13:27:47 · rt · Selector chains precede both GPU backends
python3 rt/scripts/coeff_scan.py run. Check four complete chains with synchronized cases 1–7 or 2–7 in a self-loop with an induction phi, at WinMac SSA, DXIL, MSC AIR and direct AIR. rt/raw/coeff/sites.csv.

Next — Build guarded AIR forms on the full typed-output site only. Require an affine unit index, monotone exit, fixed safety bound, no effectful operations, single local state result and independent count. Compare size, pressure, CPU correctness and stage time.

### 2026-12-15 13:29:23 · rt · Complete typed host pilots
python3 rt/scripts/coeff_fixture.py run 1. Reuse the two prior host walks, check 131 handles, exact per-lane ownership masks, visit counts, unmodified texture, independent address set and both typed outputs. rt/raw/coeff/host-*-1-*.

Next — Prepare 256 groups for timing while building the guarded loop pass. No dispatch until the per-profile CPU proofs pass.

### 2026-12-15 13:29:58 · rt · All group-level reference checks pass at 8,192 lanes
python3 rt/scripts/coeff_fixture.py run 256. Two complete WinMac SSA walks per input, known typed-store addresses and hit counts with unchanged texture and ownership model. rt/raw/coeff/host-*-256-*.

Next — Check a single-site specialization versus count hoisting, repack controls and original MSC/direct libraries. Run a one-group device comparison before timings.

### 2026-12-15 13:31:33 · rt · Conditional full-program AIR variants assembled on both frontends
python3 rt/scripts/coeff_compile.py run with Apple PATH. coeff_pass.py checks induction, cap, monotone exit, single result, pure calls and invariant count address. Limit the experiment to the CPU-hit site and immutable bindings. rt/artifacts/coeff.

Next — Compare all thirteen original and variant pipelines against CPU on the sensitive one-group case with strict archive hits. Test a mixed ownership layout before scaling.

### 2026-12-15 13:32:38 · rt · Full 9a6e probe and count-hoisting null result
python3 rt/scripts/coeff_device.py gpu eight mixed. Reuse typed_device.run7 on 32 lanes with strict archive hits and the established binding model. rt/raw/coeff/pilot-{eight,mixed}.

Next — Reuse the existing strict archive reload helper and stage-counter timer on larger cases, two orders per frontend with hashes and per-trial timing. Check code size and metadata for pressure changes.

### 2026-12-15 13:33:23 · rt · First whole-program selector timings show substantial dilution
python3 rt/scripts/coeff_time.py build then python3 rt/scripts/coeff_time.py gpu eight uneven long off. Reuse typed timer and sibling_reload.inc to hit saved strict libraries. Eight 8-dispatch samples plus warm-up per order. rt/raw/coeff/time-*.

Next — Finish the other nine layouts. Separate legal count range evidence from synthetic stress, and quantify baseline order noise and static metadata differences.

### 2026-12-15 13:34:03 · rt · Full selector panel and mask interaction candidate
python3 rt/scripts/coeff_time.py gpu short single five mixed spread sparse repeat fallback positive. Stored stage counter trials for 13 total layouts, both frontends and both program orders. Compare active work by host visit count.

Next — Check interactions with the earlier correct ownership transform. Test the same schedules against already optimized traversals and distinguish setup changes from the marginal value of this pass.

### 2026-12-15 13:34:57 · rt · Independent traversal and coefficient schedules combine correctly
python3 rt/scripts/coeff_join.py build run and python3 rt/scripts/coeff_join.py check gpu. Reuse the exact lane and direct own AIR controls in a factorial comparison. Validate first in a one-group 24-record spread. rt/raw/coeff/pilot-join.

Next — Run the same 13 workloads in both orders, pair against local ownership as well as the original traversal and preserve per-order stage deltas.

### 2026-12-15 13:35:48 · rt · Conditional structural screen and applicability
python3 rt/scripts/coeff_screen.py run. Apply the full monotone-exit guard and produce a candidate in memory on both AIR paths. Check the measured peak overlap by stage. rt/raw/coeff/eligible.csv.

Next — Inspect the rejected equality exit and compare its source bounds with the monotone form. Check earlier path coverage before attempting another transformation.

### 2026-12-15 13:35:48 · rt · Non-additive whole-shader gains with local ownership
python3 rt/scripts/coeff_join.py gpu. Full two-by-three matrix for each frontend and all profiles, reversed order, seven non-warmup samples of eight dispatches each. rt/raw/coeff/joint-*.

Next — Record pairwise statistics including within-order effects and archive metadata. Inspect the separate earlier selector for evidence on realistic count bounds.

### 2026-12-15 13:36:43 · rt · Selector timing and native audit
python3 rt/scripts/coeff_results.py run then audit. Pair per trial and order against each actual parent, join CPU visit counts, duplicate controls, GPU output hashes, private-frame metadata and candidate counts. See rt/raw/coeff/{paired,summary,metadata,host}.csv.

Next — Add refusal and semantic equivalence tests. Inspect the equality-terminated earlier site under a different CPU profile. Keep the 64 rejected sites separate.

### 2026-12-15 13:37:59 · rt · Equality site uses a different fallback and can run with the later site
python3 rt/scripts/coeff_early.py run 1. Keep lit-shift metadata, use bit 24 with high selector bits 3, vary count and row intensity. See rt/raw/coeff/early. Earlier b498 chooses row one by default and only tests rows 2 through 7.

Next — Check the two simultaneous loops against independent analytical counts and the original nested-control assertions. Derive sticky done-state logic and reject changing equality into a range test without proof.

### 2026-12-15 13:38:36 · rt · Shared flag activates two distinct selector exits
python3 rt/scripts/coeff_both.py run 1. Validate 154 descriptors and the prior nested mask visits, selection partitions, mip accesses, sentinels and output bytes. Check step predictions from 24 records at the earlier loop and the later count sum over the last twelve.

Next — Validate full group size and implement equality-safe specialization. Compare early only, late only, both, and the existing nested ownership variant. Keep the original cap.

### 2026-12-15 13:39:31 · rt · Equality guard counterexamples and full-reference coverage
python3 rt/scripts/coeff_tests.py run. Compare 2,048 control sequences including all count bytes, four schedules and both exit predicates. Mutate 34 structural inputs. See rt/raw/coeff/{exits,refused}.csv. Reuse the retained exit bit until the next actual branch on equality loops.

Next — Compile early-only and combined forms, verify the retained-exit boundary cases, and benchmark with the previous traversal optimization.

### 2026-12-15 13:39:43 · rt · Full nested reference panel
python3 rt/scripts/coeff_both.py run 256. Keep the earlier visitation cap. Reference files at rt/raw/coeff/early/*-256-{stock,both}.

Next — Use the existing water device and warm-panel6 strict counter harness with matching eight-library panels. Keep the synthetic record selector and resource layout unchanged.

### 2026-12-15 13:41:48 · rt · Equality-safe dual-loop pilot
python3 rt/scripts/coeff_two_sites.py build run then python3 rt/scripts/coeff_two_sites.py gpu 1 uneven. Original and nested local-owner, early-only, late-only and both schedules per backend. Use the retained full-program 154-handle device.

Next — Reload the exact archives on the remaining accepted boundary cases at one group. Time full-size accepted cases with both orders after passing.

### 2026-12-15 13:42:20 · rt · Small full-program boundary suite completed
python3 rt/scripts/coeff_two_sites.py gpu 1. Strict archive reload per program with old nested replay functions and manifest checks. rt/raw/coeff/early/summary-*-1.csv.

Next — Collect pending 256-group stage counters and inspect bypass cases, interaction and aggregate checks.

### 2026-12-15 13:42:56 · rt · Joint two-site effect survives the faster ownership path
python3 rt/scripts/coeff_two_sites.py gpu 256 and python3 rt/scripts/coeff_rollup.py run. See rt/raw/coeff/early/{combined,visits,native}.csv with every counter and host reference beside the summaries. 13 inputs times 16 pipelines times two orders.

Next — Check extended guard coverage and guard mutations. This evidence justifies an isolated earlier compiler implementation, initially on the two exercised sites with both serializers.

### 2026-12-15 13:43:28 · rt · Extended selector screen
python3 rt/scripts/coeff_screen.py run eq. Require equality rather than a range test on first-case-two forms, a loop-independent upper byte and sticky completion across predicated steps. Use the same graph and caller controls. rt/raw/coeff/eligible-eq.csv.

Next — Audit the accumulated probes, schedules and first-byte-preserving repack controls before switching to WinMac implementation.

### 2026-12-15 13:44:28 · rt · Checkpoint before independent WinMac SSA specialization
bash rt/scripts/coeff_audit.sh. See COEFFICIENTS.md, rt/raw/coeff/audit.log and REPRODUCE.md. All controls and transformed outputs retained locally.

Next — Switch to WinMac and MSC. Build a disposable copy based on the existing private compiler with live symbolic export. Implement a reversible graph transform for the proven loops. Preserve source order, phis and byte controls. Compare dual-frontend PSOs against AIR edits on the same inputs.

### 2026-12-15 13:47:44 · msc · Disposable compiler inspection and no-change controls
python3 msc/scripts/prefix_build.py build first then python3 msc/scripts/prefix_build.py run inspect. Offline copy of the nested compiler with no runtime changes. Inspect the raw CFG after cleaning using msc/src/prefix_inspect.inc, preserve individual logs in msc/raw/coeff.

Next — Implement a live Rust guard using raw blocks and operands, inspect coverage, then specialize by shape. Preserve an independent refusal path for unsupported flags, loads and edges.

### 2026-12-15 13:48:37 · msc · Live-graph edit placement
Review Plan, live, edge_fast and term in the private compiler bitcode.rs, along with opt::map_operands and study_export. Use the opt submodule in a separate worktree copy to avoid widening any helper visibility.

Next — Add Rust detector in msc/src/study_prefix.rs and study hooks in prefix_build.py only. Preserve prefix_inspect.inc and raw inspection logs. Check controls on both serializers and no-match coverage before broadening.

### 2026-12-15 13:50:00 · msc · Live Rust selector guard
python3 msc/scripts/prefix_build.py build scan then python3 msc/scripts/prefix_build.py run scan. Use actual live phi, type, term, effect, SRV annotation, invariant count, user and merge checks in msc/src/study_prefix.rs. Retain both original and nested ownership modes.

Next — Create a finite prefix retaining conditional state and a single count read on the entry path. Preserve critical edges and the existing safety counter. Exercise both original serializers.

### 2026-12-15 13:50:53 · msc · Prefix emitted at live WinMac SSA
python3 msc/scripts/prefix_build.py build edit then python3 msc/scripts/prefix_build.py run off eq uge all. Rust emits seven specialized updates, one invariant read, sticky completion for equality, critical-edge blocks and a phi feeding the old merge. See msc/artifacts/coeff and msc/raw/coeff.

Next — Try both paths through Apple compilation. Independently compare graph semantics including every retained phi and masked update against the original. Then run existing CPU-approved inputs, and cross-check archived bodies against AIR-only controls.

### 2026-12-15 13:51:54 · msc · Both serializers accept the live-graph change
air/scripts/py msc/scripts/prefix_routes.py direct and python3 msc/scripts/prefix_routes.py msc with the Apple PATH. Reuse rt_air.generate with LLVM verification and the PR58 MSC driver. See msc/raw/coeff/{msc,direct}.log.

Next — Compile the transformed graph to CPU interpreter ops independently. Verify new phis, count domains and exact outputs against both previous CPU references before the full counter panel.

### 2026-12-15 13:52:52 · msc · Original host interpreter executes edited WinMac graphs
python3 msc/scripts/prefix_host.py build then python3 msc/scripts/prefix_host.py run 1. Reuse sibling_scan bytecode generator and nested/walk with all ownership overrides removed. Compare edited programs directly to saved references. See msc/raw/coeff/host.

Next — Run full-size interpreter checks. Cross-check control-flow and operand structure, then use strict archives for the pilot. Avoid performance measurements during the CPU batch.

### 2026-12-15 13:54:57 · msc · Live WinMac prefix reaches M5 Pro
python3 msc/scripts/prefix_gpu.py gpu 1 uneven. Reuse the two-site harness for 16 PSOs. Its check7 looked up reference basenames locally. Mirror three checked references and reuse completed MSC observations. msc/raw/coeff/gpu.

Next — Complete all one-group inputs. Compare archived main digests to earlier AIR experiments. Verify structural expression equality and exercise the full panel after CPU work.

### 2026-12-15 13:56:04 · msc · Whole emitted graph differential and reachability-independent checks
python3 msc/scripts/prefix_host.py run 256 and python3 msc/scripts/prefix_gpu.py gpu 1. python3 msc/scripts/prefix_proof.py checks symbolic operands, preheader masks, original backedges, both carried values and cap, new joins, all outside edges and definitions and the effect counts. msc/raw/coeff/{host-256,one,proof}.log.

Next — Run stage counters through the existing strict archived routes for both ownership variants. Compare device results and bodies with the post-processed experiments. Exercise generic guard transfer over the cohort.

### 2026-12-15 13:58:48 · msc · WinMac prefix timing against unmodified and owner parents
python3 msc/scripts/prefix_gpu.py gpu 256 then python3 msc/scripts/prefix_results.py run. Paired strict stage timestamps for 13 intact synthetic cases. See msc/raw/coeff/{large.log,combined.csv,air_native.csv,overlay.csv,gpu/}.

Next — Screen all 131 decoded programs, independently verify each transformed CFG. Check whether three unreached transformations affect active work. Add rejection tests.

### 2026-12-15 13:59:46 · msc · Rust guard transfer and byte-identical fallback
python3 msc/scripts/prefix_panel.py run. Compare the private recognition logs with the independent four-column chain scanner and every original root, layout, SSA and DXIL hash. See msc/raw/coeff/panel/{screen,guard}.csv.

Next — Finish reconstructed prefix and tail checks on all changed programs, then generate both libraries and archive every changed pipeline.

### 2026-12-15 14:00:17 · msc · Independent whole-graph proof over 58 changed variants
python3 msc/scripts/prefix_panel.py prove. Rebuild every original expression DAG under constant row predicates, compare each seed, tail and carried edge with the actual emitted SSA and map other blocks through the edge splits. See msc/raw/coeff/panel/proof.csv.

Next — Compile both paths and check actual archived bodies. Measure collateral effects on the intact dispatch.

### 2026-12-15 14:00:50 · msc · WinMac coefficient panel compiles both ways
With Metal toolchain on PATH, air/scripts/py msc/scripts/prefix_panel.py direct and python3 msc/scripts/prefix_panel.py msc, using the existing PR58 adapter. msc/raw/coeff/panel/{direct,msc}.log. Reused focus builds.

Next — Capture strict archives via the existing panel host. Measure changes to calls, selector footprints, native size and private frame.

### 2026-12-15 14:01:57 · msc · Lowered IR footprint after verified peeling
python3 msc/scripts/prefix_delta.py run ir. Recount the previously screened chains and compare intrinsics and static selects across SSA, DXIL and both AIRs. See msc/raw/coeff/panel/{ir.log,ir.csv}.

Next — Finish private-frame comparisons. Check whether extra copies reflect direct CSE, and isolate editing dormant loops from visited sites.

### 2026-12-15 14:03:46 · msc · Guard sensitivity on live Rust Module objects
python3 msc/scripts/prefix_build.py build checks and python3 msc/scripts/prefix_build.py run checks. msc/src/prefix_checks.inc temporarily changes one operation at a time in the disposable compiler, leaving Plan fixed. Harder guard requires a loop-local bitcast carry.

Next — Check all eligible hashes after the guard refinement. Select active and inactive sites from a frozen independent host trace.

### 2026-12-15 14:03:59 · msc · Strict native transfer of the conditional specialization
python3 msc/scripts/prefix_panel.py archive then python3 msc/scripts/prefix_delta.py run native. Reuse archive-panel with required 32×1×1, strict reload, extract and meta. msc/raw/coeff/panel/{msc-arch,direct-arch,native}.csv.

Next — Keep the unedited baseline as fallback. Repeat negative guard controls across the 58, then isolate site choice and pair timings.

### 2026-12-15 14:04:50 · msc · Trace-derived controls with the same graph proof
python3 msc/scripts/prefix_controls.py run profile. Freeze sites by the earlier independent one-group uneven CPU trace. Check membership against the original SSA and validate both owners with prefix_proof. msc/raw/coeff/panel/profile.csv.

Next — Compile and interpret these four modified programs, then time them with fresh unmodified and all-site controls.

### 2026-12-15 14:05:13 · msc · Cohort rejection sensitivity and deterministic regeneration
python3 msc/scripts/prefix_controls.py run checks. Re-evaluate the private matcher for each modified graph, compare every restored and transformed output to the prior files. msc/raw/coeff/guards and panel/checks.csv.

Next — Complete the host and strict counter controls for site placement, then measure other compatible inputs.

### 2026-12-15 14:06:27 · msc · Visited-only and dormant-only CPU controls
python3 msc/scripts/prefix_controls.py run host 1 then host 256. Generate matching libraries via run direct under air/scripts/py and run msc with the converter. See msc/raw/coeff/panel/{host1,host256,partition-*}.log.

Next — Finish the strict placement test and paired comparisons. Attempt transfer starting with six sibling hashes using the established early view profiles.

### 2026-12-15 14:06:58 · msc · Placement controls, strict pilot
python3 msc/scripts/prefix_placement.py gpu 1. Reuse the existing eight-library typed host for each route and verify three output surfaces and exact archive hashes. See msc/raw/coeff/placement.

Next — Run the strict 256-group timing matrix with opposite orders. Compare the four pair estimates per full edit and quantify the cost of dormant site selection.

### 2026-12-15 14:08:23 · msc · Position control exposed a noisy timing interval
python3 msc/scripts/prefix_placement.py gpu 256 then python3 msc/scripts/prefix_placement.py run results. msc/raw/coeff/{placement,panel/placement-*}.

Next — Run short adjacent controls with existing four-way archive replay on the two questioned inputs. Keep both intervals. Exercise independent sibling programs.

### 2026-12-15 14:09:30 · msc · Adjacent ABAB controls distinguish noise from repeated trend
python3 msc/scripts/prefix_adjacent.py gpu. Reuse stock and joint twice with the four-way typed host, then stock/joint/visited/dormant. 11 timed trials per slot. msc/raw/coeff/{adjacent,panel/adjacent.csv}.

Next — Audit the checkpoint, commit the private specialization, then run a sibling transfer test with complete CPU checks.

### 2026-12-15 14:10:56 · msc · Prefix milestone and audit before sibling work
bash msc/scripts/prefix_audit.sh. See msc/raw/coeff/audit.log, PREFIX.md, REPRODUCE.md. Audit reads saved raw products and updates derived check7 tables only.

Next — Test 20 additional eligible Resolve programs using sibling_cpu and nested fixture adapters. Check actual selector visits, outputs, mask partitions and ABI on CPU before any GPU execution. Keep originals as fallback.

### 2026-12-15 14:12:09 · msc · First sibling path census and a trace limitation
python3 msc/scripts/prefix_transfer.py run lit-uneven late-uneven early-uneven. Reuse the stock sibling hosts and coefficient inputs. See msc/raw/coeff/transfer/probe-*.csv and probe.log.

Next — Build all edited host programs. Instrument independent per-site records without changing interpreter operations. Check each traversal and both outputs, then run GPU trials only on admitted inputs.

### 2026-12-15 14:12:37 · msc · Edited sibling host bytecode
python3 msc/scripts/prefix_transfer.py run build. Reuse the original sibling opcode assembler for every edited graph and compare its slot set with its own parent. See msc/raw/coeff/transfer/{ops.csv,build.log}.

Next — Record mask histories by site and compare successful earlier walks byte for byte. Re-evaluate all 18 failures without removing any checks.

### 2026-12-15 14:13:31 · msc · Independent traces recover two-mask sibling cases
python3 msc/scripts/prefix_observe.py run build lit-uneven late-uneven early-uneven. Clone the original walk source and split probes and taken bits by mask site. Preserve the same per-site monotonicity and range checks. See msc/raw/coeff/transfer/split-*.csv.

Next — Check the edited programs with equivalent trace coverage, map all unaffected hits and derive expected original and tail iteration counts for each. Compare entire CPU outputs before hardware trials.

### 2026-12-15 14:15:15 · msc · Exact visit and memory model on 60 sibling cases
python3 msc/scripts/prefix_admit.py run 1 lit-uneven early-uneven late-uneven. Check every unchanged basic block and each entry, self-edge, bypass, tail and exit. Model mask positions, late partitions, addresses, handles, width, mip, output ownership and dynamic slot 73 accesses. msc/raw/coeff/transfer/host-*-1.csv.

Next — Launch the 256-group lit panel. Prepare strict four-way stock and edited device comparisons using unmodified sibling hosts and the saved archives.

### 2026-12-15 14:16:22 · msc · Strict device checks on all 20 sibling hashes
python3 msc/scripts/prefix_device.py run check lit-uneven early-uneven late-uneven. Reuse nested_replay.submit and the sibling six- and eight-static-sampler hosts. Exact product and strict archive checks use the actual recorded 32×1×1 libraries. See msc/raw/coeff/transfer/device-*-check.csv.

Next — Complete lit 256-group dual host runs. Measure both orders with counter timestamps. Split by reachability and predicted read savings.

### 2026-12-15 14:16:31 · msc · Full lit host panel complete
python3 msc/scripts/prefix_admit.py run 256 lit-uneven. Each member supplies original and transformed bytecode plus the three complete CPU outputs. See msc/raw/coeff/transfer/{host-lit-uneven-256.csv,lit256.log}.

Next — Run paired stage times. Compare two-hit programs avoiding no raw calls with the five programs avoiding calls. Contrast with dormant-only controls.

### 2026-12-15 14:17:17 · msc · Transfer timing on other intact programs
python3 msc/scripts/prefix_device.py run time lit-uneven and python3 msc/scripts/prefix_effects.py run lit-uneven. Reuse the prior four-library stage-counter runs with 11 paired samples per order. msc/raw/coeff/transfer/{summary,effects,paired}-lit-uneven.csv.

Next — Check count sensitivity with the same 20 programs including short, exact prefix and disabled counts. Isolate early and late sites with alternate paths. Keep the noisy direct reverse-order outlier.

### 2026-12-15 14:17:34 · msc · Boundary inputs for sibling reliability
python3 msc/scripts/prefix_admit.py run 1 lit-two lit-eight lit-off. Hold packed directions and image parameters fixed and alter the count or activation. msc/raw/coeff/transfer/{count-pilot.log,host-lit-*-1.csv}.

Next — Run strict GPU pilots and large CPU checks of the three count controls plus the early and late uneven fixtures. Hold device timing until the host work is done.

### 2026-12-15 14:18:20 · msc · Count pilots dispatch on all sibling archives
python3 msc/scripts/prefix_device.py run check lit-two lit-eight lit-off. See msc/raw/coeff/transfer/device-lit-*-check.csv.

Next — Time the large cases once both CPU batches complete. Investigate the untouched middle chain region by locating the first reached predecessor in ad87.

### 2026-12-15 14:19:24 · msc · A middle switch alone is insufficient
python3 msc/scripts/prefix_middle.py run census positive. Walk backward to the nearest reached predecessors for currently unvisited chains. In ad87 inspect v49587 and set the load of buffer 65 byte 1788 to 1.0 in the lit-uneven host input. See msc/raw/coeff/transfer/middle.

Next — Trace the actual coordinates on all participating lanes. Test bounds and one legal mask using the same checked interpreter. No dispatch for these probes.

### 2026-12-15 14:19:33 · msc · Single-site large CPU controls
python3 msc/scripts/prefix_admit.py run 256 early-uneven late-uneven. msc/raw/coeff/transfer/{single256.log,host-early-uneven-256.csv,host-late-uneven-256.csv}.

Next — After the independent count task completes, time all five remaining panels. Record intermediate mask addresses in a one-group trace in the meantime.

### 2026-12-15 14:20:18 · msc · Typed view versus ordinary texture read
python3 msc/scripts/prefix_coords.py run build positive, first image-only instrumentation. Host calls and outputs match the prior ad87 probe, but the trace is empty despite 80 logged reads to slot 89.

Next — Instrument the checked buffer path and compare the unmodified outputs. Trace the conditions and select one safe record in the correct view.

### 2026-12-15 14:20:43 · msc · Two independent reads see identical zero cells
python3 msc/scripts/prefix_coords.py run build positive with typed-view instrumentation. Recheck block counts and all three surfaces. See msc/raw/coeff/transfer/middle/ad87-positive-view.csv.

Next — Add a single known record bit at those four observed elements. Check branch gates and resource access interpretation on the original host.

### 2026-12-15 14:21:00 · msc · Paired activation causes a resource refusal
python3 msc/scripts/prefix_middle.py run mask lower. Supply bit 8 in the four observed cells, with and without the positive slot 65 value. msc/raw/coeff/transfer/mask.log.

Next — Trace v52126, actual slot and route. Prefer an input with the existing binding shape. Gate further execution on a supported ABI.

### 2026-12-15 14:21:00 · msc · All three count controls pass the large host
python3 msc/scripts/prefix_admit.py run 256 lit-two lit-eight lit-off. See msc/raw/coeff/transfer/count256.log and host-lit-*-256.csv.

Next — Time five outstanding sibling panels with exact archives before pursuing the unsupported middle binding.

### 2026-12-15 14:22:17 · msc · Reached b823, unsupported binding traced to a record
python3 msc/scripts/prefix_middle.py run layer. Reproduce traces with prefix_coords.tap on ad87 mask v51640..52126 and v51626..51646. Slot 16 word 1 was 0. Supplying slot 119 matches the array texture kind only.

Next — Set the existing 511 sentinel in the synthetic record. Require no descriptor issues and no nonfinite values before further investigation. Keep these failed controls.

### 2026-12-15 14:22:44 · msc · Synthetic sentinel reaches a formerly unexercised loop
python3 msc/scripts/prefix_middle.py run sentinel bit15 triple. Preserve the original record flags while setting the 9-bit field to 511. Exercise bits 8, 15 and 13–15. See msc/raw/coeff/transfer/sentinel.log.

Next — Trace the record classification and force a numerically observable result if feasible. Confirm the two alternate branch gates in the original program.

### 2026-12-15 14:22:52 · msc · Short counts, prefix boundary and isolated paths
python3 msc/scripts/prefix_device.py run time lit-off lit-two lit-eight early-uneven late-uneven, then the same list to prefix_effects.py run. See msc/raw/coeff/transfer/{effects-extra,time-extra}.log and summary-*.csv.

Next — Match each program against its own disabled shift. Audit every control and timing. Preserve separate negative findings for the dormant branch.

### 2026-12-15 14:23:53 · msc · Per-program disabled normalization and numerical caveat
python3 msc/scripts/prefix_adjust.py run. Compare each active ratio with its own binary pair and order on lit-off, then aggregate across programs. msc/raw/coeff/transfer/{adjusted,control,outputs}.csv.

Next — Trace per-lane merge phi bits at the executed sites and vary a coefficient row at fixed count. Distinguish internal witnesses from final output changes. Continue the middle path no-shadow tests.

### 2026-12-15 14:24:41 · msc · Row perturbation changes subsequent mask topology
python3 msc/scripts/prefix_admit.py run 1 lit-uniform lit-once lit-nine lit-other. msc/raw/coeff/transfer/rows.log. No device work on an unmet mask forecast.

Next — Map the original partition for the two ninth-count controls, distinguish by source structure, and retain the per-lane bit and width check.

### 2026-12-15 14:25:01 · msc · Conditional test expectation confirmed by original traces
Run prefix_observe.split on all original lit-nine and lit-other inputs, then python3 msc/scripts/prefix_admit.py run 1 lit-nine lit-other. See msc/raw/coeff/transfer/tail-rows.log.

Next — Check loaded PSOs on the four new inputs, then record every executed outgoing coefficient value on both host graphs.

### 2026-12-15 14:25:59 · msc · Row and fallback cases on both GPU routes
python3 msc/scripts/prefix_device.py run check lit-uniform lit-once lit-nine lit-other. msc/raw/coeff/transfer/row-check.log and four device-*-check.csv files.

Next — Resolve a host instrumentation assertion when filtering merge phi uses. Check masking by prior block ID and join identity rather than final hashes alone.

### 2026-12-15 14:26:35 · msc · Per-lane outgoing values without downstream ambiguity
python3 msc/scripts/prefix_phi.py run build measure. Observe the original exit predecessor and consuming phi ID in both interpreters. Require nonzero filter entries because ID 0 is real. First failed log outgoing.log and corrected outgoing-edges.log preserved. msc/raw/coeff/transfer/outgoing/{filters,values,witness}.csv.

Next — Audit the sibling matrix, document the results and commit. Pursue the remaining middle paths with host checks and targeted traces.

### 2026-12-15 14:27:37 · msc · Complete sibling panel audit
bash msc/scripts/prefix_transfer_audit.sh. Complete saved samples and interpreted-output check at msc/raw/coeff/transfer/audit.log. Includes all 20 programs on ten one-group and six timed inputs.

Next — Document results, commands, ABI limits and the separate exploratory middle branch.

### 2026-12-15 14:27:37 · msc · A second middle subpath is reachable
python3 msc/scripts/prefix_middle.py run different class inside. Inspect the original class in ad87 via prefix_coords.tap on sentinel at the ranges 4979, 10959–10962, 49655–49656 and 50656–50678. See msc/raw/coeff/transfer/class.log.

Next — Trace b790–795 and construct a valid synthetic indirect table for the third arm. Keep exposure distinct from a numerical witness.

### 2026-12-15 14:28:48 · msc · Transfer report and checkpoint before middle-domain work
See PREFIX-PANEL.md, REPRODUCE.md and msc/raw/coeff/transfer. The sibling audit passed. Separate host experiments prefix_middle.py and prefix_coords.py currently stop after the class and different probes.

Next — Continue b790–795 on the third middle case. Save the ABI rejection probes, synthetic field choices, executable controls and any new device checks separately.

### 2026-12-15 14:29:47 · msc · All three middle branches can be reached
python3 msc/scripts/prefix_middle.py run visibility visibility0 visibility1. Enter the nonmatching class path, select an allowed indirect record at slot 16 word zero, set bit 7 and the upper byte of slot 73 word 24. The zero row variants alter one actual coefficient. msc/raw/coeff/transfer/visibility.log.

Next — Attempt transfer to the 15 programs sharing these paths. Freeze the slot and mask inputs, prove exact block deltas and independently observe outgoing state on the edited and unmodified host.

### 2026-12-15 14:30:26 · msc · Middle activation transfers across sampler layouts
python3 msc/scripts/prefix_domain.py run special-0 index-0 match-0. Reuse four actual typed-view cells, one synthetic record, original class input and no-shadow or zero-result branches on every matching program. msc/raw/coeff/transfer/domain/basics.log.

Next — Use record seven to exercise count 24 and the bounded tail. Check outgoing phi values and strict host invariants on both graphs before GPU dispatch.

### 2026-12-15 14:30:54 · msc · All remaining sibling tails execute on the original interpreter
python3 msc/scripts/prefix_domain.py run special-7 index-7 match-7. Change the visited record to seven where the supplied count is 24. msc/raw/coeff/transfer/domain/tail.log.

Next — Check both interpreters, trace the exact incoming edge, counts, typed masks, ranges and read changes. Consider an experimental output observer to compare internal GPU values directly.

### 2026-12-15 14:32:04 · msc · All 71 sibling lookups have host execution evidence
python3 msc/scripts/prefix_paths.py run host. Verify 80 typed addresses, forecast all per-site counts and compare outgoing lane values for each domain. See msc/raw/coeff/transfer/domain/host*.csv and outgoing/.

Next — Run one-group strict checks on all middle cases. Examine the feasibility of routing the loop result into an existing typed output for a stronger on-device witness.

### 2026-12-15 14:33:11 · msc · Strict intact middle-domain replay
python3 msc/scripts/prefix_paths.py run gpu. Reuse nested four-way compatibility host with previously admitted assets. See msc/raw/coeff/transfer/domain/device-*.csv.

Next — Add a reversible live-SSA diagnostic substituting only the word stored at a known output. Compare intermediate values against the separately recorded per-lane sequence. Do not time the diagnostic.

### 2026-12-15 14:34:45 · msc · Standalone diagnostic compiler builds
python3 msc/scripts/prefix_watch.py run builds the second private compiler from the verified prefix copy. msc/src/prefix_watch.inc threads a per-lane result through actual reached predecessors. It substitutes only the four data operands of an explicit integer buffer store. msc/raw/coeff/transfer/watch/build.log.

Next — Emit two graphs for ad87, prove store geometry, compare all CPU outputs with the independent event stream, then try strict GPU reload.

### 2026-12-15 14:35:28 · msc · Live SSA diagnostic emits both intact graph variants
python3 msc/scripts/prefix_wemit.py run emit word ad87. Select the sole integer store reached by all lanes whose runtime handle is 290. Inspect every store in exported SSA and compile the two actual host bytecodes. See msc/raw/coeff/transfer/watch.

Next — Validate expected active-lane values against both CPU observer graphs. Generate both backends and verify strict archive reload.

### 2026-12-15 14:36:35 · msc · The diagnostic matches the independent host stream
python3 msc/scripts/prefix_wemit.py run emit word ad87 followed by direct under air/scripts/py, msc and archive. python3 msc/scripts/prefix_wcpu.py run word ad87. See msc/raw/coeff/transfer/watch.

Next — Replay these four PSOs. If exact, extend to the 15 programs and test a per-lane rolling checksum across all matched exits.

### 2026-12-15 14:37:15 · msc · Exact internal word readout on M5 Pro
python3 msc/scripts/prefix_wdevice.py run word ad87. Reuse strict four-library host, replacing only synthetic output 290 data. See msc/raw/coeff/transfer/watch/first-gpu.log and per-case device buffers.

Next — Expand exact readout to all 15 sibling programs. Validate the independent sequence checksum on both host and GPU.

### 2026-12-15 14:37:25 · msc · Sequence observation host pilot
python3 msc/scripts/prefix_wemit.py run emit fold 8c99 and python3 msc/scripts/prefix_wcpu.py run fold 8c99. Compare sequential incoming values including the site number, multiplication modulo 2^32 and XOR against the independent stock phi log.

Next — Expand both types of diagnostic, preserve controls, then compile both library routes.

### 2026-12-15 14:38:01 · msc · Expanded single-word diagnostics on host
python3 msc/scripts/prefix_wemit.py run emit word and python3 msc/scripts/prefix_wcpu.py run word. See msc/raw/coeff/transfer/watch/word-{build,cpu}.log and per-hash manifests.

Next — Convert and archive all exact observers. Check each output against actual untouched-graph observations and compare stage digests.

### 2026-12-15 14:38:20 · msc · Complete sequence control on host
python3 msc/scripts/prefix_wemit.py run emit fold and python3 msc/scripts/prefix_wcpu.py run fold. The stock event stream is traced separately before either diagnostic graph is evaluated.

Next — Finish converting and archiving all 140 diagnostic libraries, then run strict replay without timings.

### 2026-12-15 14:39:26 · msc · Observer conversions and branch failure controls
Both prefix_wemit.py run direct and run msc for word and fold produced 140 diagnostic libraries. python3 msc/scripts/prefix_checks.py run probes words preserves the negative status codes and cross-checks the intact final arrays. See msc/raw/coeff/transfer/{middle/outcomes,domain/complete}.csv.

Next — Complete strict archive and GPU checks on both panels. Retain the zero-only limitation and diagnostics as a separate result from the timed code.

### 2026-12-15 14:40:39 · msc · Late multiplier alternative preserves the lookup
python3 msc/scripts/prefix_domain.py run scale-0 scale-7. Source trace at ad87 b809 uses the high bits of raw record byte 16 as a half multiplier after v51131. Set the packed multiplier to zero with the original row inputs, leaving the shadow index valid.

Next — Compare both hosts and emit actual GPU observer words for these two alternative inputs. Keep the previous all-zero comparison.

### 2026-12-15 14:40:47 · msc · M5 Pro exact diagnostic panel passes the original six branch fixtures
python3 msc/scripts/prefix_wemit.py run archive word and python3 msc/scripts/prefix_wdevice.py run word. See msc/raw/coeff/transfer/watch/word-{archive,device}.log and strict result files.

Next — Build and test the independent checksum archive set. Add two alternative fixtures without changing the PSOs for the index case.

### 2026-12-15 14:41:04 · msc · Index arm has two nonzero reference words
python3 msc/scripts/prefix_paths.py run host scale-0 scale-7. msc/raw/coeff/transfer/domain/scale-host.log and host-scale-*.csv.

Next — Use the same intact and diagnostic libraries for device readbacks on both new fixtures. Extend the observer controls and audit.

### 2026-12-15 14:41:46 · msc · Thirty more intact middle inputs
python3 msc/scripts/prefix_paths.py run gpu scale-0 scale-7. python3 msc/scripts/prefix_checks.py run words. The same word PSOs use the two added sensitivity fixtures through prefix_wcpu.py run word. See msc/raw/coeff/transfer/domain/{scale-device.log,complete.csv}.

Next — Check the device observer on the nonzero cases, then verify checksums for all earlier and later visits. Audit each evidence level.

### 2026-12-15 14:42:31 · msc · Zero-only confound removed on the M5 Pro
python3 msc/scripts/prefix_wdevice.py run word after including scale-0 and scale-7. Reused existing controls and added 120 results. See msc/raw/coeff/transfer/watch/word-more.log and per-program data.

Next — Finish the existing fold archive batch and verify all checksum outputs. Consider using one dispatch group per event ordinal to read individual early and late values without collisions.

### 2026-12-15 14:44:20 · msc · Raw observer audit and ordinal readout compiler
python3 msc/scripts/prefix_wverify.py run word rechecks saved device bytes at every position. python3 msc/scripts/prefix_sequence.py run build and run emit 8c99 construct a third private compiler with two carried fields, count and payload. See msc/raw/coeff/transfer/{watch/checked-word.csv,sequence/build.log}.

Next — Compare eight group traces to the single-group baseline and select exit j in group j. Complete pending fold archive and GPU work before final audit.

### 2026-12-15 14:45:32 · msc · Device checksum transfer and repeated-group pilot
python3 msc/scripts/prefix_wemit.py run archive fold then prefix_wdevice.py run fold and prefix_wverify.py run fold. python3 msc/scripts/prefix_ordinals.py run 8c99. msc/raw/coeff/transfer/{watch/checked-fold.csv,sequence/}.

Next — Repeat host validation across the 16 active programs. Dispatch original and changed ordinal builds with the same eight-group ABI and compare every word.

### 2026-12-15 14:48:18 · msc · Ordinal diagnostic replicated all 10080 host values
python3 msc/scripts/prefix_sequence.py run emit then python3 msc/scripts/prefix_ordinals.py run. Compile via air/scripts/py msc/scripts/prefix_sequence.py run direct and python3 msc/scripts/prefix_sequence.py run msc with Metal toolchain. msc/raw/coeff/transfer/sequence/

Next — Run archive on ordinal builds and strict direct eight-group checks using existing typed host without timing.

### 2026-12-15 14:49:34 · msc · Ordinal observer passes the two-site device pilot
python3 msc/scripts/prefix_odevice.py run 8c99 uses eight identical host-verified input groups to select each ordinal in group order. msc/raw/coeff/transfer/sequence/first.log.

Next — After the remaining direct archives complete, run the full observer series and read back all archived outputs in the exit audit.

### 2026-12-15 14:50:19 · msc · Completed the diagnostic archive matrix
python3 msc/scripts/prefix_sequence.py run archive using the M5 Pro PSO writer. msc/raw/coeff/transfer/sequence/archive.log and watch/{msc,direct}-arch.csv

Next — Finish readbacks currently in progress and validate from preserved files.

### 2026-12-15 14:50:27 · msc · Exact GPU words at 71 sibling sites
python3 msc/scripts/prefix_odevice.py run. Every ordinal checked against the independent intact CPU stream and both other output slots. msc/raw/coeff/transfer/sequence/{device.log,checked-ordinal.csv}.

Next — Recheck all files with prefix_exit_audit.sh and document isolation limits.

### 2026-12-15 14:51:48 · msc · Exit checks complete before returning to AGX
bash msc/scripts/prefix_exit_audit.sh checked prior host failures, device traces, archives and all reference files. See EXIT-VALUES.md and msc/raw/coeff/transfer/exit-audit.log.

Next — Return to AGX. The uint recognizer in PRESSURE.md missed all 14 ushort pressure controls. Determine whether packed live values leave identifiable private traffic before choosing any practical narrowing experiment.

### 2026-12-15 14:53:21 · agx · Narrow private-array calibration
python3 agx/scripts/subword.py run half byte. Reused private.access and the strict extraction host with 1024 elements. agx/raw/meta/subword/{probes.log,half.csv,byte.csv} and per-key artifacts under agx/{raw,artifacts}/meta.

Next — Inspect byte index boundaries, freeze address predictions before fresh controls, substitute only isolated compiler-emitted windows. Compare automatic spills separately.

### 2026-12-15 14:53:59 · agx · Frozen narrow displacement predictions
python3 agx/scripts/subword_fields.py freeze. agx/raw/meta/subword/forecast.csv includes 206 future complete-body hashes with boundaries 254–259, before compilation.

Next — Compare every held body, require matching metadata for donor replacements and test the address field on each live value.

### 2026-12-15 14:54:41 · agx · Every held-out array body matched the prediction
python3 agx/scripts/subword.py run held then python3 agx/scripts/subword_fields.py audit. agx/raw/meta/subword/held.log and held.csv.

Next — Verify address effects with isolated donor changes. Check short encodings on separate automatic spills.

### 2026-12-15 14:55:36 · agx · Isolated narrow field substitutions reach real execution
python3 agx/scripts/subword_swap.py run. Changed exactly one four- or eight-byte donor window, requiring equal prefix, metadata and no relocations. Original function in fresh strict runner. agx/raw/meta/subword/swaps.csv.

Next — Decode the short form independently and try paired read/write permutations in the automatic spill family.

### 2026-12-15 14:57:31 · agx · Short and long calibration pairs all live slots
python3 agx/scripts/subword_live.py run. Align spill reads with each of the repeated hash multiplies in 7 pressure controls. agx/raw/meta/subword/live-train.csv.

Next — Swap only equal-context windows between distinct initialized slots and compare CPU permutations and cancellation.

### 2026-12-15 14:58:11 · agx · Half-slot paired substitution pilot completed
python3 agx/scripts/subword_pairs.py run pilot at 320 inputs. Exchange equal-context write or read fields, then both, in four pairs of initialized slots. agx/raw/meta/subword/pilot-pairs.csv.

Next — Validate against fourteen prior misses and new pressure levels. Find compiler-emitted compact read contexts for a separate execution test.

### 2026-12-15 14:59:01 · agx · Recorded four misses from the first live transfer
python3 agx/scripts/subword_check.py run prior. agx/raw/meta/subword/first-prior.csv. Inspect the unpaired slots against the local hash recurrence.

Next — Predict read suffix from b5 low bits. Test fresh sizes covering the 128-slot threshold and qualify exact context swaps.

### 2026-12-15 14:59:21 · agx · Extended pressure series from 236 to 512 inputs
python3 agx/scripts/subword_check.py run fresh. agx/raw/meta/subword/{fresh.csv,first-fresh.csv,fresh.log}. First model fixed before the 45 new compiles.

Next — Clear all slot bits before testing the suffix. Record a second independent validation batch, then isolate short read effects.

### 2026-12-15 14:59:58 · agx · Fixed 16-bit contexts for independent validation
python3 agx/scripts/subword_template.py run. Clear address positions first. Bit 49 carries slot bit 8. The neighboring suffix follows a three-bit permutation. agx/raw/meta/subword/{contexts.csv,second-prior.csv,second-fresh.csv}.

Next — Try held lengths and a second width source. Validate the compact read with donor lookup across different pressure levels.

### 2026-12-15 15:01:32 · agx · High-half pressure contradicts the predicted representation
python3 agx/scripts/subword_hold.py freeze then run low high short. 106 new inputs with full host and guard checks. agx/raw/meta/subword/{predictions.csv,hold.log,exact-*.csv,broad-*.csv}.

Next — Complete the compact donor replay. Test the uint detector on every upper-half shader and inspect embedded AIR for deferred shifts before designing a matched timed control.

### 2026-12-15 15:01:54 · agx · Compact reads supply the predicted live values
python3 agx/scripts/subword_cross.py run pilot. agx/raw/meta/subword/cross-pilot.csv. Exchange six pairs of initialized slots between a 4-byte early load and an 8-byte late one. Retain all other bytes by requiring the desired field in the same compiler-emitted context of another control.

Next — Extend address-bit coverage and inspect the large high-half counterexample.

### 2026-12-15 15:03:02 · agx · Cross-width slot field sweep verified
python3 agx/scripts/subword_span.py plan then run, agx/raw/meta/subword/{coverage.csv,span.log,cross-extended.csv}. Greedy selection from existing donor encodings, covering different read and write contexts.

Next — Extend the AIR and width attribution to all independent controls. Scan retained objects using the exact patterns and check negative controls before any transfer claim.

### 2026-12-15 15:03:55 · agx · Different late representations for two proven 16-bit expressions
python3 agx/scripts/subword_ir.py run with Apple PATH. Verify every volatile load address, mask, shift, barrier and reverse chain in 106 exact archived IR slices. agx/raw/meta/subword/holding.csv.

Next — Test upper-half operand mapping on the device, audit exact-context matches in the retained programs, and time equivalent lowerings.

### 2026-12-15 15:04:28 · agx · Confirmed upper-half operand permutation at 248 and 320 values
python3 agx/scripts/subword_upper.py run pilot. Require two known uint contexts with unique paired addresses and untouched metadata. agx/raw/meta/subword/upper-pilot.csv.

Next — Run the other 26 cases and screen retained main bodies for the distinct narrow pattern set.

### 2026-12-15 15:04:58 · agx · Upper-half width evidence across all 28 live sets
python3 agx/scripts/subword_upper.py run rest. agx/raw/meta/subword/upper-rest.csv and upper-pilot.csv. The two logs cover each size exactly once.

Next — Run the exact-context test on the earlier synthetic controls and originals. Measure whether these shifts actually occur in the retained AIR.

### 2026-12-15 15:05:48 · agx · Reject single narrow hits on retained objects
python3 agx/scripts/subword_scan.py run check controls originals retained. agx/raw/meta/subword/transfer-*.csv and transfer.log. Scanned 1735 controls, 262 original objects and frozen set of 4703 objects.

Next — Audit and document the narrow fields and transfer failure. Check real IR use of upper-half operations and matched controls on M5 before considering any generalization.

### 2026-12-15 15:06:50 · agx · Audit of narrow execution and failure cases passed
bash agx/scripts/subword_audit.sh with Apple Metal tools on PATH. agx/raw/meta/subword/audit.log, SUBWORD.md.

Next — Preserve the milestone. Move to matched AIR and execution tests for the upper-half width effect, then quantify actual WinMac applicability.

### 2026-12-15 15:07:31 · agx · Checkpoint before testing equivalent upper-half expressions in AIR
The native milestone is in SUBWORD.md with bash agx/scripts/subword_audit.sh. All previous known cases pass the new audits. The isolated narrow detector has no validated real shader matches.

Next — Use air/scripts and the ordered pressure timer in a private harness. Start with archiving 320-value AIR variants. Treat all immutable and volatile reads separately.

### 2026-12-15 15:09:11 · air · Runtime Metal archive has four trailing sections
python3 air/scripts/upper_air.py run 320. air/raw/upper/build.log. Unwrapped archive AIR and used the previous simple verify writer as a first probe.

Next — Reuse the older ballot.py four-section writer locally. Verify offsets and hashes before dispatch.

### 2026-12-15 15:09:36 · air · Built the first 23 upper-half comparison libraries
python3 air/scripts/upper_air.py run 320. Reused ballot.flat, all four trailing tables and the earlier compiler-tool wrapper. air/raw/upper/second.log and {vol,plain,free}-320-build.csv.

Next — Dispatch and strict-reload the 23 builds. Compare frame sizes, native equality and whole CPU output.

### 2026-12-15 15:10:34 · air · Vector extraction matches a narrower read on immutable data
python3 air/scripts/upper_device.py run 320. archive write and fresh strict reload against the same CPU model. air/raw/upper/{device.log,vol-320-device.csv,plain-320-device.csv,free-320-device.csv}.

Next — Use ordered stage samples on the same input. Compare shift and extract in both positions. Include repeated identical mains in different library forms as controls.

### 2026-12-15 15:11:06 · air · Extended high-half parents to smaller live sets
python3 air/scripts/upper_parents.py run. Reuse the same Metal generator for 32 through 192 values. air/raw/upper/parents.csv.

Next — Lower and recheck all variants on those seven and five additional larger sizes. Run the original 320 comparison first in both timing orders.

### 2026-12-15 15:11:48 · air · Timing pilot and extended library sweep
python3 air/scripts/upper_air.py run 32 64 96 124 128 144 192 224 248 256 416 512. python3 air/scripts/upper_time.py run 512 320. air/raw/upper/{extended-build.log,timer320.log,*-320-512-*-times.csv}.

Next — Complete all strict device checks. Compare ordered samples by throughput and collect a separate batch with repeated dispatches to reduce sensitivity to idle time.

### 2026-12-15 15:13:01 · air · 299 libraries and 131072-lane matched pilot
python3 air/scripts/upper_device.py run 32 64 96 124 128 144 192 224 248 256 416 512 then python3 air/scripts/upper_large.py run 2048 vol,plain,free 320. air/raw/upper/{series.log,large320.log}.

Next — Compare both copies of each native main at all lengths, keeping the repeated-code placebo and individual orders explicit.

### 2026-12-15 15:13:43 · air · Strong size dependence in the first timing series
python3 air/scripts/upper_large.py run 2048 vol,plain,free 32 512 64 416 96 256 124 248 128 224 144 192. Include the prior 320 pilot. air/raw/upper/large.log. Evaluate the median per-rotation geometric mean ratio of the two vector vs two shift copies.

Next — Repeat with 1536 groups in a different size order. Preserve all large/small results. Analyze the actual translated IR for sole upper-half uses and measure a relevant shape if available.

### 2026-12-15 15:14:43 · air · Second grid supports a conditional width benefit
python3 air/scripts/upper_large.py run 1536 free,plain 248 96 128 192 416 64 320 224 144 124 512 256 32 then python3 air/scripts/upper_results.py run. air/raw/upper/{repeat.log,structure.csv,effects.csv,effects-grouped.csv}.

Next — Quantify actual device-load uses on both RT AIR routes and the lighting replays, especially low/high reuse and local live ranges. No automatic transformation without equivalent results.

### 2026-12-15 15:16:20 · air · Real upper-half exposure is much lower
python3 air/scripts/upper_census.py run. air/raw/upper/{census.csv,sites.csv,census-fixed.log}. Corrected a diagnostic assertion that incorrectly removed phi values defined in predecessor blocks, see census.log.

Next — Measure a bounded AIR spelling change on the largest and replayable programs. Require unedited reserialization, compare native evidence, replay only materially different paths before recommending any expansion.

### 2026-12-15 15:17:24 · air · Direct typed AIR fails the Apple verifier
python3 air/scripts/upper_transfer.py run. air/raw/upper/intact-build.log. Selected HairOnly, Gather 776d, Resolve 9a6e, 2302 and d432. Four variants on original heaps. Use controls unchanged, single-use, split and all matching loads.

Next — Retain the original direct LLVM writer for both reserialization and edits. Check original and reserialized native identity on both paths.

### 2026-12-15 15:18:10 · air · Bounded intact panel built with native writers
python3 air/scripts/upper_transfer.py run. The system Python with llvmlite lacks math.exp2 in an unrelated scanner import. Run just the direct writer under air/scripts/py via upper_writer.py. air/raw/upper/intact-build2.log.

Next — Archive all 32 in isolated files, compare body hashes, frame and allocation fields and identify live pilot choices.

### 2026-12-15 15:19:31 · air · Original native matches for all nine unmodified controls
python3 air/scripts/upper_native.py run using msc/artifacts/archive-panel and the original required group size. air/raw/upper/intact/native.csv.

Next — Use the existing replay harness on HairOnly, stock, sole and all. Use earlier typed fixtures for matched Resolve executions. Do not infer speed from changed native bytes.

### 2026-12-15 15:20:44 · air · First HairOnly transfer complete and upper audit clean
bash air/scripts/upper_audit.sh and python3 air/scripts/upper_hair.py run sole-0. Reused replay/scripts/run.py on six PR68/71 cases. air/raw/upper/{audit.log,intact/hair-sole-0.csv}.

Next — Run alternate order and all-uses tag. Prepare four-library intact Resolve panel on the earlier proven configurations.

### 2026-12-15 15:22:05 · air · Matched all 24 HairOnly images in both orders
python3 air/scripts/upper_hair.py run sole-1 all-0 all-1. air/raw/upper/intact/hair-*.csv, six fixtures times two variants in both orders, 160 samples per arm.

Next — Run the existing typed four-library host on two proven Resolve programs. D432 lacks this ABI fixture.

### 2026-12-15 15:22:27 · air · Intact Resolve 9a6e replays agree
python3 air/scripts/upper_resolve.py run pilot. Same earlier proof of the uneven control. Four strict archives per route, one and 256 groups, rotating order. air/raw/upper/resolve-pilot.log.

Next — Run the remaining five 9a6e and five 2302 scenarios. Include dormant and active paths. Keep the per-order observations.

### 2026-12-15 15:23:26 · air · Resolve transfer remains small and frontend-dependent
python3 air/scripts/upper_resolve.py run rest. air/raw/upper/{resolve-rest.log,intact/*-{msc,direct}/*effects.csv}. Eleven controls covering paths in 9a6e and 2302.

Next — Check 776d Gather on previously admitted full inputs, audit all saved files and report the limits. Independent prospective test of small MSC benefit against duplicate controls may be useful.

### 2026-12-15 15:24:29 · air · Gather 776d profile 3 exact vs retained GPU
python3 air/scripts/upper_gather.py run 3. Reuse prior CPU files and serial host on four same-ABI libraries. air/raw/upper/{gather-pilot.log,intact/gather-3.csv}.

Next — Run profiles 2, 4 and 5. For Resolve use original block visits to distinguish executed and dormant upper-half occurrences.

### 2026-12-15 15:25:19 · air · Four Gather profiles and 320 matched texture checks
python3 air/scripts/upper_gather.py run 2 4 5. Reuse intact CPU and GPU references with exact current host/data provenance. air/raw/upper/intact/gather-*.csv.

Next — Trace the executed WinMac shifts through direct SSA keys and existing CPU visits, then use duplicated native bodies as controls for the small Resolve effect.

### 2026-12-15 15:26:11 · air · Dynamic exposure from intact host graphs
python3 air/scripts/upper_reached.py run. Verify original LShr operation and constant 16 for each retained direct value, then join CPU blocks. air/raw/upper/intact/{reached.csv,by-occurrence.csv}.

Next — Pair existing compiler artifacts with duplicate slots and original library controls. Avoid extrapolating the uncalibrated small benefit.

### 2026-12-15 15:26:49 · air · Small Resolve gain survives a duplicated-library pilot
python3 air/scripts/upper_pair.py run pilot. Original MSC, all, copy, all in the existing four-slot driver, then reverse. air/raw/upper/pair-pilot.log.

Next — Extend to both compiler routes, both program hashes, an additional control apiece and sole/all. Compare pooled medians to the clone differences.

### 2026-12-15 15:27:39 · air · Duplicated-library Resolve validation complete
python3 air/scripts/upper_pair.py run rest then python3 air/scripts/upper_rollup.py run. air/raw/upper/intact/{resolve-summary.csv,double-summary.csv}.

Next — Complete the intact-file audit, document the selected-size caveat and synthetic controls, then start an independent backend investigation.

### 2026-12-15 15:28:35 · air · Intact upper-half audit passes
bash air/scripts/upper_intact_audit.sh, air/raw/upper/intact-audit.log. Companion synthetic audit in air/raw/upper/audit.log. UPPER.md records setup and crossover.

Next — Finish study notes and commands. Before switching, save the local milestone and prioritize direct LLVM writer compatibility blockers.

### 2026-12-15 15:29:25 · air · Upper-half milestone before direct LLVM work
All commands and limits are in UPPER.md and REPRODUCE.md. The synthetic and intact audits passed. air/raw/upper and air/artifacts/upper preserve all outputs.

Next — Switch to direct. Inspect the saved LLVM 23 build, earlier nested-pointer assertion and opaque texture mismatch. Test a reversible writer fix or legal input normalization and require device execution.

### 2026-12-15 15:33:30 · direct · Nested constant heap type cycle isolated
Recheck d817b702 branch, inspect the earlier llc stack (direct/raw/llvmstudy/stack.txt) and ValueEnumerator.cpp. Test a homogeneous address-space-2 leaf override. python3 direct/scripts/writer_build.py nested then direct/artifacts/llvmstudy/nested/llc -march=air -O2 -filetype=obj direct/artifacts/generic.ll -o direct/artifacts/llvmstudy/heap2.metallib. Host and hashes in direct/raw/llvmstudy/host.log.

Next — Execute automatic metadata with heap indirection, validate all words against CPU and compare strict archives. Then investigate typed textures.

### 2026-12-15 15:34:47 · direct · Two nested-heap layouts execute on M5 Pro
python3 direct/scripts/writer_heap.py then from direct/artifacts/llvmstudy run ./run {heap0,heap2,heap-dual0,heap-dual2,c,two,fork2}.metallib, saving ../../raw/llvmstudy/heap.{csv,log}. From research use agx/scripts/extract direct/artifacts/llvmstudy/*.archive and python3 direct/scripts/writer_results.py audit.

Next — Try recovering texture and sampler types from intrinsics, isolate remaining failures, exercise numerical PR58 fixtures.

### 2026-12-15 15:36:22 · direct · Nominal texture repair uncovers separate pointer-load mismatch
Run python3 direct/scripts/writer_build.py nominal. For mode stock and nominal use python3 direct/scripts/writer_case.py mat MODE replay/artifacts/current.metallib. Preserve raw and pre-write dumps below direct/{artifacts,raw}/llvmstudy/mat-*. An intrinsic operand rule restores Metal nominal texture types in the value map.

Next — Keep per-load pointer provenance in the writer only, then check both Apple parsing and strict PR58 output.

### 2026-12-15 15:37:01 · direct · LLVM 23 writer passes Apple verification on whole MSC MatMul
python3 direct/scripts/writer_build.py slots then python3 direct/scripts/writer_case.py mat slots replay/artifacts/current.metallib. Store a TypedPointerType key for the pointee of each handle slot, serialize via typeIdx and addType. See direct/artifacts/llvmstudy/mat-slots2/{pre,opaque,typed}.ll and direct/raw/llvmstudy/mat-slots2.log.

Next — Compare an isolated copy of current against output with the existing PR58 tool. Check byte comparison, numerical reports and both archived regions.

### 2026-12-15 15:38:03 · direct · Whole converter MatMul survives a second writer and PR58
Copy replay/artifacts/current.metallib as reference.metallib beside mat-slots2/output. Use replay/scripts/run.py with absolute label direct/raw/llvmstudy/mat-slots2 and both stems, 36 trials and ten fixtures (see manifest.json). agx/scripts/extract direct/artifacts/llvmstudy/mat-slots2/*.archive. Also use writer_case.py slots on A-hair, light-hair-0 and direct 9a6e and 776d.

Next — Disable implicit compile options in a control. Log unresolved pointers and inspect users before widening coverage. Recheck both output and archived code.

### 2026-12-15 15:39:08 · direct · Fast-math metadata ablation and handle-table boundaries
python3 direct/scripts/writer_build.py preserve then writer_case.py mat preserve replay/artifacts/current.metallib and the ten-fixture PR58 command from direct/raw/llvmstudy/mat-preserve2/manifest.json. Test four additional inputs with preserve and handles. Apple readback of both MatMul variants differs only in the three compile options and file ID.

Next — Check final typed GEP sources, inserted casts and slot descriptor types. Diagnose differences from the original MatMul by separating passes and bitcode emission.

### 2026-12-15 15:39:58 · direct · GEP repair verified on MSC lighting and directly emitted RT
python3 direct/scripts/writer_build.py targets. Repeat writer_case.py TAG targets PATH for mat, hair, hair-direct, resolve-direct and gather-direct. For each GEP use its actual result element in the writer and introduce a typed cast when the base disagrees with its source.

Next — Use existing PR lighting replay against MSC HairOnly. Check other retained shapes and inspect the typed v1 record failure.

### 2026-12-15 15:40:52 · direct · PR68 and PR71 verify reserialized HairOnly
Use 72 samples per lighting case as in direct/raw/llvmstudy/hair-targets2/manifest.json then agx/scripts/extract direct/artifacts/llvmstudy/hair-targets2/*.archive. Run writer_case.py resolve and gather targets with respective MSC libraries from rt/artifacts.

Next — Inspect call operands and type consistency. Use PR lighting reverse order and the retained Resolve and Gather runners to check whether differences are real.

### 2026-12-15 15:41:37 · direct · Integer atomic operand types unblock direct HairOnly
Inspect byte GEPs before air.atomic.global.*.i32 in hair-direct-targets2/pre.ll. python3 direct/scripts/writer_build.py formal then rerun all seven cases with writer_case.py. Reverse PR lighting order with 116 trials in hair-targets2-back.

Next — Use the same PR tool on the direct lighting pair, and isolated copies through both RT runners. Audit the compiled libraries and result hashes.

### 2026-12-15 15:42:18 · direct · Direct lighting also executes through LLVM 23
Copy replay/artifacts/light-hair-0.metallib beside hair-direct-formal2/output as reference. Run PR68/71 in input order using 80 samples and the saved manifest. Extract both archives. No STUDY_DIRECT setting for lighting since both use the native replay ABI.

Next — Apply the seven-case writer to the 131 existing RT pairs. Check both anchors in the existing strict dispatchers. Include separate main, prefix and whole-object controls.

### 2026-12-15 15:43:10 · direct · Typed writer pilot expands to sixteen libraries
python3 direct/scripts/writer_suite.py build run 8. Read original and direct pairs from rt/raw/series.csv in profile order and record tool, input hash, pre-write IR, output IR, verification and diagnostics. Original libraries stay read-only.

Next — Complete strict archive pilot and extend the compilation screen to the 131 retained pairs. Do not infer dispatch correctness from this count.

### 2026-12-15 15:43:46 · direct · Strict archive pilot on the first eight shader pairs
python3 direct/scripts/writer_suite.py native run 8. Reuse archive-panel for strict PSOs and agx/scripts/extract for the member and body. Compare against prior archives in direct/raw/llvmstudy/formal-native-8.csv.

Next — Run paired fixtures for 776d and 9a6e. Complete the family screen with the same helpers.

### 2026-12-15 15:44:32 · direct · 258 of 262 full RT libraries survive both readers
python3 direct/scripts/writer_suite.py build run 131. Saved all compiler dumps and hashes in direct/artifacts/llvmstudy and direct/raw/llvmstudy/formal-build-131.csv. Both MSC and the no-MSC route use independent existing inputs.

Next — Check replay and strict capture. Use per-declaration type identity to resolve the four exceptions rather than silently choosing a sibling.

### 2026-12-15 15:45:38 · direct · Four-way intact anchor pilots on Resolve and Gather
python3 direct/scripts/writer_rt.py run formal gather 2 (then 3 4 5) and resolve uneven (then off first eight other once). Reuse upper_gather, upper_resolve, whole_device and nested_replay under isolated new paths. Run both orders.

Next — Audit remaining profiles and code screens. Repair signature collisions by selecting an independent serialization key per overloaded declaration.

### 2026-12-15 15:45:59 · direct · Distinct declaration keys repair the four overloaded modules
python3 direct/scripts/writer_build.py abi then writer_case.py TAG abi for both 0ae6 and a732 stages, using rt/artifacts/series/HASH.metallib and direct/artifacts/rt/HASH-rt.metallib. The PTM side key disambiguates the bitcode function and call records for different nominal types without inserting typed pointers into LLVM IR.

Next — Run final writer across both routes and test identity on unaffected files. Compile direct generated text through the new writer with no legacy LLVM writer.

### 2026-12-15 15:46:39 · direct · Direct text bypasses both MSC and the old LLVM bitcode writer
python3 direct/scripts/writer_case.py source-NAME abi PATH for NAME mat, hair, resolve and gather. Use replay/artifacts/shapes/h0-ssaBR.ll, direct/artifacts/module/light-hair-0.ll, direct/artifacts/rt/9a6eb0b35e956927-rt.ll and direct/artifacts/rt/776d835da5ffa646-rt.ll respectively. These are the original direct generators’ pre-cleanup renderings.

Next — Regenerate from WinMac SSA independently and verify source equality. Replay with the actual direct heap ABI. Distinguish differences caused by LLVM cleanup from serialization.

### 2026-12-15 15:47:21 · direct · Final prototype verifies 262 of 262 RT libraries
python3 direct/scripts/writer_suite.py build run 131 abi. Compare each input and library hash against formal-build-131.csv in the same order. Reader controls are saved in direct/raw/llvmstudy/*.log and the two build manifests.

Next — Capture four repaired outputs and join by library hash. Regenerate raw sources directly using both isolated WinMac exporters and validate end-to-end.

### 2026-12-15 15:48:41 · direct · Regenerated before serialization with the legacy writer disabled
python3 direct/scripts/writer_source.py run and audit from the research directory with metal-opt in PATH. This invokes both saved Rust exporters on local CDXIL files, requires identical graphs and layout, renders text with the former bitcode module unavailable, and compiles via abi/llc. air/scripts/py direct/scripts/writer_raw.py run separately creates no-cleanup typed controls.

Next — Compare unoptimized legacy serialization of identical text with LLVM 23, original MSC and prior cleaned direct controls. Reuse prior GPU archives only on exact hash matches.

### 2026-12-15 15:49:36 · direct · Strict capture complete for the first successful writer configuration
python3 direct/scripts/writer_suite.py native run 131. For every passing formal output, reload the archive strictly using its own dispatch shape then extract the AGX compute object and members. Results in formal-native-131.csv. Follow-up dispatch logs in formal/.

Next — Join by input and library hash with the final writer manifest. Capture four new PSOs and five source pairs independently. Reuse the scoped PR58 runner for raw matrix comparisons.

### 2026-12-15 15:50:12 · direct · All 262 verified prototype libraries reach strict device pipelines
python3 direct/scripts/writer_device.py run fresh join. Reuse 258 captured libraries only after exact SHA-256 checks and capture the four changed ones. See direct/raw/llvmstudy/abi-native-131.csv, fresh-native.csv and abi-device.log.

Next — Run the no-cleanup inputs across the same dispatch panels, check CPU controls and distinguish modifications to actual AIR operations from encoding noise.

### 2026-12-15 15:51:13 · direct · Full from-graph RT replay passes both architectures
python3 direct/scripts/writer_rt.py run from-ssa GROUP for gather, resolve and sibling. Compare MSC, raw legacy, cleaned direct and fresh LLVM 23. No other device jobs during dispatch. python3 direct/scripts/writer_pr.py run earlier verifies 38 previously saved replay pairs.

Next — Run raw-source MatMul and lighting in both orders. Preserve reports and isolate why identical-text libraries give different AGX.

### 2026-12-15 15:52:08 · direct · Direct source replay shows a repeatable matrix regression
python3 direct/scripts/writer_pr.py run mat hair. PR58 scoped and PR68/71 from-ssa raw14 vs raw23, counterbalanced library and fixture order. Check raw reports, fixed and exceptional payloads. Count air.* calls via llvmlite typed readback.

Next — Locate barrier insertion, confirm execution sites, separate this effect from lost attributes and other writer changes on hardware.

### 2026-12-15 15:52:51 · direct · Controlled omission of the fork’s barrier insertion stage
python3 direct/scripts/writer_build.py explicit and writer_case.py source-mat or source-hair explicit direct/artifacts/llvmstudy/from-ssa/NAME.ll. Check AIRTGBarrierInsert.cpp and AIRTargetMachine.cpp. Compare typed calls and the independently controlled agx/scripts/sync_view.py windows.

Next — Replay paired compiler outputs with the same metadata and dispatch ABI. Extract strict PSOs and check whether remaining native differences affect the result.

### 2026-12-15 15:54:07 · direct · Barrier insertion explains the matrix regression, not a general speedup
python3 direct/scripts/writer_barriers.py run mat hair. Compare the private abi and explicit variants on identical source text using both orders. Check strict native synchronization windows, calls, PR guards and hashes. Raw files explicit-source-* in direct/raw/llvmstudy.

Next — Try positive opt-in only when the WinMac exporter supplies complete synchronization. Include negative controls. Evaluate all three matrix cases through the existing numerical panel.

### 2026-12-15 15:55:35 · direct · First explicit synchronization contract declined a valid matrix input
python3 direct/scripts/writer_build.py sync then python3 direct/scripts/writer_sync.py run. The test compiles the unannotated and exporter-annotated copies of exactly one source, then verifies the decision and bytes. Retained the first failure under direct/raw/llvmstudy/sync-first.

Next — Whitelist only that exact independent texture operation. Rerun both controls, the two wrong-sequence inputs and all three products.

### 2026-12-15 15:56:02 · direct · Guarded opt-in retains the original barrier sequences
python3 direct/scripts/writer_build.py sync then python3 direct/scripts/writer_sync.py run. WinMac graphs define the FWFW and nine-T sequences. Compare complete, missing, truncated and wrong sequences per graph. Rebuild now accepts independent air.fence_texture_buffer_1d calls without touching them.

Next — Run the existing shape harness and audit against the three controls. Include numeric and exceptional fixtures and two orders of the original frequency table.

### 2026-12-15 15:56:44 · direct · Preserve execute permissions on the isolated harness copy
writer_shapes.py first pilot stopped before any execution. The isolated copy lacked the source bench-study execute bit. Retained the empty schedule under sync/pilot-noexec and log under sync-noexec.log. Reapply copymode only to the hash-checked harness copy. python3 direct/scripts/writer_sync.py run.

Next — Resume the pilot and both full schedules in a single process.

### 2026-12-15 15:57:20 · direct · Synchronization contract passes the chained matrix diagnostic
python3 direct/scripts/writer_shapes.py run pilot full reverse. Examine pilot plan, outputs.bin, checked.json, native.csv and compiler inputs in direct/raw/llvmstudy/sync and direct/artifacts/llvmstudy/sync/shapes. Reused bench-study, shape_bench and shape_check.

Next — Audit all measured rows in both orders. Compare weighted short-shape changes to longer PR58 work.

### 2026-12-15 15:57:47 · direct · 68 shapes and two orders confirm inference overhead in aggregate
python3 direct/scripts/writer_shapes.py run pilot full reverse. Use the copied bench-study and prior frequency counts. Compare sync/{full,reverse}/{checked.json,weighted.csv,medians.csv,native.csv} under direct/raw/llvmstudy. Nine timed trials per variant and shape after two warm-ups.

Next — Independently audit all saved results and C++ variants, document concise reproductions and commit locally. Keep fallback for incomplete inputs.

### 2026-12-15 15:58:26 · direct · Cross-test finds a regression when combining pointer repairs
Pass both earlier automatic-heap IR fixtures and two flat controls through the later abi variant with writer_case.py check-NAME abi PATH. Check direct/raw/llvmstudy/check-*.log and pre.ll, inspect frames in the local llc crash reports.

Next — Select the default leaf from the generated argument structure and actual AS2 loads. Test a combined build on all regressions and require output identities for the authenticated libraries.

### 2026-12-15 15:59:05 · direct · Combined pointer rule uses declared shape and per-load type
python3 direct/scripts/writer_build.py unified. Repeat writer_case.py on check-heap, check-heap-dual, check-two, check-explicit. Select the homogeneous leaf when the argument structure itself contains an AS2 field, including after a cast obscures the immediate use.

Next — Require GPU execution on nested and flat inputs. Recompile the final proof set to byte-identical libraries with this single binary.

### 2026-12-15 15:59:25 · direct · One combined compiler now passes both heap contracts
In direct/artifacts/llvmstudy/unified/heap run ../../run {heap2,heap-dual2,c,two,explicit}.metallib. Extract with agx/scripts/extract. Saved direct/raw/llvmstudy/unified-heap.{csv,log} and unified-heap-extract.log.

Next — Recheck all prior RT, annotated and symbolic outputs using this one compiler. Save hash comparisons and a minimal synthetic regression fixture.

### 2026-12-15 16:00:23 · direct · One writer reproduces all 282 retained successes and fallback controls
python3 direct/scripts/writer_final.py run and audit. The unified build includes nominal types, scalar slots, view and call repair, improved nested heap handling and the opt-in synchronization contract. Compile each of the authenticated sources and compare library hashes independently.

Next — Create a small redistributable synthetic resource test that needs both 2D and 3D nominal overloads and check it on the GPU. Include a guard for an unsupported mixed heap. Then audit and document.

### 2026-12-15 16:01:52 · direct · Standalone nominal overloads execute without retained inputs
python3 direct/scripts/writer_fixture.py. In direct/artifacts/llvmstudy/query run ./query {flat0,flat1,nested0,nested1}.metallib saving ../../../raw/llvmstudy/query.csv. agx/scripts/extract direct/artifacts/llvmstudy/query/*.archive. Flat variants use pointer loads. Nested variants use generated argument buffers, i64 table reads and inttoptr.

Next — Capture an explicit mixed-type rejection, add a consolidated no-GPU audit, finish documentation and checkpoint. Refresh public research before selecting the next compiler opportunity.

### 2026-12-15 16:02:24 · direct · Synthetic query order control and unsupported mixed-AS2 rejection
python3 direct/scripts/writer_fixture.py audit and reject. Record the deliberate mixed i32/i64 input and rejected diagnostic only, with no GPU dispatch. Start bash direct/scripts/writer_audit.sh to re-read the entire evidence set.

Next — Validate the no-GPU audit, review upstream changes and document the writer before a local milestone.

### 2026-12-15 16:03:18 · direct · All retained LLVM writer checks pass offline
bash direct/scripts/writer_audit.sh > direct/raw/llvmstudy/all-checks.log. This re-reads source, library and native hashes, all PR outputs and timing schedules, CPU proofs and the no-GPU dispatch audits. Refresh fork commit using gh api repos/imperatormk/llvm-project/commits/metal-target-poc.

Next — Write LLVM-WRITER.md with concise commands, interpretation and boundaries. Review the new WinMac changes through PR 200 before changing direction.

### 2026-12-15 16:05:35 · direct · Public source refresh and writer interpretation
Compare replay/raw/pr-refresh-1603{,-2}.tsv against the 11:11 snapshots. Read the descriptions and patches of PR 183, 189, 194, 195 and 196 with gh api (replay/raw/pr-{review,files}-1603.json). Draft LLVM-WRITER.md with the full device scope.

Next — Finish the reproduction guide, check links, and mark this phase with a local commit. The next direct question is whether operation attributes and convergence annotations survive the fork.

### 2026-12-15 16:06:45 · direct · LLVM writer milestone ready for local preservation
Read LLVM-WRITER.md and the direct links in REPORT.md, INDEX.md, ARCHITECTURE.md and REPRODUCE.md. Verified all local report links, Python source parsing, Bash syntax and git diff --check. Kept all generated code and measurements in ignored directories.

Next — Inspect change in function attributes, FP flags and arithmetic across the same-text fork outputs. Use paired controls to test whether any automatically added restrictions are expensive.

### 2026-12-15 16:10:06 · direct · Same-call AIR attribute census with explicit synchronization
Run air/scripts/py direct/scripts/attr_case.py run. Compare paired typed LLVM14 readback across five same-source direct and three MSC graphs. Saved direct/raw/attributes/{pair,attrs}.csv and private .ll views. Kept explicit TG counts fixed in MatMul and HairOnly.

Next — Isolate the declaration and arithmetic edits, first checking the no-op writer, wrapper, and native controls for each pair.

### 2026-12-15 16:11:32 · direct · Build independent paired controls for declarations and arithmetic
Run air/scripts/py direct/scripts/attr_native.py run. Generate both originals, two unchanged round trips per pair, isolated AIR declaration removals and restorations, uniform call FMF removals and restorations and integer flag removals on MSC. Saved direct/raw/attributes/control*.csv plus private typed libraries. python3 direct/scripts/attr_capture.py run started.

Next — Compare native hashes and metadata. Look for a reproducible effect of restoring declaration groups. Confirm unchanged controls before interpreting differences.

### 2026-12-15 16:13:24 · direct · Strict PSOs separate declaration effects from arithmetic flags
python3 direct/scripts/attr_capture.py run. See direct/raw/attributes/control-native-all.csv, per-key limits, library hashes and private native bodies. Compare left vs left-control and right vs right-control, then change declarations or arithmetic alone.

Next — Check the fork prologue and isolate the effective declaration subset for RT.

### 2026-12-15 16:13:24 · direct · Isolate LLVM loop strength reduction and compare the resulting AIR
air/scripts/py direct/scripts/attr_prologue.py run then python3 direct/scripts/attr_capture.py run loop. Rebuild all eight graphs at -O2, -O2 -disable-lsr and -O0; save pass logs, before-writer IR, bitcode, library hashes and native code in direct/{raw,artifacts}/attributes.

Next — Test whether matching the original attribute groups restores the native body with LSR disabled. Separate effective attributes, CFG and AIR legalization.

### 2026-12-15 16:15:28 · direct · Factor the late integer fold out of the LSR effect
python3 direct/scripts/attr_build.py links the existing explicit writer with one changed AIRPrepare.cpp. air/scripts/py direct/scripts/attr_fold.py run and python3 direct/scripts/attr_capture.py run fold. Four combinations per graph, 16 matched bitcode controls, two reused no-change images and 14 new strict PSOs. Saved fold-all.csv and fold-native-all.csv.

Next — Use PR58 to check all four MatMul states in both orders. Test the declaration subset interaction on RT. Distinguish native scheduling from memory flags.

### 2026-12-15 16:16:19 · direct · Separate readnone from memory and convergence
air/scripts/py direct/scripts/attr_groups.py run groups then python3 direct/scripts/attr_capture.py run groups. On four responsive graphs, remove only readnone, argmemonly/readonly/writeonly, convergent or nounwind. Restore declarations to both non-LSR variants. Saved groups-native-all.csv.

Next — Check basic-block emission order, pointer views and the remaining effects of intrinsic legalization. Complete the paired PR58 runs.

### 2026-12-15 16:17:06 · direct · PR58 and PR68/71 tests of the two prologue switches
python3 direct/scripts/attr_replay.py run. Logs direct/raw/attributes/{fold0,fold1,loop0,loop1,hair}-pr.csv plus both orders of full JSON, buffers and samples. MatMul holds explicit sync fixed for all four edges. Hair compares no-LSR to the loop pass with late folding enabled.

Next — Change only serialization order to test the remaining native differences. Separate the HairOnly LSR signal from any basic-block effect.

### 2026-12-15 16:18:42 · direct · Check basic-block order and symbol sensitivity
air/scripts/py direct/scripts/attr_order.py run and python3 direct/scripts/attr_capture.py run block. Save forward and inverse CFG matches in block-layout.csv, 15 library hashes and strict captures. Applied LLVM14 lower-switch separately to two MSC inputs, keeping an unmodified-switch control.

Next — Isolate symbol presence and argument names, then test the typed pointer views. Consider an SSA/ABI-preserving replay for any actionable timing change.

### 2026-12-15 16:20:30 · direct · Alpha conversion is a surprisingly strong AIR control
air/scripts/py direct/scripts/attr_symbols.py run symbols then python3 direct/scripts/attr_capture.py run symbols. Use reversible, collision-checked naming of arguments, blocks and SSA results only. Reread every library, canonicalize and require byte-identical normalized bitcode. See symbols.csv, symbols-native-all.csv.

Next — Disentangle argument, label and SSA result names. Normalize opaque pointer views and verify each exact function against the no-prologue version.

### 2026-12-15 16:22:03 · direct · Independent argument, result and block name controls
air/scripts/py direct/scripts/attr_symbols.py run split then python3 direct/scripts/attr_capture.py run split. Save the extra 32 strict native comparisons in split-native-all.csv. Also compare function bodies using Homebrew llvm-dis via air/scripts/py direct/scripts/attr_pointer.py run.

Next — Complete pointer metadata controls. Cross-validate the name effect with repeats and partial block naming. Test Apple loop-reduce on retained MSC libraries.

### 2026-12-15 16:22:22 · direct · Finish transparent cast controls
python3 direct/scripts/attr_capture.py run pointer. Join pointer-native-all.csv to groups-native-all.csv and fold-native-all.csv by primary hash. Hold unnamed locals and declaration groups fixed. Add datalayout and the six module flags.

Next — Measure Apple loop-reduce with verify-only controls on the MSC route. Retain the 9a6e exception as a separate question.

### 2026-12-15 16:23:23 · direct · Apple pass manager controls on seven MSC libraries
Compare metal-opt -debug-pass-manager -passes=loop-reduce against verify and loop-simplify,lcssa. Run air/scripts/py direct/scripts/attr_oldloop.py run, then python3 direct/scripts/attr_capture.py run oldloop (in progress). Original, copy, prerequisites and full chain plus canonical anonymous variants, preserving ABI, calls and declaration groups. Saved oldloop-build.csv and *.trace.

Next — Distinguish the native effects from prerequisite changes, then dispatch paired replays with fixed label conventions.

### 2026-12-15 16:24:19 · direct · Strict Apple loop-pass controls on MSC
Reopen and extract the 49 PSOs in oldloop-native-all.csv. Compare each chain both before and after anonymization. python3 direct/scripts/attr_transfer.py run started with the existing PR58 scoped and PR68/71 tools.

Next — Pair unoptimized MatMul, shader-readable MatMul, baseline and two-slot HairOnly, plus direct label and repeated loop controls. Reuse intact RT runners for cross-source timing.

### 2026-12-15 16:26:08 · direct · LSR transfer is negative in the paired MSC lighting variant
Read pair-{base,reduce,srv,hairclosed,votes}.csv written by attr_transfer.py while the same job runs the label and direct replication controls. Each arm verified against its PR58 or PR68/71 reference.

Next — Complete the remaining running pairs then use attr_rt.py. In parallel isolate the extra 1,252 casts on byte GEPs and 784 duplicated i32 views in the unmatched direct compiler image.

### 2026-12-15 16:26:56 · direct · Second order check and fixed-name dispatch
attr_transfer.py completed all seven contrasts. Use python3 direct/scripts/attr_transfer.py audit to confirm library, tool and pair fingerprints in transfer.csv. Started python3 direct/scripts/attr_rt.py run on the 11 Resolve and four Gather profiles.

Next — Finish the live RT panel and qualify the exceptional pointer-use edge before any further pointer conversion.

### 2026-12-15 16:27:46 · direct · Full RT loop-pass crossover with group votes intact
python3 direct/scripts/attr_rt.py run. Reused writer_rt for four serial Gather profiles and 11 intact Resolve cases under both dispatch orders. MSC compares Apple prerequisite-only with full loop reduction. Direct compares the two settings of -disable-lsr with late folding fixed. See loop-rt, rt.log and the original binary hash checks.

Next — Test the typed pass against more intact Resolve inputs with the same CPU evidence, then revisit the signs on the optimized mask and prefix variants.

### 2026-12-15 16:28:27 · direct · Controlled pointer retagging recovers the last no-pass main
air/scripts/py direct/scripts/attr_views.py run and python3 direct/scripts/attr_capture.py run map. Change only AS1 pointers loaded from AS2 descriptor slots and insert i32* to i8* before each byte GEP, separately duplicating word-address casts. The first script refused an unrecognized direct use. Handle the four verified HairOnly atomics explicitly. Check view-stats.csv and map-native-all.csv.

Next — Cross-check the four pointer combinations against both CPU references. Audit the combined 275-library experiment and mark the direct milestone before family testing.

### 2026-12-15 16:29:31 · direct · Matched CPU and same-code tests for four pointer representations
python3 direct/scripts/attr_view_rt.py run. Reuse the 6- and 8-sampler drivers for 11 cases. The four arms vary loaded type and cast reuse independently, holding the full opaque function constant. See views-rt/pairs.csv and per-case command samples.

Next — Run bash direct/scripts/attr_audit.sh. Save findings in ATTRIBUTES.md. Move the typed loop-reduce test to the larger matched Resolve sample.

### 2026-12-15 16:32:24 · direct · AIR writer isolation milestone before the wider transfer test
Read ATTRIBUTES.md. bash direct/scripts/attr_audit.sh checked the retained set and python3 direct/scripts/attr_summary.py audit independently confirmed every transition. Both are now invoked by the audit script. No broken local links. Python source, Bash syntax and git diff --check passed.

Next — Switch to AIR. Reuse prefix_device, nested_replay and prior host proofs for 20 Resolve inputs × stock/optimized MSC. Retain unoptimized copies and compare the isolated Apple LSR pass after identical prerequisites.

### 2026-12-15 16:34:38 · air · Broaden the Resolve loop test with matched prefix graphs
Started python3 air/scripts/loop_panel.py run in the private loop folder and python3 air/scripts/loop_archive.py run 3 for the first ready inputs. Use the prior 20-program prefix panel and exact slot sets. Reuse 2302 original pass libraries, verification traces and archives. New roots air/{artifacts,raw}/loop.

Next — Finish in-progress builds and independent strict captures. Point the existing four-way nested replay host at this isolated cache and use its original 1- and 256-group CPU references.

### 2026-12-15 16:35:36 · air · First three intact Resolve inputs under four Apple pass configurations
The first three strict archive sets completed. Run python3 with air/scripts on sys.path and call loop_device.run("run","lit-uneven","probe",3). The expanded capture batch uses loop_archive.py run 11 and reuses prior stamps. Both the family compiler and archive sub-batch are in progress.

Next — Inspect the introduced induction variables and isolate which loops actually change. Finish strict capture before the timed comparisons.

### 2026-12-15 16:36:43 · air · Build all 40 Resolve inputs and bracket Apple pass indices
loop_panel.py run completed all 20 × 2 source libraries. On the first stock library compare invoke(unwrap(source(targets[0],"stock").read_bytes()),"lsr",["-opt-bisect-limit="+str(n)]) at n=−1 and 2. Stored raw/loop/cut*.log and artifacts/loop/8c9910d177e922b6/slice/cut*.bc. The two live capture batches address disjoint sets after the first three.

Next — Run a per-change trace to select a few causal bisection boundaries, without building 81 redundant native variants. Continue matched archive/correctness checks.

### 2026-12-15 16:37:48 · air · Identify changed loop visits using Apple print-changed
python3 air/scripts/loop_slice.py run stock, retaining compressed full trace, block labels, pass indices and hashes. Compare original shifts, address constants and typed loads at the five sites in stock-closed.ll with stock-lsr.ll. The 8c99 full print trace emits the same bitcode as before.

Next — Capture selected pass boundaries and confirm output on the already admitted divergent input. Investigate whether simplifying the generated recurrences affects the amount of live state.

### 2026-12-15 16:39:02 · air · All 80 archive controls and selected loop cuts built
Finish the first 11 and last nine disjoint capture groups, then python3 air/scripts/loop_archive.py run joins against build.csv without recompilation. python3 air/scripts/loop_cuts.py build run prepared ten new boundaries plus two existing controls. The strict capture is running. The chained first time-test command has an invalid task token and will need a corrected run after it exits.

Next — Use loop_device.py run both lit-uneven after the cut captures and the initial invalid CLI invocation finish. Check the four arms against CPU and contrast interactions at matched resource diversity.

### 2026-12-15 16:39:51 · air · Five exact single-visit comparisons available
Run python3 air/scripts/loop_cuts.py native run. The first timed command used an invalid task flag, read a missing manifest, and exited without dispatch. Added an explicit argument check. The corrected loop_device.py run both lit-uneven is in progress. Logs and cut summaries remain under air/raw/loop.

Next — Validate the complete family timing by dispatch order and raw trials, then reuse the strict replay for the individual pass indices.

### 2026-12-15 16:40:44 · air · Full 20-program interaction test on divergent counts
Corrected command python3 air/scripts/loop_device.py run both lit-uneven. The first three probes were reused. Every retained CPU trace and read-count proof was rechecked. Saved lit-uneven-{1,256,pairs}.csv and per-dispatch GPU reports. A new cut panel and late-path panel started.

Next — Check the isolated cuts on early, late and divergent paths and the 20-program late profile. Quantify the variability against actual scheduling order and whether native or AIR signatures isolate consistent wins.

### 2026-12-15 16:41:42 · air · Late-path transfer and single-visit effects
Run python3 air/scripts/loop_causal.py run lit-uneven early-uneven late-uneven and python3 air/scripts/loop_device.py run both late-uneven. Raw reports in air/raw/loop and its slice subdirectory.

Next — Map the five shift/add sequences back through DXIL and WinMac SSA. Check actual visits under every current CPU fixture. Build a fixture which genuinely exercises those sites if necessary.

### 2026-12-15 16:43:21 · air · Original 8c99 resources miss all five induction clusters
Map word bases 401..404 and 424 back to a shared shifted index and offsets 1588..1600 and 1680, then raw-buffer loads on slot 65 in the WinMac SSA. Existing lit-uneven-256-split-stock CPU visits were zero for b551,555,1187,1361,1363. python3 air/scripts/loop_reach.py run reuses prefix_transfer and the SHA-checked split interpreter. Read reach/initial.csv.

Next — Audit all prior fixture visits. Admit matched baseline and optimized CPU references for the new fixtures, verify touched addresses and controls, then test intact libraries and the isolated pass steps.

### 2026-12-15 16:44:37 · air · Zero reach in 480 prior host traces and first real slot-65 closure
Run python3 air/scripts/loop_admit.py run old, run first lit.fade.4 and run probe lit.fade.4. Join 198 stock/optimized block signatures, old CPU counts and the same slot-65 controls on the 20-program sample. See reach/{sites,previous,first-lit.fade.4-256,all-lit.fade.4-1}.csv.

Next — Verify the complete series at 256 groups. Reuse the prior internal-value observation infrastructure for a GPU-visible oracle on a per-row transition. Replay the intact programs independently.

### 2026-12-15 16:47:14 · air · Activate the five-address loops across all 20 programs
Run loop_admit.py run all lit.fade.4 then loop_live.py run both lit.fade.4 and loop_live.py run cuts lit.fade.4 with python3 and air/scripts paths. CPU rows are checked on both versions. Retain complete control inputs, exact outputs and raw command times under air/raw/loop/reach. Building a separate observer via loop_observer.py.

Next — Instrument a private WinMac export using the earlier per-lane observer. Compare pre/post Apple loop passes on the same row digest and explain differences in total slot traffic across programs.

### 2026-12-15 16:50:26 · air · Isolated row observer builds, translates and preserves store layout
Run python3 air/scripts/loop_observer.py run and loop_oemit.py run emit then run convert from the same scripts directory. Reuse prefix_watch, the existing emitter, PR conversion tools and slot manifest. Record exact watched IDs, hashes, logs, generated libraries and graphs under loop/{observed,reach/observer}.

Next — Check the digest independently with actual row reads, including varying nonzero y/z/w/scale, then replay both AIR forms.

### 2026-12-15 16:51:40 · air · Independent per-lane row oracle matches 2,640 events
Run python3 air/scripts/loop_reads.py run build then run cpu. Add a read log to a private CPU interpreter copy. Strip its extra lines and require all original walk logs and outputs byte-identical. Compare all addresses and values against configured words, including strided nonzero vector and scalar tags. Fold the original schedule and compare with both diagnostic SSA graphs.

Next — Archive and run all four diagnostic libraries. Explain 65 load differences using these same logging tools.

### 2026-12-15 16:52:34 · air · LSR diagnostic executes with exact per-lane row digests
Run python3 air/scripts/loop_odevice.py run build then run native gpu. Compare closed and reduced loops on each of the two observer graphs. Use the strict four-way archive host and byte checks against independently folded CPU event logs. See reach/observer/{variants,native,gpu}.csv.

Next — Audit slot 65 access differences and inspect whether corresponding loop-invariant reads survive in the archive.

### 2026-12-15 16:54:20 · air · Reconcile counted slot 65 traffic and selector movement
Run python3 air/scripts/loop_traffic.py run. Compare 40 complete stock lane traces. Match changing offsets and SSA block counters to repeated bound sites. Match rawBufferLoad handle groups and the row base with the AIR constant pointer chains independently.

Next — Close the logged pass panel. Then test controlled invariant count placement and branch elimination on this exact shape, using typed AIR and the diagnostic. Avoid another corpus benchmark unless this yields a meaningful device result.

### 2026-12-15 16:55:50 · air · Loop panel and observer milestone audited
bash air/scripts/loop_study.sh audit succeeds. See air/raw/loop/audit.log and LOOP-PANEL.md. This audit rechecks source graphs, saved CPU traces, strict archive products, measurements and observer digests.

Next — Probe isolated count placement, if-conversion and scalar access grouping under the new oracle. Return to native uniform setup or experimental writer safety after this IR boundary.

### 2026-12-15 16:57:35 · air · Apple text round-trip control for conditional count and load grouping
Run python3 air/scripts/row_case.py run build then run native for the original and diagnostic 8c99 control text from the previous loop study. Use metal-opt -passes=verify on stdin. Preserve unnamed blocks and exact metadata. See air/raw/loop/row/control-*.csv.

Next — Test five-site preheader motion, removal of the conditional bound branch, and grouping four aligned words in a single vector with align 4. Keep guard semantics, variable numbering, stable resource constraints and the diagnostic.

### 2026-12-15 16:59:13 · air · Only two native results among five controlled AIR forms
Run python3 air/scripts/row_plan.py run build then run native. Test preheader motion of the count and subtract, optional explicit branch simplification, aligned four-word grouping at five sites, and the combination. Keep the 16,384-iteration guard and explicit four-byte alignment. See row/plans-*.csv.

Next — Use the duplicate native results to measure noise alongside the group comparisons, with active row, skipped and forced paths. Verify edited probes against the ten event traces.

### 2026-12-15 17:00:27 · air · All four dominated-load diagnostics match independent row digests
Run python3 air/scripts/row_test.py run probe. Reuse exactly the ten previous CPU digests and archives in two duplicate pairs per fixture. Alternate the combined and branch-only post-hoist forms. Use loop_admit.py run first lit.fade.1 early.fade.4 late.fade.4 lit.tag.4 lit.fade.6 for the new intact timing references.

Next — Test intact performance on six conditions and compare matched archive groups with the variation within each.

### 2026-12-15 17:02:11 · air · Timing pairs constrain the value of bound motion
Run python3 air/scripts/row_test.py run intact on six cases. The first auto-review incorrectly considered the prior probe live. After a successful probe audit and no active replay, an explicit idle check allowed serial execution. Fix a zsh variable and select the three admission hashes before the trailing details field. Initial mismatched assertion preserved in row/intact.log. Final output in row/intact2.log and row/intact-compare.

Next — Use single-site archive comparisons and the validated displacement pattern to isolate the native changes. Advance only if a stronger effect emerges.

### 2026-12-15 17:03:40 · air · Two byte-span changes line up with absent dominating reads
Run python3 air/scripts/row_singles.py run build and run native compare, using only the intact program for seven additional archives. Compare 31 backward displacement anchors separately from forward ones. Initial reverse CFG reachability checks use traversal.Graph.pred.

Next — Explicitly forward the dominating words and compare against all single-site donors. Resolve whether a gain remains without adding speculative reads.

### 2026-12-15 17:04:45 · air · Eliminating dominated reads reproduces exactly three four-byte differences
Run python3 air/scripts/row_dom.py run build then run native check. Remove only the three inner reads or all six dominated reads. Compare the actual differing offsets to the one-site movement outputs and reconstruct the exact union offline. See row/forward.csv, dom.csv and diffs.csv.

Next — Run all new forms under the independent row oracle. Audit and archive this negative result before testing native memory forms.

### 2026-12-15 17:05:51 · air · Row movement milestone verified before native memory study
python3 air/scripts/row_verify.py run and bash air/scripts/row_study.sh audit. See air/raw/loop/row/audit.log and LOOP-PANEL.md for scope, controls and commands. Main study unchanged at 904, count follow-up adds 164 exact strict output comparisons.

Next — Switch to AGX. Leverage the validated offset, image, address and physical operand probes to distinguish scalar and grouped device accesses and the constant program. Revisit the five-site observations only with a new validated field.

### 2026-12-15 17:08:47 · agx · Separate per-thread accesses from the constant program
The pinned agx-re revision c677ff97 is still HEAD, recorded in agx/raw/revision-1707.json. Adapt the feasibility host only under agx/artifacts/memory. Run python3 agx/scripts/mem_case.py run build panel. Give each source two 64 KiB patterns and verify all output bytes on both fresh and strict reopened pipelines.

Next — Fit the prefix displacement bits with one-hot controls. Test new offsets and donor-identical prefix substitutions first. Separate address arithmetic, count, stride and register effects independently.

### 2026-12-15 17:09:25 · agx · Find 13 varying word bits in the uniform program
Run python3 agx/scripts/mem_constant.py run on the 14 powers of two from 1 through 8192. nm -nm agx/artifacts/memory/ds1-0-397.obj labels the prefix _agc.main.constant_program from 0 to 64. See agx/raw/memory/prefix-bits.csv.

Next — Test independent random offsets, four-lane and three-lane widths, high offsets and constant pointers. Use compiler donors with identical mains and field-predicted prefixes before executing any substitution.

### 2026-12-15 17:10:29 · agx · Device and constant qualification put the same offset in different places
Run python3 agx/scripts/mem_hold.py run. Keep all 81 strict trials, readbacks and predictions in agx/{artifacts,raw}/memory, especially boundary.csv. Compare equal-width aligned and unaligned constant inputs.

Next — Test prefix and metadata offsets as independent donor-verified substitutions. Trace the metadata through the existing FlatBuffer utilities before using any absolute offsets.

### 2026-12-15 17:11:40 · agx · Recover a constant input descriptor in the object metadata
Run python3 agx/scripts/mem_fields.py run. Reuse the bounds-checked reader in meta.py, follow root field 0 field 2 to its table vector, and compare entry type 5 against the constant-pointer cases. Record per-kernel predictions in fields.csv.

Next — Use mem_swap.py for strict reopen tests with two independent CPU input references and compiler-donor matching.

### 2026-12-15 17:12:09 · agx · Metadata-only selection and constant-program substitution execute on G17S
Run python3 agx/scripts/mem_swap.py run metadata prefix. Check independent predictions against the exact compiler donor section. Reopen the source pipeline with strict misses enabled. Verify all 65,536 output bytes and donor output on two fixture patterns. Results in patched-{metadata,prefix}.csv.

Next — Test the high-offset encoding and uniform register choice, then measure prevalence of the verified descriptor in real archived pipelines.

### 2026-12-15 17:13:08 · agx · High displacement form predicts and executes through word 16379
Run python3 agx/scripts/mem_far.py run compile predict test. Fit an alignment-selected alternative at 8192 and above using 28 previous calibration points. Predict 24 new cases before compilation. Verify complete donor prefix then change only the prefix in the original archive.

Next — Test main uniform slots independently, measure occurrence in actual generated libraries and test the two G17 targets.

### 2026-12-15 17:14:30 · agx · Uniform move spacing equals the input packing
Run python3 agx/scripts/mem_uniform.py run. Vary all 24 orderings at fixed positions, then spacing through 127, even and odd starts, on device and constant arguments. See uniform-moves.csv. Inspect the matching uniform_mov layout in the saved agx-re/isadb.py.

Next — Validate destination and source fields separately with matched donor swaps and bind independently checked indexed resources. Check the descriptor path on all retained RT pairs.

### 2026-12-15 17:15:14 · agx · Reconstruct three distinct permutation routes
Run python3 agx/scripts/mem_move_test.py run predict. Compare destination ordering, metadata-driven source selection, and compact versus extended prefix read records, each from a straight-order donor. See move-check.csv.

Next — Complete strict substitutions and isolate the meaning of type-5 field 1 with independently bound buffers.

### 2026-12-15 17:15:29 · agx · Uniform selection confirmed across three permutation routes
Run python3 agx/scripts/mem_move_test.py run test. Each predicted substitution must match the compiler donor, all other native fields except statistics must agree. Strictly reopen the original MSL and compare all bytes to the independent oracle and to the donor readback.

Next — Bind the same address formula to several Metal slots with different input data. Combine these controls with retained Resolve and Gather pairs.

### 2026-12-15 17:16:24 · agx · Controlled Metal binding indices align with 84 RT records
Run python3 agx/scripts/mem_bind.py run build then run compile analyze. Bind disjoint input ranges of one synthetic resource at indices 0, 2, 3, 5, 12, 21 and 29. Include the root shape of two words at byte 32, using ordinary data only. See bindings.csv.

Next — Substitute only the binding field in controlled synthetic data. Verify the ABI against the source and AIR and record the full census and limitations.

### 2026-12-15 17:17:04 · agx · A single metadata byte selects independently bound Metal input
Run python3 agx/scripts/mem_slot.py run after the bind preparations. Change only type 5 field 1 inside the original program for input 2. Require a matching compiler donor for 3, 5, 12, 21 or 29 and keep every tested slot bound. Save patched-bindings.csv immediately.

Next — Join the 262 retained device archives, their two offline targets, exact AIR argument locations and root-buffer source. Check whether these records are stable across MSC and direct generation.

### 2026-12-15 17:19:02 · agx · All 262 inputs read the root pointer, only 84 carry the descriptor
python3 agx/scripts/mem_rt.py run. Join the 131 retained pairs with typed AIR and saved offline architectures. Check the argument metadata, AS2 byte-32 GEP and aligned AS1 pointer load. See rt-abi.csv, rt-pairs.csv and rt-stages.csv. Read the fixture binding in rt/src/whole_device.mm and rt/src/class_gpu.hpp.

Next — Check whether identical constant access can cross the descriptor boundary under controlled pressure and compare the archive text, ABI and replay evidence.

### 2026-12-15 17:20:25 · agx · Uniform program and metadata milestone audited
Run bash agx/scripts/mem_audit.sh audit. See agx/raw/memory/audit.log and UNIFORM.md. Review preserved sources and automatic exclusions. Working runtime unmodified.

Next — Test the field-1 plateau with static constant reads and actual uniform pressure. Check whether the same AIR access can switch representation and whether it matters to execution.

### 2026-12-15 17:21:44 · agx · A 249-to-250 uniform-input transition
Run python3 agx/scripts/bank_case.py run first. Supply disjoint root words from the nonzero binding host and data at word 512, fold a varying-length immutable array into each lane via multiply and XOR. See bank-first-view.csv.

Next — Create an identical-work 250-word counterfactual, verify both CPU references and compare short paired GPU times. Sweep controls to separate representation and actual amount of work.

### 2026-12-15 17:22:51 · agx · Hold 250 physical input words fixed, change the lowering
Run python3 agx/scripts/bank_split.py run. Reuse the strict synthetic binding host. Point slot 3 into the same read-only input, with adjusted indices. Compare the four counts 249, 250, 256 and 288, eight cases each. Verify complete output hashes against the unsplit version for both inputs. See split-pilot-view.csv.

Next — Time equivalent cases in balanced orders using meta_clock and the retained replay timestamp code.

### 2026-12-15 17:24:17 · agx · Reject overlapping constant-input measurements
First bank_time.py run common 1024 used interleaved independent output buffers. Retain reproduction via BANK_UNORDERED=1. See agx/raw/memory/timing/ and the first failure in common.log. Install the older meta_ordered schedule in a separate copy with bank_time.py run build.

Next — Require no overlap in every trial using the existing shared-output GPU clear and snapshot. Measure both orders.

### 2026-12-15 17:24:37 · agx · First ordered panel shows a 250-word effect
python3 agx/scripts/bank_time.py run common 1024. Use the prior ordered schedule with separate output snapshots and CPU validation for 65,536 lanes. Record 11 paired readings after trial zero and reverse the four-program panel. See memory/ordered/common-1024.csv.

Next — Test more groups and an independent pair of equal-sized load interventions before attributing any speedup to placement.

### 2026-12-15 17:24:54 · agx · Large panel bounds the apparent speed gap
Run python3 agx/scripts/bank_time.py run common 4096. All 262,144 lanes are compared for each dispatch. Check trace manifests and ordering in memory/ordered/common-4096.csv.

Next — Test a version with the same single-buffer ABI and a separated last use, plus the controls near the allocation boundary. Evaluate the precision of any occupancy or transfer claim.

### 2026-12-15 17:25:52 · agx · Narrow compiler differences before controlled AIR isolation
Use the existing archive_ir.ir extraction on bank-c-ends-250-1-512.archive and the device twin. Compare the retained .ll files using diff -U0. Both produce 252 scalar loads, 250 multiplies and 252 XORs.

Next — Create an isolated AIR ablation that removes only the function-level effect and one that also retags the x pointer and metadata. Check for exact equality to the MSL device reference. Keep bindings unchanged.

### 2026-12-15 17:27:39 · agx · Address-space transformation reproduces exact donor bitcode
Run python3 agx/scripts/bank_air.py run host create. The first flat runtime metallib failed the MSC-only single trailer check in transform.log. The recovered build in transform-flat.log reuses ballot.flat for HSRP, HDYN, RLST and SLST. Compare all typed IR against reassembled inputs and record bank-transform.csv.

Next — Validate the intact and three imported controls under strict archive reuse. Localize any remaining native difference to AIR, packaging or effect attributes.

### 2026-12-15 17:27:59 · agx · The buffer class reproduces the native change, writeonly alone is neutral
Run python3 agx/scripts/bank_lib.py run. Start with each retained library, produce four control metallibs, reopen each with strict archives and compare to both source MSL references. See bank-library.csv.

Next — Time these four imported variants as two independently generated equal-native pairs, using the ordered host and duplicate controls.

### 2026-12-15 17:28:45 · agx · Ordered AIR ablation confirms about 7% at identical work
python3 agx/scripts/bank_ablate.py run build then run 4096. Compare the original reassembled constant graph, attribute-only graph, retagged graph and matched device graph. Use the ordered host, average the matched-control times per trial and report median paired changes in memory/imported/ablation-4096-pairs.csv.

Next — Test the range of the effect using identical controls at unseen counts. Compare with single-buffer grouping and distinguish the representation change from a total input size heuristic. Screen the actual RT roots for a potential intervention.

### 2026-12-15 17:29:56 · agx · Additional counts argue against an unconditional threshold rule
Run python3 agx/scripts/bank_hold.py run msl prepare native time on eight preselected sizes. See imported/held-4096-pairs.csv and stretch/bank-library.csv. Separate duplicate controls from the paired effect before interpreting signs.

Next — Map the representation break against vector grouping, arithmetic-only and sparse loads. Compare the same ABI arrangement on an indirect-buffer fixture before moving to an intact program.

### 2026-12-15 17:30:57 · agx · The 250-word break is sensitive to layout and input schedule
Run python3 agx/scripts/bank_shape.py run with seven sizes and nine layouts. See bank-shape.csv and shape.log. Check every transformed program against the CPU and require the declared equivalent cases to match the original output buffer.

Next — Validate the resource-class change separately on a true argument-buffer struct with a live nested device address and on matching resource layouts. Preserve the simple effects before moving onward.

### 2026-12-15 17:33:40 · agx · Indirect table reproduces the placement change
Run python3 agx/scripts/bank_heap.py run host pilot extra. A Tier 2 argument table stores a live pointer to a second resource alongside inline fields. Compare the same class change and 20 pipelines to the flat reference at ten sizes. Logs memory/indirect-{pilot,extra}.csv.

Next — Time the indirect case with duplicate source controls and audit the panel before opening intact AIR.

### 2026-12-15 17:34:24 · agx · The indirect layout changes the grouping result
Run python3 agx/scripts/bank_nested.py run build control. Keep the 4,104-byte table and nested pointer fixed, replace uint with uint2, verify the same hash and compare sections in memory/indirect-control.csv.

Next — Compare address classes within each layout and the layout effect at n=250.

### 2026-12-15 17:34:44 · agx · Indirect class result depends on scalar versus packed layout
Run python3 agx/scripts/bank_nested.py run 4096, four interleaved variants and reverse order. See memory/indirect/nested-4096-pairs.csv. Validate all 864 full outputs and guards.

Next — Audit input study, record the counterexample to a layout-blind threshold and test transfer.

### 2026-12-15 17:35:30 · agx · Disjoint allocation control keeps the flat crossover
Run python3 agx/scripts/bank_isolate.py run build 4096. Use root bytes in a separate allocation and bind just the three active arguments. Reuse AIR controls. See memory/disjoint/separate-4096-pairs.csv.

Next — Consolidate all layouts and rejected samples before transfer.

### 2026-12-15 17:36:36 · agx · Placement study closed before intact transfer
BANK.md links the ordered runs and rejected controls. bash agx/scripts/bank_audit.sh passed, including 48 imported and 38 indirect variants. The data remains under agx/{raw,artifacts}/memory.

Next — Check read-only outer descriptor and root pointer uses in the retained Resolve and Gather MSC and direct libraries. Require metadata and ABI agreement, then compare strict device archives.

### 2026-12-15 17:39:34 · air · Retag only outer table pointers in intact RT programs
Run python3 air/scripts/place_panel.py run pilot build with metal-opt on PATH. Reassemble MSC with Apple tools, direct with llvmlite and the original direct emitter. Change slot 0, slot 2, both or neither. Reverse the edit byte for byte and verify the serialized text. See air/raw/placement/pilot-ir.csv.

Next — Check strict reload, compare no-edit assembly controls to stored originals and inspect all four native fields per class before running fixtures.

### 2026-12-15 17:40:01 · air · Strict device archive controls separate two placement regimes
Run python3 air/scripts/place_panel.py run pilot native. Compare reassembly with the original and all subsequent variants with reassembly. Use 8x4x1 for Gather and the original declared geometry for Resolve. See air/raw/placement/pilot-native.csv.

Next — Measure active and control cases on 776d and 8c99 using each original ABI, exact reference output and both timing orders. Avoid inferring latency from F14.

### 2026-12-15 17:41:26 · air · 776d profile 5 placement pilot survives output validation
Run python3 air/scripts/place_device.py run gather 5. Three paired panels and their reversals compare the stock-class reassembly with heap, root or both. Check all ten targets per participant against retained GPU results. See air/raw/placement/gather-*/profile-5.csv.

Next — Check remaining stress profiles, independent native controls and family transfer. Test Resolve on its separate CPU-checked host.

### 2026-12-15 17:42:09 · air · Gather class timing changes with the active input
Run python3 air/scripts/place_device.py run gather 2 3 4. Compare every build to the retained MSC output on each stress profile, not the less accurate CPU projection. Verify archive bodies and timestamp order.

Next — Use fresh one-grid commands, known CPU bounds and independent data on all seven Gather programs to distinguish repeat dispatch effects from class effects.

### 2026-12-15 17:43:28 · air · Seven Gather programs share a placement pattern
Run python3 air/scripts/place_panel.py run family build native after the pilot. Compare the 48 additions to both frontends and the 776d pilot. See air/raw/placement/family-{ir,native}.csv.

Next — Check one-grid replay at controlled mask coverage and both shared and private fixture recipes.

### 2026-12-15 17:43:28 · air · Little movement on the 8c99 Resolve pilot
Run python3 air/scripts/place_device.py run 8c99 lit-uneven lit-off early-uneven. Reuse nested strict replay and independent host proof, four variants on each frontend with one-group gates before 256-group timing. See air/raw/placement/resolve-{msc,direct}.

Next — Concentrate on Gather first. A load-density or setup explanation still needs a direct test.

### 2026-12-15 17:43:43 · air · One-grid 776d short profile removes the initial advantage
Run python3 air/scripts/place_grid.py run build then run 1 776d. Keep all seven-program host fixtures and CPU admission. Disable splitting in a private host copy. Verify both orders and eight builds against the 10 prior MSC surfaces and archive sections.

Next — Hold inputs and storage fixed when testing repeat count. Finish the short panel for all ten recipes.

### 2026-12-15 17:44:44 · air · Fresh grid separates winners from regressions within Gather
Run python3 air/scripts/place_grid.py run 1. Reuse the 776d pilot and complete the paired 7-program, 10-recipe matrix with both orders. Check the final 1,600 GPU surfaces against prior outputs and reload all library sections. See air/raw/placement/grids/pairs.csv.

Next — Run identical recipes with eight dispatches per command. Check whether placement savings survive removing the interval store loop and whether control timing is stable.

### 2026-12-15 17:45:44 · air · Holding all inputs fixed changes the class result with command size
Run python3 air/scripts/place_grid.py run 8. Check eight outputs per build on device and save a representative set under air/artifacts/placement/grids. Use air/raw/placement/grids/pairs-x8.csv and pairs.csv. Each observation is the paired median over eight rotations.

Next — Use duplicate native controls to isolate timing bias, then test the store phase separately.

### 2026-12-15 17:47:18 · air · Repeated-dispatch heap effect exceeds typical control differences
Run python3 air/scripts/place_duplicate.py run msc heap 8 with four positions and 12 rounds. Compare original vs no-edit reassembly and two loads of the same heap edit, then compare pair averages within each round. See grids/controls-msc-heap-8.csv.

Next — Check one-grid duplicate controls. Validate producer-only retagging with the preexisting interval transform.

### 2026-12-15 17:47:31 · air · One-grid duplicates reject a universal heap win
Run python3 air/scripts/place_duplicate.py run msc heap 1. Only the copies per encoder change. See air/raw/placement/grids/controls-msc-heap-1.csv.

Next — Test one-grid producer phase after removing the original store loop. Compare the same curves with controlled active column and light counts.

### 2026-12-15 17:48:52 · air · Hold the two-pass interval producer ABI fixed
Run python3 air/scripts/place_split.py run build followed by run reflect. Retag only the outer slots on the prior FAMILY.md transform. Verify zero-edit reassembly equals the original metallib byte for byte and all edited IR equals the intended readback. Verify the ABI with the retained reflection helper.

Next — Time producer and writer separately as well as end-to-end. Confirm every record remains byte-identical.

### 2026-12-15 17:49:07 · air · Placement benefit reverses after the volume write transform in 8a7b
Run python3 air/scripts/place_split.py run 1 8a7b. Compare single-grid producers with the same voxel consumer and fixed argument table layout. Require matching range records and all ten output surfaces for four pairs of controls.

Next — Screen all masks and sibling graphs. Test a change in depth with unchanged executable to separate store pressure from compilation effects.

### 2026-12-15 17:49:50 · air · Universal regression in the separate producer under tested conditions
Run python3 air/scripts/place_split.py run 1. Compare the 120 paired changes across ten mask/graph recipes, two orders, two backends and three retags. Verify 160 complete interval streams against the original proof and 1,600 surface comparisons. See air/raw/placement/split/pairs-x1.csv.

Next — Change the input scale on fixed binaries, keeping the total number of writes constant while varying how the depth intervals are partitioned. Use CPU bounds plus differential device comparisons.

### 2026-12-15 17:50:35 · air · Depth control varies interval count at fixed write count
Run python3 air/scripts/place_depth.py run cpu primary. Reuse the wide model for 8a7b and 87df with mask zero. Hold mode 3, distance and slope at 1, vary only buffer 24 byte 592. Reuse short CPU runs. See air/raw/placement/depth/primary-cpu.csv.

Next — Keep storage fixed to shared for both, use paired control libraries, compare all outputs, preserve the existing short controls and explicitly cross-check private vs shared.

### 2026-12-15 17:51:36 · air · Depth controls prepared for siblings
Run python3 air/scripts/place_depth.py run cpu other. Add bc6c and 776d with the same scales and host checks. See air/raw/placement/depth/other-cpu.csv. Parameters are injected into model and driver from the same tuple.

Next — Use the single-dispatch controls at each scale. Cross storage types at the short point and compare every participant to the original GPU and CPU.

### 2026-12-15 17:52:08 · air · Identical interval counts do not predict the effect
Run python3 air/scripts/place_depth.py run gpu primary. Use two baseline and two heap PSOs per graph at four shared scales, then the short private cross-check. Compare all outputs byte for byte and with the host. See depth/primary-{device,validation}.csv.

Next — Finish the sibling controls and audit the original matrix. Keep improved synthetic cases separate from a production optimization.

### 2026-12-15 17:52:28 · air · Sibling controls reproduce the interaction
Run python3 air/scripts/place_depth.py run gpu other. Keep texture format and storage fixed across the four scale values. Read all 10 outputs and compare across order and with the prior mask-zero short runs. See depth/other-{device,validation}.csv.

Next — Preserve the conditional result. Audit negative edit controls and a single command for the complete placement matrix.

### 2026-12-15 17:53:52 · air · Reject unsafe pointer derivations before synthesis
Run air/scripts/py air/scripts/place_reject.py run. Perturb IR in memory only, across Gather, Resolve and both backends. Reject non-read table declarations, changed slot or class, escapes, calls, stores and mixed provenance PHIs. Compare load result types and all calls on accepted edits.

Next — Test both one and eight dispatches with the actual pooled root binding helper on the same offline Gather panels. Check output and sampled native identities, keep the runtime untouched.

### 2026-12-15 17:55:20 · air · WinMac pooled root and sampler bindings preserve the one-grid result
Run python3 air/scripts/place_bind.py run build and run 1. Compile a private copy of bind_compute_args, a shared untracked pool, rotating nonzero 16-byte offsets and an independent sampler binding. Use the same four PSOs per grid with the original runtime untouched.

Next — Validate eight calls per encoder, summarize all controls and run the complete reproducibility audit.

### 2026-12-15 17:56:08 · air · The pooled binding helper reproduces the repeated-dispatch gain
Run python3 air/scripts/place_bind.py run 8 then python3 air/scripts/place_report.py run. Check 800 representative images and all copies. See air/raw/placement/bridge/controls-msc-heap-8.csv plus summary.csv and recipes.csv.

Next — Complete bash air/scripts/place_audit.sh. Snapshot the decision with the original binding helper lines and control deltas before the next direction.

### 2026-12-15 17:57:15 · air · Placement matrix audited before indirect execution study
bash air/scripts/place_audit.sh passed. See PLACEMENT.md, air/raw/placement/audit.log and per-program files in air/artifacts/placement. Forty combinations for the split test account for the two frontends separately, with three edits each.

Next — Use the retained actual atomic classification producer and one indirect consumer on its returned list. Compare fixed programs under production-style list ordering instead of the original sorted short grids.

### 2026-12-15 18:00:26 · rt · Indirect placement reuses ordinal and payload proofs
Run python3 rt/scripts/indirect_place.py run full prepare and run part prepare. Validate classification references, classifier and consumer layout hashes and retained indirect host source. Check every selected coordinate and the original slot 117 use constraints. See rt/raw/placement/{full,part}-check.csv.

Next — Pilot full mask-zero 8a7b and verify every classification permutation before completing both orders.

### 2026-12-15 18:00:26 · rt · Atomic order interaction pilot
Run python3 rt/scripts/indirect_place.py run full msc 0 5. Original classifier plus original and heap-edited consumer, two copies each with and without X-major ordering. An initial digest path referenced raw instead of artifacts, corrected and resumed from the existing trial.

Next — Finish both complete MSC orders. Freeze the atomic list and compare row, column and unsorted traversals under the same input.

### 2026-12-15 18:01:35 · rt · Dynamic tile order changes the family conclusion
Run python3 rt/scripts/indirect_place.py run full msc 0 then run full msc 1. Reuse both retained host binaries and the original classifier. Each of 20 panels verifies 72 GPU append streams plus ten final images for each of eight paths. See rt/raw/placement/full-msc-{0,1}.csv.

Next — Freeze the actual atomic permutation within each panel to compare both layouts with one argument stream. Add sparse jobs using prior bounds.

### 2026-12-15 18:02:37 · rt · Hold the generated tile order constant within each panel
Run python3 rt/scripts/indirect_fixed.py run full msc 0. Reuse the linked host. Compare stock reassembly and heap retag on the same producer buffer, copy, sorted row and sorted column. Validate all payloads and guarded sorted lists. See frozen-full-msc-0.csv.

Next — Reverse the build order using a fresh frozen list per panel and test complementary sparse cases.

### 2026-12-15 18:02:37 · rt · Partial indirect grids show a cost to changing the heap
Run python3 rt/scripts/indirect_place.py run part msc 0. Use ten prior jobs from two active groups through 560 active groups, both producer routes and both slots. Require complete payload sets, class counters, coverage and sentinel predictions.

Next — Reverse the sparse comparisons. Check seven indirect consumers together before any recommendation.

### 2026-12-15 18:03:52 · rt · Reversed order confirms the sparse loss and the value of locality
Run python3 rt/scripts/indirect_place.py run part msc 1 and python3 rt/scripts/indirect_fixed.py run full msc 1. Preserve each fresh payload permutation, helper checks and paired timings. Recheck the original order before aggregating.

Next — Measure the full direct queue. Try the old seven-consumer queue executable with the two banks selecting baseline vs heap within one true backend, explicitly mapping legacy labels.

### 2026-12-15 18:04:31 · rt · First direct AIR indirect control
Run python3 rt/scripts/indirect_place.py run full direct 0 with the same processor, inputs, controls and original MSC classifier. See full-direct-0.csv. Compare like-for-like heaps of the direct backend.

Next — Complete the reverse direct order after the queued classifier pilot. Keep legacy queue bank labels distinct from actual compiler provenance.

### 2026-12-15 18:04:54 · rt · Seven active indirect consumers on fixed program banks
Run python3 rt/scripts/indirect_many.py run msc prepare and run msc mixed. Use the retained queued executable unchanged. Its two directory names msc and direct now select reference and heap banks of the same frontend, documented in meta.json. Validate SHA for 28 linked PSOs and all seven-resource maps.

Next — Run the six distributions on both true frontends. Compare times within each queue and check the one-active case against prior full dispatch.

### 2026-12-15 18:05:50 · rt · The one-class queue gain reverses in a four-class sequence
Run python3 rt/scripts/indirect_many.py run msc and run direct. Six validated recipes per true compiler, 12 legacy bank and method combinations, 13 rotations. The classifier version varies across distributions but stays fixed per panel. See rt/raw/placement/queue-{msc,direct}/paired.csv.

Next — Interchange bank names, insert identity controls and isolate one active class at a time on the four-class recipe. Confirm the user-facing conclusion is independent of label and queue order.

### 2026-12-15 18:06:49 · rt · Full direct AIR confirms the scheduling dependence
Run python3 rt/scripts/indirect_place.py run full direct 1. Compare with order 0. Confirm distinct mains for each of the 28 paired programs (two routes, seven ordinals, intact and split).

Next — Check partial and frozen direct cases. Test class-selective bank substitutions with the two CLI slots exchanged.

### 2026-12-15 18:07:29 · rt · Direct AIR sparse comparisons
Run python3 rt/scripts/indirect_place.py run part direct 0 then run part direct 1. Validate each classified stream and compare to its individual job oracle. See part-direct-{0,1}.csv.

Next — Complete the frozen direct ordering and isolate single PSO effects in queued replay.

### 2026-12-15 18:07:58 · rt · Direct frozen controls and fresh payload coverage close the single-consumer sweep
Run python3 rt/scripts/indirect_fixed.py run full direct 0 and run full direct 1. Run python3 rt/scripts/indirect_summary.py run panels. Review rt/raw/placement/{coverage,summary,frozen}.csv.

Next — Verify crossover and per-class effects in the multiple-consumer queue before deciding whether any class rule is justified.

### 2026-12-15 18:08:38 · rt · Crossover rejects the apparent win in the combined one-class job
Run python3 rt/scripts/indirect_banks.py run msc and run direct then python3 rt/scripts/indirect_summary.py run queues. Reverse the PSO mapping and test identical banks, idle-only edits, all edits, and each active class in the four-class job. See rt/raw/placement/queues.csv.

Next — Run bash rt/scripts/indirect_audit.sh. Verify bank labels and new upstream revisions before recording conclusions.

### 2026-12-15 18:11:55 · rt · Indirect placement audit passed and recent PRs reviewed
Run bash rt/scripts/indirect_audit.sh. Retain rt/raw/placement/audit.log. Checked gh api repos/sahib453/WinMac/pulls by update time in replay/raw/pr-refresh-1808*.tsv and pr-review-1808.json. [189](https://github.com/sahib453/WinMac/pull/189) reuses encoders, [195](https://github.com/sahib453/WinMac/pull/195) specializes taps, [202](https://github.com/sahib453/WinMac/pull/202) initializes skipped ray activation and [207](https://github.com/sahib453/WinMac/pull/207) handles fully cached pipelines. All four replay heads remain unchanged.

Next — Return to AGX. Isolate lane-varying offsets and width in device loads using existing mem_case pairs, then test transfer against grouped Resolve reads.

### 2026-12-15 18:13:35 · agx · Grid coordinate vs index mode
python3 agx/scripts/lane_case.py run host initial. Four permutations of uint4 coordinates and a scalar read. Include separate strided and biased variants. See agx/raw/memory/grid-initial.csv and xyz-*.bin in agx/artifacts/memory.

Next — Force all three coordinates live before reading and isolate the selector by a compiler-emitted one-byte change.

### 2026-12-15 18:14:14 · agx · Stable selector witnesses from preloaded coordinates
python3 agx/scripts/lane_live.py run. Add either a 59-lane guard or an earlier output plus device-memory threadgroup barrier. Check agx/raw/memory/grid-pairs.csv.

Next — Predict the changed byte from the initial register writes only. Require exact donor and strict reload. Test alternate widths and destinations.

### 2026-12-15 18:14:58 · agx · A one-byte selector chooses the live address operand
python3 agx/scripts/lane_field.py run. Use initial grid-coordinate writes to predict byte 3 of the fourteen-byte scalar window before inspecting its target. Strict reload requires an exact synthetic donor. See agx/raw/memory/grid-index-swaps.csv and grid-scalar.csv.

Next — Hold the word read width fixed while changing vector stride and vice versa. Then test independent loaded indexes.

### 2026-12-15 18:15:59 · agx · Vector element width and scalar coalescing take different routes
python3 agx/scripts/lane_width.py run. Test typed uint, uint2 and uint4 inputs with only some channels used, plus scalar sequences. Keep the first coordinate write and its barrier. See agx/raw/memory/grid-width-windows.csv.

Next — Use direct vector witnesses for another selector substitution. Extend to a dependent read with a bounded data-driven index and measure the potential cross-over with load ordering.

### 2026-12-15 18:17:15 · agx · Stride, split boundaries and type 6 candidates
python3 agx/scripts/lane_shapes.py run typed hold fit. Compare a predicted alignment up to four words with 114 additional step and offset variants plus prior data. Inspect agx/raw/memory/grid-fit.csv, grid-typed-swaps.csv and ds4-32-397.*.

Next — Predeclare wider stride edge cases with a prediction CSV. Extract FlatBuffer literals by table path, then test exact metadata-only donor substitutions.

### 2026-12-15 18:17:46 · agx · Precompiled holdout predictions for stride grouping
python3 agx/scripts/lane_predict.py run plan. Commit to grouping four adjacent uint accesses by position divided by the low bit of a nonzero stride. Plan agx/raw/memory/grid-plan.csv SHA-256 8e1ac67e9b8cf7872561508b1167d1544c3a09b1f12032aed0b879d63465111e saved before compiling any of its 258 cases.

Next — Run python3 agx/scripts/lane_predict.py run test and retain any counterexamples.

### 2026-12-15 18:18:29 · agx · Blind scalar grouping matches 258 of 258
Run python3 agx/scripts/lane_predict.py run test. Confirm agx/raw/memory/grid-plan.csv hash and compare grid-blind-result.csv. Output and archive digests in grid-blind.csv.

Next — Test metadata literal ownership by moving one selected group to a distinct word offset. Parse table 0 field 13 by FlatBuffer offsets.

### 2026-12-15 18:19:43 · agx · Relocating a read group through compute field 13
python3 agx/scripts/lane_pool.py run catalog build inspect test. The private compiler test shifts one contiguous group by +64 or +1024 words. Inspect grid-literals.csv, grid-pool-matches.csv and grid-pool-swaps.csv under agx/raw/memory.

Next — Keep the first base lower than the second when moving it. Check whether order explains missed isolates. Use the verified mapping on indirect-index forms and Resolve controls.

### 2026-12-15 18:20:16 · agx · Moving the first read earlier isolates fourteen additional literals
python3 agx/scripts/lane_order.py run. Pair +64 and −64 on the initial group of every multi-group control, using grid-order-comparison.csv and grid-order-swaps.csv.

Next — Use dependent indexes through bounded byte views and packed scalar controls to test the counterexample to idx_mode with address data loaded by the GPU.

### 2026-12-15 18:21:28 · agx · Dependent address controls with bounded permutation buffers
python3 agx/scripts/lane_depend.py run. Two seeded permutations on 16,384 entries are checked before any invocation. Repeated reads from one to sixteen hops, padded and scalar results plus three independently loaded indexes. grid-chase.csv and grid-chase-pairs.csv.

Next — Predict from the high nibble of each producer and force all three inputs into a single uint4 load to separate a selector from the 0x20 tail.

### 2026-12-15 18:22:14 · agx · Preceding read positions predict the consumer index
python3 agx/scripts/lane_chain.py run vectors scalars. Compute registers directly from three producer high nibbles, with a guard or device barrier. Compare vector producer pairs under grid-vector-pairs.csv.

Next — Predict uint4 selector from its destination plus channel. Follow with AIR controls to identify why the native Resolve signatures differ from the simple stride rule.

### 2026-12-15 18:22:49 · agx · Dependent vector data with 0x20 fixed
python3 agx/scripts/lane_packed.py run. Project producer destination plus channel into byte 3. Check the seven chain lengths up to sixteen represented in grid-chain-count.csv and the new grid-packed-swaps.csv.

Next — Compare exact spans and fields against the saved G17g database. Audit synthetic coverage and write a reproducible note before intact Resolve transfer.

### 2026-12-15 18:24:42 · agx · Read-window recognizer and G17g comparison audited
python3 agx/scripts/lane_audit.py run. Run bash agx/scripts/lane_audit.sh offline. Each device_window.py detection has six field corruptions, a truncation and an odd-address rejection. Decoder revision and records are in grid-audit.log and grid-g17g.csv.

Next — Write the local reproduction note and test scope, then correlate the actual five Resolve row loops with controlled alignments.

### 2026-12-15 18:26:30 · agx · Five candidate backward spans in intact 8c99
Read the existing air/raw/loop/row/anchors.csv, use row_singles.distance.offsets on the control archive and inspect each bounded window. Indexed byte pairs are in slot family 0x8c with low six bits of byte 2 equal to 3.

Next — Switch to AIR. Use controlled changes to the four adjacent addresses independently of the fifth. Match affected spans and run the diagnostic replay only on bounded synthetic inputs.

### 2026-12-15 18:27:48 · air · Separate displacement witnesses for first four and fifth read
python3 air/scripts/mark_row.py run intact build then native. Shift only the first four addresses (pN) or the fifth (qN) by four words at one site. Reassemble and strictly load ten pipelines, see air/raw/loop/mark/intact-markers-*.csv.

Next — Compare p and q directly on the other two sites, test new signed shifts and build independent observer references for output checks.

### 2026-12-15 18:29:56 · air · Observer block identity from literal salts
python3 air/scripts/mark_row.py run probe build then native. Map the five observer latches by their xor salts instead of assuming source order. Use air/raw/loop/mark/probe-markers-native.csv and observer/emit.csv.

Next — Patch only a private copy of the existing CPU interpreter at the matching original SSA reads. Confirm reference and observer traces agree and reproduce independent event digests.

### 2026-12-15 18:30:53 · air · Diagnostic reference failure caught before GPU comparison
Compile the independent offset-walk interpreter with python3 air/scripts/mark_cpu.py run. Test lit.tag.4 control, p0, p4, q0 and q4. The initial cpu-probe-* manifests in air/raw/loop/mark retain this failing test.

Next — Use the final observer .ssa to walk from each bitcast through extract to the raw read. Require an exact per-event address and value match on both CPU variants before GPU submission.

### 2026-12-15 18:31:47 · air · Independent altered-SSA and observer references agree
Run python3 air/scripts/mark_cpu.py run then python3 air/scripts/mark_trace.py run. Walk bitcast→extract→raw call for all 25 values, adjust each raw offset in an isolated checked CPU interpreter and reconstruct the per-lane hash directly from input.cfg. See air/raw/loop/mark/marks-events.csv.

Next — Submit intact and observer versions of all ten markers and the two controls on both inputs with strict archive hits. Confirm outputs byte for byte.

### 2026-12-15 18:32:30 · air · Forty-four exact diagnostic outputs and unique site localization
python3 air/scripts/mark_device.py run marks. The existing strict reuse host runs one library per expected output. Compare original and probe archive pairs and air/raw/loop/mark/marks-{events,gpu}.csv.

Next — Persist span deltas and offset encodings. Measure sensitivity to physically splitting the fourth word, then test whether the apparent four-way expansion respects loop metadata.

### 2026-12-15 18:33:36 · air · Held-out component displacements and exact loop-only variants
python3 air/scripts/mark_shapes.py run build intact probe and run cpu. Shift third or fourth component out of the vector, duplicate the third in place of the fourth, or reuse fourth for scale. Other libraries change only loop metadata on the five known backedges. See air/raw/loop/mark/components-events.csv.

Next — Complete strict pipeline capture, GPU execution of the four interventions and span comparison. Run a four-way replay for equivalent unroll hints.

### 2026-12-15 18:34:27 · air · Four-way expansion identified independently of AIR widths
python3 air/scripts/mark_shapes.py run native intact probe then run gpu. Inspect all five localized spans. Conditional branches are tagged with disable, two, four and eight. Device outputs for the component markers are in components-gpu.csv.

Next — Audit all displacement and grouping predictions. Use mark_hint.py to check hint-only performance with and without active rows.

### 2026-12-15 18:34:46 · air · The no-visit control tracks a small single-program unroll gain
python3 air/scripts/mark_hint.py run probe intact. Compare independent loop metadata suggestions to four, verifying the original native text first. See air/raw/loop/mark/hints-intact/changes.csv, both gpu.csv tables and hints.log.

Next — Finish byte audit and test whether the same hints transfer to the nineteen other coefficient programs, with active and inactive rows and equivalent controls.

### 2026-12-15 18:36:03 · air · Width checks localized by paired edits instead of whole-file scanning
python3 air/scripts/mark_layout.py run. See air/raw/loop/mark/{correspondence,sizes,windows}.csv. Compare intact against observer, all matched displacements and hint-only expansions. All-layer audit running via bash air/scripts/mark_audit.sh.

Next — Save the single-program milestone. A family-wide matcher should require the five offsets on the same expression and the 16,384 limit. Ignore specific parameter numbers.

### 2026-12-15 18:36:58 · air · Localized row-read study audited end to end
bash air/scripts/mark_audit.sh completed. See ROW-MAP.md and air/raw/loop/mark/audit.log. The ten pairs, 190 spans, 60 changed-address checks and 112 equivalent-hint checks are retained with their separate references.

Next — Extend loop hints to stock and guarded code across the twenty Resolve inputs. Keep active and inactive timings separate.

### 2026-12-15 18:38:37 · air · Equivalent metadata edits cover 198 backedges
Run python3 air/scripts/expand_build.py run plan then run once quad. The matcher requires five aligned loads, common offset source, three FMA calls and the loop guard. Check air/raw/loop/expand/plan.csv, once-ir.csv and quad-ir.csv.

Next — Capture the 78 new libraries. Reuse original and factor-four PSOs. Check matched span changes, group by base and decide whether the result holds for all programs.

### 2026-12-15 18:41:18 · air · All 198 backedge signatures respond to the same hint
Run python3 air/scripts/expand_native.py run native once quad then run compare and python3 air/scripts/expand_summary.py run native. Reuse retained first stock pair. See air/raw/loop/expand/spans.csv, difference.csv and native-once-quad.csv.

Next — Establish same-code control with expand_device.py run quad lit.fade.4, then compare actual disabled runs with the original in both library orders.

### 2026-12-15 18:41:39 · air · Equivalent expansion control in both orders
python3 air/scripts/expand_device.py run quad lit.fade.4. Replay active original and reassembled factor-four controls for both stock and guarded code. See air/raw/loop/expand/quad/lit.fade.4-pairs.csv and quad.log.

Next — Collect the once panel on all three inputs, compare directions and individual programs. Retain equal-code controls separately.

### 2026-12-15 18:42:18 · air · Active row transfer with disabled expansion
The first case of python3 air/scripts/expand_device.py run once lit.fade.4 lit-uneven late-uneven is complete. See air/raw/loop/expand/once/lit.fade.4-pairs.csv.

Next — Finish both controls with inactive rows. Recheck whether a policy is justified.

### 2026-12-15 18:43:09 · air · No blanket loop hint after the two zero-visit controls
Run python3 air/scripts/expand_device.py run once lit.fade.4 lit-uneven late-uneven, then python3 air/scripts/expand_summary.py run effects. See air/raw/loop/expand/summary.csv, programs.csv and per-input directories.

Next — Check the saved-data audit. Preserve controls and identified boundaries. Then isolate the base field with the existing variable-slot host.

### 2026-12-15 18:43:42 · air · Expansion audit completed
bash air/scripts/expand_audit.sh. Saved audit.log in air/raw/loop/expand and updated ROW-MAP.md. No modification to WinMac or the earlier replay helpers.

Next — Switch to AGX. Test whether the byte-1 descriptor is a Metal binding number or a position allocated by the backend. Reuse mem_bind and its bound offsets, then revisit the 198 matched spans.

### 2026-12-15 18:45:18 · agx · Sparse direct index and three live sources
python3 agx/scripts/base_case.py run. Use the retained variable binding host with per-slot offsets and an unchanged output slot. Compare all seven slots and reversed declarations for five three-source layouts. Tables in agx/raw/memory/base-{direct,mixed,details}.csv.

Next — Require complete donor equality. Test independent one-byte changes in the main and metadata, then predict both on new sparse layouts.

### 2026-12-15 18:46:08 · agx · Separate metadata remapping from selecting a live base
python3 agx/scripts/base_parse.py run. For one varying input at slots 2…29 use the field 4 entry. With three simultaneously live buffers change only byte 1 of the late read. See agx/raw/memory/base-remap.csv and base-select.csv.

Next — Test sparse and live-rank predictions on unobserved layouts. Use existing indirect-buffer infrastructure to track the address across the constant program.

### 2026-12-15 18:46:40 · agx · Predict sparse active bases before observing new kernels
python3 agx/scripts/base_hold.py run plan. Saved agx/raw/memory/base-plan.csv with digest 6cbf6c1a29f36571987e9c89451bb27c6c6db668dc43887567ce5aabb3262c82. Change live buffer count and declaration order or add unused arguments.

Next — Compile, check table predictions and locate late load and store. Test reloading with address selection alone on multi-input donors.

### 2026-12-15 18:47:40 · agx · Live-rank rule passes the 61-layout holdout
python3 agx/scripts/base_hold.py run compile review then python3 agx/scripts/base_verify.py run. Every layout uses a late dependent choice after a device barrier. Inspect agx/raw/memory/base-{observed,check,hold-swaps}.csv.

Next — Use bank_heap synthetic pointer input for a second level of indirection. Compare constant and device tables with the same loaded source, then reconstruct the rank across layouts.

### 2026-12-15 18:48:46 · agx · Constant table preload, device prefix and device main differ
python3 agx/scripts/base_indirect.py run. Use the existing heap host and a pointer at byte 4096 to read the same 64 lanes while adding zero to five direct inputs. Compare agx/raw/memory/base-indirect.csv and via-*.bin.

Next — Isolate the synchronization condition and test type 3 base displacement plus the indirect record against exact compiled donors.

### 2026-12-15 18:49:46 · agx · Any tested intervening barrier displaces a device-table prefix read
python3 agx/scripts/base_bar.py run build inspect test. Compare no barrier, workgroup mem_none, threadgroup, device and SIMD device scopes in four binding layouts. Use the existing via-d/c records for the overlap. See base-bar.csv and base-cross.csv.

Next — Inspect the embedded AIR on each mode to distinguish frontend duplicate pointer reads from changes by the final compiler. Test reuse through a local SSA pointer.

### 2026-12-15 18:50:43 · agx · Device table dereference duplicated before native compilation
Extract each original archive by bank_air.original. Compare viaplain-d-0-0.ll to vianone, viatg, viadev and viasimd at the same layout. The device arguments retain nocapture readonly and air-buffer-no-alias.

Next — Compare the local MSL pointer and a controlled AIR edit with both original programs using identical inputs.

### 2026-12-15 18:51:15 · agx · Explicit pointer reuse removes a load without restoring prefix placement
python3 agx/scripts/base_alias.py run. Compare 56 archived AIR libraries on four layouts. The saved table agx/raw/memory/base-alias.csv ties pointer counts to the output hashes, scope and native forms.

Next — Switch to an isolated AIR descriptor experiment. Use the original heap host and the runtime container adapter. Test explicit SSA reuse, GVN with and without a valid invariant, and timing with separate outputs for every lane.

### 2026-12-15 18:52:53 · air · An invariant enables ordinary GVN across a barrier
python3 air/scripts/table_ir.py run passes build. Read AIR embedded in sixteen synthetic Metal archives and retain all 192 pass outputs and 80 controlled reconstructions under air/{raw,artifacts}/table. Review [invariant.load semantics](https://llvm.org/docs/LangRef.html#invariant-load-metadata).

Next — Load and execute each rebuilt library twice using the heap probe. Test whether an invariant without an explicit pass changes the backend and time the surviving variants.

### 2026-12-15 18:53:44 · air · Invariant alone changes the final compiler output
python3 air/scripts/table_launch.py run. Reuse the library and heap host adapters, compare all 80 pipeline archives to their MSL controls. See air/raw/table/results.csv.

Next — Create repeated read-only pointer access panels with one writer per lane. Use the existing broadcast counter host, strict archive lookup, reversed library order and a guarded CPU digest.

### 2026-12-15 18:54:59 · air · Repeated descriptor reads do not reproduce identical mains
python3 air/scripts/table_repeat.py run source ir load. Build 2, 8 or 24 unrolled reads, four fence types, immutable state and one writer per lane. Retain all 48 original or annotated PSOs, 96 outputs and native hashes under air/{artifacts,raw}/table/.

Next — Use the previous ordered counter host and independently reversed panels. Report whether saved descriptor reads affect latency under each barrier type and validate with a broadened local width check.

### 2026-12-15 18:55:55 · air · Repeated immutable-table loads have real GPU cost
python3 air/scripts/table_clock.py run build, then run 4096 512. The timestamp host rotates four arms in each order for 12 trials at 64 lanes per group. First trial excluded. Full CPU output and 64 guard checks for each dispatch, timing.csv files under air/raw/table/times and raw summary in timing.log.

Next — Validate the native window series. Search actual MSC and direct AIR for the same dataflow across barriers before considering a compiler recommendation.

### 2026-12-15 18:58:24 · air · Broader width check works on repeated table kernels
python3 air/scripts/table_native.py run. Scan aligned candidates in 48 retained mains allowing nonzero high bits of byte 2. Count pointer, indexed payload and direct payload candidates separately against known operations. Join both timing orders into effects.csv.

Next — Compare actual Resolve operand positions to direct slots, then inventory AS1 and AS2 loads across MSC libraries.

### 2026-12-15 18:59:05 · agx · Sparse slot model stops at real nested reads
python3 agx/scripts/base_rt.py run. Join the 198 original loop spans against their own 40 metadata records. bash agx/scripts/base_audit.sh and bash air/scripts/table_audit.sh verified retained evidence.

Next — Document bounded result and measure prevalence of barrier-crossing pointer reloads in WinMac.

### 2026-12-15 19:00:16 · air · Reproduction scripts and bounded conclusions saved
Read RESOURCE-BASE.md and INVARIANT.md. The paired audits complete with the saved artifacts. 61 blind predictions, 169 donor controls and four arms of ordered repeated loads.

Next — Inventory real MSC outputs and barriers. Only consider invariant loads on provably stable fields.

### 2026-12-15 19:03:18 · air · Full reference DXIL cohort rebuilt
Run cargo build --locked --offline --release -p winmac-shader --example vote_emit in msc/artifacts/vote then python3 air/scripts/corpus_make.py run and python3 air/scripts/corpus_convert.py run build. Bare vote_emit with all STUDY variables removed. Exact DXIL SHA256 selects reuse in plan.csv.

Next — Inspect conversion log and type-preserving disassembly. Scan all pointer loads and barrier separations.

### 2026-12-15 19:04:54 · air · MSC conversion and direct pointer census
python3 air/scripts/corpus_convert.py run convert and python3 air/scripts/corpus_scan.py run control direct. Driver configuration Apple10 flags 0x696 for all 550 fresh conversions. Reuse plan includes 129 exact RT matches with exceptions 776d and 8bbc. Scan compares typed operands by SSA identity and local expression shape.

Next — Finish typed verification and full MSC scan. Investigate the two Gather profile differences and scalar or indirect alternatives.

### 2026-12-15 19:05:35 · air · Census rejects AS1 table reload as a broad WinMac target
air/scripts/py air/scripts/corpus_text.py run and python3 air/scripts/corpus_scan.py run msc. Verify LLVM 14 in per-module contexts, compare raw and normalized local address expressions. All 770 modules disassembled, 549251 loads and 9020 barriers across 166 modules.

Next — Measure the fate of structurally repeated AS2 accesses in real MSC code. Focus on HairOnly, programs with a barrier and both Gather profiles.

### 2026-12-15 19:07:02 · air · EarlyCSE recovers the same AIR load counts with or without a promise
python3 air/scripts/corpus_roots.py run prepare pilot. Derive fields only by direct casts and address arithmetic from read-only indirect-buffer metadata. Skip loads through unknown pointers. Seven real MSC libraries, identity, annotated and four Apple pass variants. CPU verification first.

Next — Compare native archives independently of IR and expand the control to the remaining 37 inputs.

### 2026-12-15 19:07:33 · air · Two large programs gain a further three AIR pointer CSEs
python3 air/scripts/corpus_roots.py run others. Compare EarlyCSE with MemorySSA on the other 37 programs with and without the AS2 flags. Hold the DXIL, ABI and synchronization constant.

Next — Check strict archives and identify the six fields. Inspect provenance and available bindings before dispatch.

### 2026-12-15 19:09:03 · air · Apple MemorySSA budget explains the six extra handles
python3 air/scripts/corpus_cap.py run. Sweep -earlycse-mssa-optimization-cap=0,1,128,500,65536 with no new assumptions. Match functions after stripping just the added invariant annotation. See correlated.csv and caps.csv.

Next — Capture the cap-only controls, compare with ordinary CSE and flags. Check distinct native results on safe replay layouts.

### 2026-12-15 19:10:25 · air · Cap sensitivity disappears on Gather and both Resolve paths
python3 air/scripts/corpus_budget.py run pilot build. Reuse existing Apple EarlyCSE archives where possible. Six source libraries, no invariant annotations, caps 0, 500 and 65536.

Next — Reuse identical libraries for native comparisons. Test whether the 304-load Resolve reduction matters at 256 groups, with two orders on existing active and inactive inputs.

### 2026-12-15 19:11:27 · air · 197 strict Metal pipelines reject the proposed table edit
python3 air/scripts/corpus_native.py run pilot others and python3 air/scripts/corpus_review.py run. Compare main, prefix, metadata and relocations for all 44 original, flagged, CSE and flagged+CSE cases with identity and GVN controls on seven.

Next — Check unannotated cap controls and replay physically changed code. Stop working on invariant annotations for this ABI.

### 2026-12-15 19:12:20 · air · Native cap controls and four-library Resolve replay
python3 air/scripts/corpus_budget.py run pilot native and python3 air/scripts/corpus_device.py run pilot lit.fade.4 lit-uneven late-uneven. Exact digest reuse for identical files. Resolve trials reuse the prefix host, strict library archives, 1 and 256 groups, forward and reversed rotating four-arm panels.

Next — Check the other 19 admitted Resolve programs with only the single unannotated 500-pass treatment, avoiding duplicate cap work.

### 2026-12-15 19:13:10 · air · Matched structural reduction across 19 more Resolve pairs
python3 air/scripts/corpus_budget.py run panel build. Only the original and ordinary EarlyCSE with MemorySSA at 500. Reuse stock and guarded prefix libraries and preserve their bytecode digests.

Next — Strict PSO and device test via corpus_budget.py run panel native and corpus_device.py run panel lit.fade.4 lit-uneven late-uneven. Analyze interaction and identify outliers.

### 2026-12-15 19:14:40 · air · Zero unchanged mains among 38 additional Resolve controls
python3 air/scripts/corpus_budget.py run panel native. Use the exact archived stock and prefix inputs for all comparisons, compile just one new treatment for each. See air/raw/corpus/budget/panel-native.csv.

Next — Device replay is in progress in session 97896. Inspect the paired results, review corpus_transfer.py run and audit. Continue with the next independent question.

### 2026-12-15 19:16:32 · air · Resolve transfer does not support ordinary MemorySSA cleanup
python3 air/scripts/corpus_device.py run panel lit.fade.4 lit-uneven late-uneven then python3 air/scripts/corpus_transfer.py run. A summary string-to-int issue was fixed before reporting. Retain 120 paired program/profile rows with both orders and all timing intervals.

Next — Join prior non-MemorySSA controls by exact library and compare load sites. Audit, save and switch directions.

### 2026-12-15 19:17:15 · air · Bitcode and typed text give equal IR with different files
python3 air/scripts/corpus_crossover.py run. Use previous rtcv non-MemorySSA EarlyCSE archives from the same 20 SHA-checked MSC inputs. Swap input forms between native bitcode and LLVM 14 text. Corrected lookup to use the actual rt/archive source path.

Next — Check native equivalence and container details of the 40 crossovers before attributing the change to the pass.

### 2026-12-15 19:18:49 · air · Text use order changes bitcode size but no tested native text
python3 air/scripts/corpus_crossnative.py run and python3 air/scripts/corpus_uselist.py run. Compare strict archives at fixed pass for both input forms, sum llvm-bcanalyzer block sizes, toggle -preserve-bc-uselistorder on 8c99.

Next — Run the complete saved-evidence audit, finish CORPUS.md and commit. Next direction will investigate a serialized library and native archive priority using own synthetic kernels.

### 2026-12-15 19:19:38 · air · Matched compute study saved and converter research refreshed
See CORPUS.md. gh api repos/sahib453/WinMac/pulls sorted by updated, and individual public /pulls/91, 209, 210 and 210/files summaries at replay/raw/pr-*-1913.json and pr-refresh-1913.tsv. Built a complete audit at air/scripts/corpus_audit.sh.

Next — After the corpus audit, test library versus archive priority on the earlier reduced ballot family. Use fresh standalone processes and distinguish native from embedded AIR without any game artifacts.

### 2026-12-15 19:20:13 · air · Complete descriptor and pass audit verified
bash air/scripts/corpus_audit.sh > air/raw/corpus/audit.log. All original data and fresh results rechecked. CORPUS.md and the index link the evidence.

Next — Switch to agx. Test archive-as-library semantics from PR 210 against the existing rsum, rmin and rmax donors and isolate external sampler relocations.

### 2026-12-15 19:21:50 · agx · Runtime archive contains two MTLB variants for this function
python3 agx/scripts/library_path.py run build. Reuse tt_identity and probe.m, all nine known 74-byte reduction mains. Classify the runtime, metal-tt packaged and thin archives, including the exact BC wrapper bytes.

Next — Use library_path.py run first to compare URL and data, implicit, strict and newly recorded pipelines. Fresh process per test.

### 2026-12-15 19:22:21 · agx · Opening the runtime archive as a library runs the sum
python3 agx/scripts/library_path.py run first. 60 fresh processes cross newLibraryWithURL and newLibraryWithData, no attached archive, strict option and reserialization, with original plus two compiler-generated one-byte donors. Fixed an initial variable collision in the build inventory.

Next — Attach matching and mismatched descriptor archives. Cross conflicting native selections in the same descriptor with the original and changed archives as library inputs.

### 2026-12-15 19:23:11 · agx · Archive matching beats the embedded library body
python3 agx/scripts/library_priority.py run controls pairs. Test single and conflicting binaryArchives with sum AIR in the separately opened library. Use the original, packaged or thin matching native source, plus an original min archive with a different key as a negative.

Next — Reload the 24 reserialized bodies in independent processes as library and as explicit archive. Inspect which AIR wrappers and relocation records persist. Then isolate sampler symbols.

### 2026-12-15 19:23:53 · agx · Reserialization carries the matching compute object unchanged
python3 agx/scripts/library_reopen.py run. Parse all 24 newly saved archives, compare the complete inner Mach-O to the first matching source and reopen every distinct file by URL and as data in fresh processes.

Next — Investigate external sampler relocations on synthetic input textures. Require exact CPU controls and agreement with compiler-defined donors.

### 2026-12-15 19:25:21 · agx · Short MSL constant samplers have no text relocations
python3 agx/scripts/sampler_probe.py run build and run one two. Runtime MSL safe mode, one or two samplers over an RGBA16Float texture. Four address policies, two filters, 64 lanes, two data patterns, full output and guard verification on archive creation and strict reload.

Next — Test matched __GPU_LD_MD vs stats donors. Inspect AIR access modes for MSL vs MSC and determine how to generate the latter class on a minimal synthetic program.

### 2026-12-15 19:26:38 · agx · Loader metadata controls constant sampling with fixed native text
python3 agx/scripts/sampler_loader.py run loader stats. In standalone synthetic archives transfer the entire compiler-emitted __GPU_LD_MD of an equal-size donor. Keep text, root metadata, embedded AIR and source fixed. Use __GPU_STATS_MD as a negative control.

Next — Compare constant sampler addressing under direct texture binding vs 24-byte heap entries, explicit sampling vs .read. Test which variant creates the WinMac relocation family.

### 2026-12-15 19:27:50 · agx · Address and filter do not explain the sampler relocation gap
python3 agx/scripts/sampler_class.py run test. Test direct texture, constant and device 24-byte tables, fixed and varying indices. Compare explicit sampler policies, pixel or normalized coordinates, and read access on read or sample textures.

Next — Compare AIR version metadata, build a minimal read with the old intrinsic and identical tested ABI. Find a supported current-vs-old route.

### 2026-12-15 19:28:55 · agx · An offline target switch reproduces the old texture intrinsic
python3 agx/scripts/sampler_versions.py run host build. Use installed metal directly on PATH, xcrun metal wrapper failed to discover it. Compare Metal 3.2 targets macOS 15 and 26 plus Metal 4.0 at 26 for direct and two indirect layouts.

Next — Execute all profiles on the same host and compare sampler placement. If this is insufficient test the older AIR argument mode and heap flags.

### 2026-12-15 19:29:37 · agx · AIR read signature change alone leaves native code unchanged
python3 agx/scripts/sampler_versions.py run test. Test 36 offline libraries with the same texture host. Reinspect 44 original MSC archives for candidate interactions.

Next — Add a real sampler state as direct input or argument-buffer ID with simultaneous read or constexpr sampler access. Keep all results observable.

### 2026-12-15 19:30:54 · agx · A heap sampler reproduces the WinMac text relocation
python3 agx/scripts/sampler_mix.py run host pilot. Runtime sampler input uses a direct Metal slot, fixed table field or lane-indexed table field with the same 24-byte layout. Keep both texture operations and every output live. Three independent texture bindings crossed with read, normalized and pixel sample operations.

Next — Keep two constant sampler states live alongside one table sampler. Isolate the Mach-O relocation index using a compiler-emitted reference donor. Verify record effects under strict reloads.

### 2026-12-15 19:32:04 · agx · Two live sampler constants yield exactly two external references
python3 agx/scripts/sampler_pair.py run. Compile both orders and two reuse controls for three sampler pairs, two texture layouts and two dynamic sampler bindings. Inspect main, prefix, metadata and relocation records.

Next — Transfer only the two record indices from the opposite-order donor. Separately transfer loader metadata, then both. Validate with fresh strict reloads for both texture patterns.

### 2026-12-15 19:34:40 · agx · Sampler selection follows external relocation indices
python3 agx/scripts/sampler_reloc.py run. Transfer only the two 8-bit symbol references from opposite-order synthetic donors, only the loader metadata or both. Fresh strict dispatch against two CPU patterns per arm. Raw in agx/raw/library/sampler/relocation*.

Next — Change only one valid reference per synthetic archive to test site and reuse relationships. Compare with native WinMac references.

### 2026-12-15 19:35:42 · agx · Single-symbol substitutions verify sampler reuse
python3 agx/scripts/sampler_single.py run. Read sampler state from each AIR constant at the actual call, predict the external name by setting bit 63 and replace a single index byte with the other live symbol in our two- or three-read test. Compare full GPU output including unused guards. See agx/raw/library/sampler/one-ref.csv.

Next — Cross-check mixed sampler hypothesis against WinMac compute archives and AIR. Use established PSO harness and exact library hashes.

### 2026-12-15 19:37:18 · agx · Freeze mixed sampler prediction on 770 MSC inputs
python3 agx/scripts/sampler_census.py run plan dims. Hash-match existing archives. For each MSC entry predict the read-sampler external symbol if ordinary texture reads and runtime samples, compare samples or gathers coexist. Exclude buffer reads. Record DXIL shape for missing archival controls.

Next — Run python3 agx/scripts/sampler_census.py run native once, then compare symbol records with fixed predictions.

### 2026-12-15 19:39:23 · agx · One mixed sampler counterexample suggests texture atomics
python3 agx/scripts/sampler_readback.py run second reuse. Inspect 252 existing hashes. First rule misses 2cc4c197ee29e291 with gathers plus two atomic texture OR calls and no reads. Add atomic texture calls to the prediction while 515 new strict PSOs are still being built. Save both in agx/raw/library/census/second.csv before opening any new results.

Next — Keep the original native session running. Compile a separate tiny texture-atomic control and test its CPU output. Score the saved predictions on new once native finishes.

### 2026-12-15 19:43:04 · agx · 515 additional strict archives reveal 18 texture-buffer exceptions
python3 agx/scripts/sampler_census.py run native then python3 agx/scripts/sampler_readback.py run new. All 515 distinct missing libraries compiled, no dispatch or refusal. A score file name collided with new.csv, the integrity check prevented replacement. The corrected writer uses new-scores.csv.

Next — Run independent atomic and buffer controls. Then compare constant encoding at actual marked sites. Keep these controls separate from compile-only corpus.

### 2026-12-15 19:43:34 · agx · Standalone texture atomics reproduce the sampler symbol
python3 agx/scripts/sampler_atomic.py run build test. Sweep slot, fixed heap and indexed sampler with regular sample or gather. Add R32Uint texture read, write, atomic fetch OR/add/min/max, atomic load/store or no operation. Check original and strict reload against CPU previous value and texture readback on two inputs.

Next — Use a buffer texture paired against a raw buffer and a write-only view. Run the planned wide literal calibration to compare with relocation windows.

### 2026-12-15 19:44:01 · agx · Wide constants share the relocation prefix pattern
python3 agx/scripts/literal_probe.py run. Reuse the 64-thread feasibility harness for uint constants, paired stores and three arithmetic uses. Check both write and strict reload against all CPU words and guards.

Next — Run a 32-bit basis sweep on one store, then make held-out whole-body predictions for two other templates. Also validate buffer-texture controls separately.

### 2026-12-15 19:44:46 · agx · All 32 immediate bits map independently
python3 agx/scripts/literal_basis.py run. Toggle one bit of 0x24861357 at a time in the single uint store, measure the XOR of each whole main, check outputs at archive creation and strict reload. Save agx/raw/library/literal/mapping.csv.

Next — Freeze this map for blind predictions on other constants and layouts. Verify the buffer read controls now.

### 2026-12-15 19:45:16 · agx · Buffer texture reads account for all remaining exceptions
python3 agx/scripts/sampler_buffer.py run build test. Compare R32Uint buffer texture reads and writes with direct device uint pointer accesses to the same layout. Bind only one view. Validate 64 uint memory values and 64 companion sample or gather results plus untouched bytes, for two inputs and fresh reload.

Next — Predict fresh large constants in three store templates and execute selected replacements. Assess literal positions in the 4,016 external windows.

### 2026-12-15 19:46:12 · agx · Held-out G17S wide constant predictions and execution
python3 agx/scripts/literal_codec.py run predict then python3 agx/scripts/literal_codec.py run held verify. Freeze 36 whole-main and result digests before compiling 12 unseen values in three contexts. Replace only mapped bits in the seed synthetic main after exact donor match, then strict reload.

Next — Test how the provisional literal bits at actual external sites interact with the separate record indices. Restrict to valid live states in synthetic controls.

### 2026-12-15 19:47:13 · agx · The apparent immediates enumerate live constant samplers
python3 agx/scripts/sampler_active.py run. Extend the pair kernels to four, five, seven or eight distinct live samplers and three source orders alongside a runtime sampler. Record actual external symbols and apparent literals for every relocation.

Next — Use exact matched compiler words from the same fixed form and another live value. Change only that provisional field, only the external symbol or both.

### 2026-12-15 19:48:19 · agx · External symbols override provisional constants in 342 crossed tests
python3 agx/scripts/sampler_link.py run. Cross an exact 8-byte compiler donor from another live value at a matching fixed pattern with a separate index from the same synthetic object. One example per fixed pattern, source number and destination number. Two textures, one dynamic sampler result, guarded outputs, strict load in a new process.

Next — Score public decoder lengths and joined evidence. Probe whether a safe shader can report its own relocated sampler value through an ordinary output, compared with Metal sampler identifiers.

### 2026-12-15 19:48:55 · agx · Pinned decoder undercounts every tested large literal
python3 agx/scripts/sampler_score.py run. Join both populations with the plans and re-read each site. Call isadb.decode_one at the anchored byte offset for every relocation and all 74 compiled wide literals. Check linked and integer controls.

Next — Try a legal direct shader view of a sampler as a value with normal documented state IDs as a reference. Reuse linked controls if values are observable.

### 2026-12-15 19:49:34 · agx · MSL rejects a scalar bitcast of a sampler
python3 agx/scripts/sampler_values.py run. Keep two live compile-time states and one runtime sampler with actual sample uses. Try writing their representation to the output tail via as_type<ulong> under Metal 4.0, using a normal offline compile.

Next — Test a typed sampler destination in an ordinary argument buffer. Observe only synthetic sampler identifiers and texture outputs.

### 2026-12-15 19:50:03 · agx · Typed sampler output is expressible in Metal
python3 agx/scripts/sampler_output.py run. Replace each rejected scalar cast by assignment to a sampler member of a device Report array at buffer 5. Compile with the same source and targets, extract accompanying AIR.

Next — Bind a dedicated result buffer, retain all existing image checks and compare with live MTLSamplerState identifiers. Change allocation order before PSO creation.

### 2026-12-15 19:51:22 · agx · The same archived shader emits different sampler identifiers
python3 agx/scripts/sampler_ids.py run build test. Keep N independent samplers alive before loading an offline library and serializing or strictly reloading the identical PSO. Store 3 typed sampler values per input to a separate guarded argument buffer. Read two complete textures and compare with runtime IDs. See agx/raw/library/sampler/report.csv.

Next — Separate changes before and after library, archive and PSO creation. Cross number-only and symbol-only substitutions with ID measurements across the 127 boundary.

### 2026-12-15 19:52:14 · agx · Strict reload assigns observed IDs at PSO creation
python3 agx/scripts/sampler_phases.py run build test. Move creation of 9 or 126 other live samplers across seven positions relative to library, function, archive, command queue, PSO and runtime sampler creation. Fresh strict reloads, two sampler binding modes.

Next — Measure crossed index and provisional substitutions at the 127 boundary while storing IDs and pixels. Model only known words at validated offsets.

### 2026-12-15 19:52:59 · agx · Predicted IDs and pixels across a split literal boundary
python3 agx/scripts/sampler_cross_ids.py run. In both typed kernels, test unmodified state, paired provisional value flips, either single symbol, both symbols and both changes with eight live allocation counts. Validate typed observations, actual sample outputs, runtime reference and all guards.

Next — Compare modeled bytes to ordinary synthetic literal donor bodies across this boundary. Retain the distinction from actual linked executable byte access. Audit and document.

### 2026-12-15 19:53:57 · agx · Independent ordinary uint stores reach both fixed forms
python3 agx/scripts/literal_model.py run. Generate 3 through 8 independent uint outputs in the feasibility host, vary one high constant, run 12 programs across write and strict reload, and scan their mains for exact per-component large values under the earlier map.

Next — Apply each distinct modeled small value to a matching standalone uint store, verify all words, then compare runtime capture artifacts for two observed ID triples.

### 2026-12-15 19:54:39 · agx · All 24 modeled small words execute in a plain store
python3 agx/scripts/literal_component.py run. First substitute a unique large value in every one of 66 sites. Then apply all 24 distinct 8-byte words predicted from the sampler outputs at components 0 or 4 in the five-integer kernel, leaving every other bit unchanged.

Next — Capture the two-ID synthetic dispatch in a fresh process after strict pipeline creation. Search for the complete candidate, the original archive and invariant fragments and positive controls. Do not search unrelated files.

### 2026-12-15 19:55:48 · agx · Strict capture after pipeline creation succeeds
python3 agx/scripts/sampler_trace.py run strict build 0. Enable Metal capture, keep required explicit archive hits, start recording only after strict PSO creation and binding resources, and save the complete standalone trace and outputs. No game data used.

Next — Capture another live state count and an actual name swap. Check complete models and invariant fragments across all streams including positive controls.

### 2026-12-15 19:56:05 · agx · Strict GPU traces record known symbol-swapped executions
python3 agx/scripts/sampler_trace.py run strict 126 and python3 agx/scripts/sampler_trace.py run swap 0 126. Same library, controls loaded as explicit archives with capture after creation. Validate all outputs including runtime sampler.

Next — Search all trace bytes, fully inflate all store streams, require original inputs as positive controls and distinguish linked-byte hypotheses from archived text.

### 2026-12-15 19:56:46 · agx · No native 16-byte fragment found despite complete trace store coverage
python3 agx/scripts/sampler_trace_scan.py run. Fully decompress the 380 consecutive zlib streams in all four standalone captures. Search the 40 raw files and inflated blocks for exact sources, images, sampler table, archive, original and modeled main, including all aligned 16-byte windows. See agx/raw/library/traces/blocks.csv and hits.csv.

Next — Audit all preserved fixtures and checks. Document the native selection and sampler evidence. Then test direct sampler slots on actual MSC libraries with the existing offline replay.

### 2026-12-15 19:58:05 · agx · Archive and relocation evidence audit passed
bash agx/scripts/library_audit.sh audit. Regenerate expected inputs, compare original library hashes, full saved results and CPU reference checks, archived symbols, modeled word swaps and trace scans without dispatch. Audit log in agx/raw/library/full-audit.log.

Next — Finish linking the reproduction notes, commit source-only checkpoint, then adapt an isolated lighting replay runner for a slot intervention.

### 2026-12-15 19:59:07 · agx · Selection, sampler references, wide literals and trace boundary checkpoint
Saved LIBRARY.md, SAMPLERS.md, POSTLINK.md, the grouped reproduction driver, per-file captures and score tables. The retained-data audit passed. Check git status before committing notes and experimental sources.

Next — Switch to AIR and existing lighting replay. Prove fixed sampler offsets from AIR. Build reversible slot bindings as a private ABI experiment, preserve the original heap for controls, then measure using equivalent host sampler objects. No runtime edits.

### 2026-12-15 20:01:08 · air · Verified fixed bindings for 73 and 95 sampler uses
python3 air/scripts/slot_lighting.py run. Walk typed AIR from every sampler operand through field 0 of a 24-byte record and the table pointer at root byte 40. For three private lighting fixtures append four sampler arguments and metadata to the MSC entry. Apply DCE and verify alongside untouched and DCE-only controls. Save the reconstructed library and both IRs.

Next — Build all strict PSOs, inspect native main, metadata and relocation deltas. Retain the original runner and build a private PR71 adapter for direct slots.

### 2026-12-15 20:01:59 · air · The mixed sampler rule transfers to three MSC lighting objects
python3 air/scripts/slot_native.py run lighting. Create strict PSOs matching PR71 threadgroup requirements, extract and compare paired compute sections, loader records and frame candidates. Keep PSO data separate from the forthcoming replay artifacts.

Next — Run a private PR71 replay with slot and heap simultaneously bound to the same objects. Check original vs retained upstream planes even on reversed comparisons.

### 2026-12-15 20:02:28 · air · Private slot runner built from the retained PR71 tool
python3 air/scripts/slot_host.py run. Copy the retained replay tools, unmodified driving script and six existing synthetic fixtures. The only source delta binds the four existing MTLSamplerState objects at indices 0 through 3 in addition to their existing table entries. Retain the original host and artifacts.

Next — Run a short original-to-slot pilot for center and multi. Require all existing checks and compare the files with earlier full results.

### 2026-12-15 20:03:21 · air · Direct sampler slots pass single and multi-light replay
python3 air/scripts/slot_run.py run pilot. Reuse unmodified driving script, eight samples after warmups per path and per case, equal fixtures and host states, upstream lighting checks and retained reference files for center and multi. Raw reports and bytes in air/raw/slots/runs/pilot.

Next — Run 96 samples in each order across six HairOnly fixtures, the second vote layout and NoHair. Then compare constexpr state and direct graph if justified.

### 2026-12-15 20:04:13 · air · Thirteen forward slot comparisons preserve reference planes
python3 air/scripts/slot_run.py run first second. First set completed and validated by the original auditor. Record every 96-sample timing array, report and both canonical planes in air/raw/slots/runs. Reverse order underway in the same process.

Next — Complete the existing reverse pass without launching another process. Compare with the first set, then check stronger sampler specialization using compile-time states under fixture-only assumptions.

### 2026-12-15 20:04:45 · air · Removing all lighting sampler relocations gives no useful gain
python3 air/scripts/slot_run.py run first second finished. Compare 96 samples per path and 13 cases in both orders. Check normalized masks against saved original files and upstream controls. See air/raw/slots/{first,second}-timings.csv including paired ratios.

Next — Test fixed constexpr sampler constants from matching Metal 3.2 compiler state under the exact replay descriptors. Include direct graph controls and check effect of resource format decisions on the more heavily typed RT families.

### 2026-12-15 20:05:36 · air · Fixture-constant sampler AIR passes verification
python3 air/scripts/slot_static.py run. Compile air/src/slot_states.metal with Metal 3.2 targeting macOS 15. Extract compiler state declarations and sampler metadata for the four actual lighting descriptors. Insert typed bitcasts at verified uses in all three MSC fixtures, DCE and verify. Constants and hashes at air/raw/slots/constants.csv.

Next — Create strict native controls, then replay against the original on all synthetic cases in forward and reversed order.

### 2026-12-15 20:06:21 · air · Static and direct-slot PSOs differ at one byte per sample call
python3 air/scripts/slot_native.py run static. Compare the new strict PSOs against prior slot objects in the same three programs. Inspect prefix, metadata, main and per-byte changes.

Next — Run static replay and reverse the argument order as a separate control. Then test the hypothesized selector in small independent MSL programs, without patching WinMac artifacts.

### 2026-12-15 20:07:22 · air · All static sampler forward fixtures pass
python3 air/scripts/slot_more.py run static msc 88. The forward half and independent checks are complete. Keep the existing reverse run. Compare original and static arrays and slot-vs-static native differences.

Next — Change metadata list order and constant definition order separately while preserving actual binding semantics. Check full-body identity to the direct-slot candidate and test the selector in synthetic code.

### 2026-12-15 20:07:55 · air · Lighting sampler constants provide no convincing benefit
Run completed for python3 air/scripts/slot_more.py run static msc 88 across 18 cases. Reverse checks cover full and multi for both variants and empty NoHair. python3 air/scripts/slot_order.py run build prepared nine order controls without changing any source use.

Next — Inspect native state-order controls and replay a version matching direct slot order exactly. Confirm native selection with controlled substitutions only on synthetic fixtures.

### 2026-12-15 20:08:28 · air · AIR sampler list order controls 241 apparent native operands
python3 air/scripts/slot_order.py run native check. Compare three combinations of declaration and named-list order with the original static and dynamic slot controls in three programs. Record changed PCs, bytes and complete code hashes in air/raw/slots/{lighting-sites,order-checks}.csv.

Next — Replay ordered constants vs dynamic slot programs with identical native text. Verify that reordering does not change any observed pixel. Test independent direct graph entry slots.

### 2026-12-15 20:09:33 · air · Identical direct and static native bodies retain lighting output
python3 air/scripts/slot_more.py run list slots 16. Run slot arguments vs reordered constants in both orders on active full and multi, simple NoHair, and forward-only secondary fixtures. Existing PR71 checks, retained original hashes and full payload comparisons.

Next — Checkpoint the lighting AIR data. Investigate the low four bits and operation class of the sample windows with independent MSL kernels. Then compare the direct backend and selected RT programs.

### 2026-12-15 20:10:15 · air · Replay archives retain code but differ in non-code sections
python3 air/scripts/slot_evidence.py run. Re-extract the 12 final replay archives and join each to its own standalone strict PSO. Join paired ratios and canonical plane hashes from the measurement tables.

Next — Run the complete local audit. Preserve the no-gain result and metadata-order control, then transfer the operand finding to the native fixtures.

### 2026-12-15 20:11:06 · air · Private lighting binding study audited and linked
bash air/scripts/slot_audit.sh. Validate the AIR adaptation, private replay source hashes, independent controls, time arrays, all 64 paired reports and full saved planes. See SLOTS.md and air/raw/slots/audit.log.

Next — Switch to AGX with the 241 marked sample windows. Validate the field and any compacted-slot behavior under real M5 execution. Next revisit the direct graph and Resolve heap indices, then typed resource choices.

### 2026-12-15 20:13:19 · agx · Initial direct sampler calibration exposed two fixture limits
python3 agx/scripts/select_sample.py run build pilot. Host binds all 16 positions to two independent address-pattern inputs. Keep sample originals and the negative gather-last-write result in agx/raw/selector. Stop on first mismatch and test whether every output uniquely identifies all positions.

Next — Preserve original color cases, use a separate gather key and y=0.25, force above-threshold depths at both ends and ensure all 16 pairs differ. Sweep indirect textures as well.

### 2026-12-15 20:14:38 · agx · Distinct sixteen-way sampler pilots pass
python3 agx/scripts/select_correct.py run build cases after select_sample.py run build. Use y=0.25 on gather and both depth endpoints at 1.0. Bind all 16 states twice with address mode selected by low and high two slot bits. Compare direct and table textures, both strict processes and the full CPU image.

Next — Force lane-dependent texture selection. Predict complete held-out code via low nibble at +5 after sorting the live sampler bindings. Validate source order, sparse slots, unused parameters and controlled remapping.

### 2026-12-15 20:17:09 · agx · Index variation preserves selector family
python3 agx/scripts/select_index.py run. For 21 otherwise matched kernels vary 24-byte texture record by lane, bind same image to four records and execute strict archive write/load controls. See agx/raw/selector/indexed.csv, index.log.

Next — Test same selector rule out of sample including declaration reversals, XOR permutations and controls. Investigate whether the 0x08 difference encodes register extension.

### 2026-12-15 20:17:52 · agx · Sampler predictions frozen
python3 agx/scripts/select_predict.py run plan before running new PSOs. SHA256 of agx/raw/selector/forecast.csv is 83ea77e4354a58b7e814b82e6a66fca870be8bc5740e5888c5ca7763016dcc50. Ninety new kernels plus exact output, prefix and main hashes.

Next — Finish select_predict.py run test and evaluate score.csv. Use only exact donor positions for execution tests.

### 2026-12-15 20:18:19 · agx · Ninety full main and prefix forecasts match
python3 agx/scripts/select_predict.py run test, agx/raw/selector/{blind,score}.csv. Compare every byte of the two native regions, CPU vs device for every output twice. No post hoc rescheduling.

Next — Exercise each bit at each site by controlled substitutions. Check the 16-bit mask in the loader against every binding set and donor-only swaps.

### 2026-12-15 20:18:55 · agx · Mask model on 153 archives
python3 agx/scripts/select_apply.py run mask, agx/raw/selector/loader-mask.csv. Predict a little-endian 16-bit mask at +152 of __GPU_LD_MD in this family of compute objects.

Next — Finish loader bits GPU tests and audit. Investigate G17S 0x0c/0x0d variants.

### 2026-12-15 20:19:21 · agx · Each of four selector bits and loader mask changes actual sampling
python3 agx/scripts/select_apply.py run loader bits. Single-site XOR with compiler-emitted donors at 16 calls × 4 bits × 9 layouts, plus dense ↔ sparse and slot 0 ↔ 15 loader mask and stats swaps. Strict process per case. agx/raw/selector/{bits,loader-checked}.csv.

Next — Vary control flow, result use and compilation options to resolve 0x08 delta. Score known sites against saved decoder. Do not patch lighting shaders.

### 2026-12-15 20:20:10 · agx · Early exits and a rejected thread attribute
python3 agx/scripts/select_modes.py run. Inspect sample-mode-limit-write.log from the failed trailing MSL attribute.

Next — Use a new attribute key and resume cached controls. Score all selector contexts before extending to lighting.

### 2026-12-15 20:20:49 · agx · 57 execution context controls and PR215
python3 agx/scripts/select_modes.py run, agx/raw/selector/modes.csv. Vary bounds, per-lane early exits, max 64 threads and half inputs. gh api repos/sahib453/WinMac/pulls/215 and files to replay/raw/pr215*.json plus pr-refresh-2020.tsv.

Next — Locate FP16 sites by donor differences. Test context under different texture counts, arithmetic modes and allocation pressure.

### 2026-12-15 20:21:22 · agx · Loader structure candidate
Read root and child table directories in 232, 240, 408, 416 and 720-byte sections. Child table 0, field 13 jumps to +152 in the synthetic layouts, +168 in the lighting slot layout.

Next — Check measured field offsets and derive a separate texture mask with sparse coordinates. Identify instruction behavior for texture2d<half> by differential donors.

### 2026-12-15 20:21:46 · agx · Check structural mask path in 225 compute objects
python3 agx/scripts/select_layout.py run, agx/raw/selector/directory.csv. Require a bounded root, child and fields. Check relative selector 13 against live direct sampler sets and field 9 against presence of direct slot 0.

Next — Check wider direct texture layouts and half forms. Continue looking for an independent 0x08 source.

### 2026-12-15 20:22:42 · agx · Half leaders and contextual controls
python3 agx/scripts/select_context.py run, agx/raw/selector/contexts{,-diff}.csv. Reverse all 16 sampler selections under barrier, 16 results pending across a barrier, threadgroup exchange, fast math and half-result contexts.

Next — Exercise half positions and the 168 mask offset. Vary texture slots independently.

### 2026-12-15 20:23:18 · agx · Execution at narrow sites and a second loader offset
python3 agx/scripts/select_follow.py run, agx/raw/selector/narrow.csv and moved.csv. Use 16-site sparse remaps in contexts with low nibble 7 and compute max threadgroup 64.

Next — Probe direct texture slots 0…127 at fixed sampler choices. Keep native and loader remaps separate.

### 2026-12-15 20:24:22 · agx · Two texture fields and a split rank candidate
python3 agx/scripts/select_texture.py run, agx/raw/selector/textures.csv. Bind all 128 RGBA16Float images with exact slot-dependent content and constant sampler 0. Sweep single, dense, reversed, upper, spread and mixed slots.

Next — Predict full permutations, both texture and sampler changes at once. Exercise the four texture bits and table masks. Probe above 16 live textures before extrapolating.

### 2026-12-15 20:24:53 · agx · Combined texture and sampler forecasts saved
python3 agx/scripts/select_joint.py run plan, agx/raw/selector/joint-plan.csv SHA256 0d4810006c4a5f41f71ac029a73047f8a03326eecf3c0a93646b7d8d55a92c90 before test. Derive two four-bit ranks from the dense-16 program.

Next — Collect joint.csv, then execute controlled substitutions and probe larger counts.

### 2026-12-15 20:25:14 · agx · Combined ranks predict 16 of 20 whole programs
python3 agx/scripts/select_joint.py run test. Compare 20 joint forecasts with strict executions, inspect diffs and count unordered pairs on the four misses.

Next — Audit the pair multiset programmatically, intervene on ranks and two masks using matched donors. Extend to more live textures.

### 2026-12-15 20:26:03 · agx · Split texture rank and two masks route actual samples
python3 agx/scripts/select_texrun.py run score loader rank. Two 64-bit fields in 34 directory layouts. Rank pair multiset in rank-pairs.csv, directory-only tests in texmask.csv, four-bit interventions in texbits.csv.

Next — Test live 17…128 texture layouts. Report validated G17S recognition in controlled windows and limitations on lighting sites.

### 2026-12-15 20:26:57 · agx · All 128 direct images in one compute function
python3 agx/scripts/select_wide.py run. Extend output to 130 rows per input. Use 16 coordinate expressions repeatedly, fill 16,17,32,33,64,65,96 and 128 rows, reverse 32,64,128 cases. agx/raw/selector/wide.csv.

Next — Test one bit at a time with held-out 128/64/32 permutations and control repeated coordinates. Avoid relying on third byte for length.

### 2026-12-15 20:27:50 · agx · Out-of-order sensitivity and 128-way forecasts
python3 agx/scripts/select_high.py run plan. 675 calls, 90 not at source position. agx/raw/selector/wide-rank.csv. high-plan.csv SHA256 d67bf4166a40ef9adb5134e3f76f47245e73f00a69059e1bb3c043c7279f8bb4 before test.

Next — Run test and check high-128 XOR donors before executing single bits.

### 2026-12-15 20:28:03 · agx · All nine large-texture predictions pass
python3 agx/scripts/select_high.py run test. Each permutation adjusts only selected bits within the three proposed bytes. agx/raw/selector/high.csv.

Next — Finish 384 isolated tests, then test binding-mode explanations for the lighting variants.

### 2026-12-15 20:28:28 · agx · All seven direct texture rank bits have execution evidence
python3 agx/scripts/select_high.py run bits, agx/raw/selector/high-bits.csv. Require a single differing byte per site per 128-way XOR donor. Test every high bit at each native location with a two-input independent image.

Next — Use compiler options and loading paths to isolate lighting bit 3. Compare public decode and scoped extraction, then commit.

### 2026-12-15 20:29:46 · agx · Square-group host correction
python3 agx/scripts/select_psos.py run reached the fixed-square depth check and disagreed on first sample. The private host substitution also changed the upload footprint for a 64×1 image. See agx/raw/selector/pso-compare-metal32-fixed-square-write.out and generated host source.

Next — Constrain the change to requiredThreadsPerThreadgroup and dispatchThreadgroups. Require the 64×1 depth upload. Use a new depth key.

### 2026-12-15 20:30:06 · agx · Corrected square cases pass, indirect command buffer option rejected
python3 agx/scripts/select_psos.py run. Prior 15 valid pairs saved in psos2.log. Requesting supportIndirectCommandBuffers=YES reaches an archive creation rejection for the first direct sampler case, pso-sample-icb-write.log.

Next — Record each ICB refusal explicitly and compare compiler constant and argument-buffer states. Inspect WinMac use. Evaluate the decoder at controlled sites.

### 2026-12-15 20:30:52 · agx · Fifteen PSO comparisons retained
python3 agx/scripts/select_psos.py run, agx/raw/selector/psos.csv. Compare fixed shape, Metal 3.2, multiple-of-SIMD and square groups via valid inputs. Source search in tools and crates.

Next — Complete isolated ICB descriptor study with private hosts and matched baseline; skip actual ICB encoding.

### 2026-12-15 20:31:09 · agx · ICB option isolates direct sampler limitation
python3 agx/scripts/select_icb.py run. Matched sampler arguments, constant states and host-written sampler table under supportIndirectCommandBuffers NO and YES. Logs agx/raw/selector/icb.csv and per-case diagnostics. Use regular direct execution on accepted PSOs.

Next — Compare public decoder fields on certified sites. Cross-compile selected identical AIR archives on G17g and G17S.

### 2026-12-15 20:32:08 · agx · 86 target pairs retain full texture text
python3 agx/scripts/select_cross.py run. Reuse cross.py through elementary_cross.driver for the exact 86 archive AIRs. The first audit correctly refused subtype 339 in a 355-only helper. The local selector reader now validates both expected CPU subtypes separately and reuses the completed builds.

Next — Compare direct selector extraction with public field reports. Score byte 1 bit 3 on retained MSC programs by access class and program properties.

### 2026-12-15 20:34:04 · agx · The lighting byte difference follows a metadata position
Reuse agx/scripts/base_parse.py on sample-dense, via, indexed, icb table, prior view-texture-*-slot-{read,write}, integer-slot and hair-slots. Compare field 4 vector with byte 1. Preliminary census filter sees mixed texture reads alone fail to force bit 3.

Next — Audit all synthetic pairs and 770-program candidate scan with position extraction. Expose 04/08/0c using controlled extra texture buffer access, then run substitutions at 0x0c and 0x0d.

### 2026-12-15 20:35:27 · agx · Synthetic lighting pattern reached in 45 position controls
python3 agx/scripts/select_position.py run, agx/raw/selector/position.csv. Add read or write through independent R32Uint texture buffer views. Preserve and verify host side data in second sentinel row and two input images. Sample, compare and gather with direct or table images and samplers.

Next — Check each shifted +5 execution in isolation. Include a reader for named known bound sampler sites and score public matches.

### 2026-12-15 20:36:18 · agx · Isolated G17S selector effects at lighting positions
python3 agx/scripts/select_posrun.py run. Verify the shifted 08,09,0a,0c,0d,0e cases independently, flipping only the selector from the reversed binding order in a compiler sibling. agx/raw/selector/position-edits.csv.

Next — Build an explicit, scoped selector reader and an independent site audit. Score transfer by metadata vs AIR, count unmatched static sites and retain public comparisons.

### 2026-12-15 20:37:00 · agx · Reader checks 528 isolated locations and 241 lighting sites
python3 agx/scripts/select_check.py run. agx/scripts/selector_fields.py takes externally established operation location and binding record. agx/raw/selector/known.csv compares public isadb.decode_one at each site.

Next — Add positive single-argument controls and broad transfer counts, then audit and commit.

### 2026-12-15 20:37:58 · agx · Full synthetic field audit and mixed transfer
python3 agx/scripts/select_screen.py run synthetic msc. Read agx/raw/selector/{synthetic,synthetic-sites,corpus}.csv. Removed an overstrong assumption about resource 48 after 227 non-sampling cases used it.

Next — Classify the 227 with internal 48. Document control limitations. Run end-to-end audit and checkpoint before switching to direct AIR.

### 2026-12-15 20:38:40 · agx · Distinguish internal sampler resources from explicit sampler slots
python3 agx/scripts/select_roles.py run, agx/raw/selector/roles.csv. Compare 47/48 in the metadata vector against actual main AIR calls and loader field 13 across 770 entries.

Next — Audit everything with bash agx/scripts/selector_audit.sh. Save concise report and cross links, then direct AIR.

### 2026-12-15 20:39:41 · agx · Selector study audited before returning to direct AIR
bash agx/scripts/selector_audit.sh passed. See SELECTOR.md and agx/raw/selector/audit.log. Reuse scripts and artifacts. All edits for execution were to local synthetic sibling copies.

Next — Check isolated direct AIR samplers in lighting replay and inspect dynamic texture-format branches for practical specialization. Preserve the existing runtime and reference inputs.

### 2026-12-15 20:41:03 · direct · Direct lighting argument ABI renders without MSC
air/scripts/py direct/scripts/light_slots.py run. Use only the three retained WinMac SSA graphs and a private emitter class. direct/raw/slots/emit.csv, direct/artifacts/slots/*.ll and private host copies.

Next — Use slot_native and the existing private PR71 host with the identical four states bound both ways.

### 2026-12-15 20:41:34 · direct · Six strict PSOs from original and edited lighting graphs
python3 air/scripts/slot_native.py run direct, direct/raw/slots/native.log and air/raw/slots/direct-native.csv. Use fixed 8×8 and 4×8 replay geometry.

Next — Run slot_more.py with bound and direct. Inspect graphs and actual typed-buffer ABI while replay runs.

### 2026-12-15 20:42:36 · direct · Sampler argument cost fails to transfer to direct AIR
python3 air/scripts/slot_more.py run bound direct 96 under the private host lock. Read direct/raw/slots/bound.log, air/raw/slots/bound-*-timings.csv and per-case runs. Opposite order loads in second suite.

Next — Inspect graph positions and format tag alternatives, retain direct controls and add a small native check across both backends.

### 2026-12-15 20:43:09 · direct · Blind transfer shows false positives in NoHair
Apply agx/scripts/selector_fields.py to the new direct and earlier MSC slot variants at every even main offset. Compare with air/raw/slots/lighting-sites.csv. Native equivalent 48 position 6 and loader mask 15 on both.

Next — Create a direct graph sibling with the same four declarations and reversed binding metadata for compile-only differential validation. Score the unchanged scanner against native diffs.

### 2026-12-15 20:44:31 · direct · Nine AIR permutations identify all 241 direct lighting sites
air/scripts/py direct/scripts/light_slot_swap.py run, python3 air/scripts/slot_native.py run permutes, python3 direct/scripts/light_slot_check.py run. These nine PSOs are compile-only. direct/raw/slots/{differential,sites,extras}.csv and air/raw/slots/{direct-last,direct-pairs}.csv.

Next — Recheck byte-for-byte direct graph generation and replay from stored data. Document this boundary. Then select real workloads for the format-tag control.

### 2026-12-15 20:45:14 · direct · Direct sender and binding controls audited
bash direct/scripts/light_slots_audit.sh passed. Added checks for identical sampler masks in isolated archives and private replay sidecars. python3 direct/scripts/light_slot_check.py audit. See LIGHT-AIR.md section on direct sampler arguments.

Next — Switch to format tag coverage on actual AIR. Distinguish paired one-texel reads from conversion, gap and stride logic. Select controlled workloads before any new compiler change.

### 2026-12-15 20:46:34 · air · View-format branch pilot favors Resolve
Inspect emit/lower.rs::integer_view and view_word, emit/shader.rs, air/artifacts/corpus/*.ll, rt/artifacts/siblings/typed_inputs.hpp and timer8.mm. Reuse lighting whole-state evidence and prior MatMul formats.py ablation.

Next — Match typed branch alternatives, their view-word and descriptor provenance in both libraries. Check all used indices against complete fixture layouts including dynamic slots. Try the unmodified control pass first.

### 2026-12-15 20:48:08 · air · Resolve sign proof matches 43 of 46 choices
python3 air/scripts/view_proof.py on AIR corpus 8c99, 9a6e, HairOnly, Gather and direct 8c99 + two-slot HairOnly. See air/raw/views/pilot.log. Follow actual indirect buffer positions, 32-byte root offset, 24-byte descriptors, image field at +8 and matching index and access modes.

Next — Validate fixture slot values and resources. Create pass-only and 43-site MSC-only, direct-only controls for 8c99. Execute intact comparisons, including opposite order.

### 2026-12-15 20:49:17 · air · Actual Resolve constructor confirms integer tags
xcrun clang++ -std=c++17 -O2 -Irt/artifacts/nested -Irt/artifacts/resolve air/src/view_guard.cpp -o air/artifacts/views/guard. Run guard with 8c99 slots and input.cfg from air/raw/loop/8c99-lit-uneven-1-split-stock. air/raw/views/pilot-bindings.csv.

Next — Guard every timed input and hash fixture. Build paired MSC/AIR controls from the intact 8c99 source used by existing certified inputs.

### 2026-12-15 20:50:56 · air · 8c99 guard across all six covered dispatches
python3 air/scripts/view_inputs.py run pilot. Recheck admission and outputs for lit-uneven, late-uneven and lit.fade.4 at 1 and 256 groups. air/raw/views/8c9910d177e922b6. Use fresh Apple typed IR. Earlier llvmlite copy omitted nocallback on LLVM intrinsics and the module comment but has identical function body.

Next — Build four libraries for matched pass-only vs guarded branch choices, verify other AIR calls and metadata, compare against original archives.

### 2026-12-15 20:52:19 · air · 43 guarded edges removed after matching controls
python3 air/scripts/view_build.py run pilot clean all. Apple metal-opt and LLVM 14 both run simplifycfg and dce. Direct DCE failed registration twice (build-pilot{,2}.log), solved by creating the known backend pass registrations in an unused manager. See build-pilot3.log.

Next — Capture all four strict PSOs and check actual controls for changes vs originals. Complete CPU-admitted GPU comparisons.

### 2026-12-15 20:52:41 · air · 43-site Resolve variants reach strict M5 Pro pipelines
python3 air/scripts/view_native.py run pilot clean all, air/raw/views/8c9910d177e922b6/native-clean-all.csv. Match the intact 32×1×1 dispatch.

Next — Run the intact four-way admitted workload in both orders and compare three output surfaces. Preserve unedited original vs specialized trial separately.

### 2026-12-15 20:53:27 · air · 8c99 guarded integer choices improve all twelve matched comparisons
python3 air/scripts/view_device.py run pilot clean all lit-uneven late-uneven lit.fade.4. Reuse 1-group admission, 256 groups, all 290/292/294 outputs, rotating four-library panel, reversed order, trial zero removed. See air/raw/views/8c9910d177e922b6/clean-all and pairs-pilot.log.

Next — Compare with the unmodified program. Measure selectivity and evidence across the larger Resolve panel before recommending specialization. Then separate read vs write and explore bounded raw reads.

### 2026-12-15 20:54:03 · air · 8c99 benefit also holds against the untouched originals
python3 air/scripts/view_device.py run pilot orig all lit-uneven late-uneven lit.fade.4. See air/raw/views/orig-pilot.log and 8c9910d177e922b6/orig-all. Compare each new library to existing strict stock rather than text cleanup.

Next — Check view guards and dynamic cases on the remaining 19. Build controls and screen transfer, then isolate read vs write and effect with the prefix proof.

### 2026-12-15 20:54:30 · air · Transfer admission covers 20 intact Resolve programs
python3 air/scripts/view_inputs.py run rest and count matches.csv, views.csv and commands.csv in air/raw/views. 120 certified commands, three synthetic conditions and two launch sizes. See guard-rest.log.

Next — Finish the controlled rebuild with view_build.py run rest clean all. Capture strict archives and guard the complete comparison suite.

### 2026-12-15 20:54:57 · air · All 80 format-panel libraries built
python3 air/scripts/view_build.py run rest clean all. Aggregation over the pilot and all build-clean-all.csv records. Local wrapper rechecks the source bitcode and retained IR.

Next — Finish strict PSOs, add provenance and rejected-input tests, run admitted timing panel.

### 2026-12-15 20:56:00 · air · Negative checks reject 26 incorrect records
python3 air/scripts/view_negative.py run on two independent 8c99 parsings. Change root/descriptor positions, bindings, stride, index, threshold, volatility, clamp, operation kind, mode, element and call count in private in-memory records. Never compile the invalid controls.

Next — Collect all strict PSO results and run the four-program admitted tests in both orders.

### 2026-12-15 20:56:14 · air · Separate 41 read and two write alternatives
python3 air/scripts/view_build.py run pilot read write. See air/raw/views/build-split.log and build-read-write.csv. Compare two edits matched against saved clean and all variants.

Next — Use four-arm ablation clean/read/write/all per backend. First finish the larger panel transfer.

### 2026-12-15 20:56:39 · air · 80/80 strict native captures across 20 programs
python3 air/scripts/view_native.py run rest clean all. Include retained pilot. Inspect per-program native-clean-all.csv and raw native-rest.log with the matching controls.

Next — Complete timing transfer. Keep original-vs-specialized comparisons separate for MSC where cleanup changes every main.

### 2026-12-15 20:56:53 · air · Read-only and write-only native effects are non-additive
python3 air/scripts/view_native.py run pilot read write. air/raw/views/native-split.log, 8c9910d177e922b6/native-read-write.csv.

Next — Run the split cohort after the current transfer. Score native deltas, private frame indicators and matched timing independently.

### 2026-12-15 20:59:22 · air · Guarded format edges transfer across Resolve
Test all remaining programs against identical cleanup. python3 air/scripts/view_device.py run rest clean all lit-uneven late-uneven lit.fade.4, air/raw/views/pairs-rest.log and HASH/clean-all/*-pairs.csv. Combine the retained pilot.

Next — Measure against original uncleaned inputs and read/write ablation. Quantify spread explicitly.

### 2026-12-15 20:59:46 · air · Split pilot is too noisy for write attribution
python3 air/scripts/view_split.py run pilot lit-uneven late-uneven lit.fade.4. Preserve air/raw/views/split-pilot.log plus eight PSOs and paired raw files split-msc and split-direct under 8c99….

Next — Run an independent original comparison, inspect trial spread and retain the order reversals. Avoid timing conclusions from bytes or this single pilot.

### 2026-12-15 21:02:42 · air · Full matched controls rechecked before compacting synthetic storage
view_summary.timing over clean-all compared every archived GPU output directly against its matched references under each original source ID. 720 arms across 1 and 256 groups. Keep the original-vs-edited timings running separately.

Next — Check the independent baseline and audit. Use only byte-identical generated experimental planes for any physical storage sharing, keeping every path and data file.

### 2026-12-15 21:03:07 · air · Original-library comparison limits confidence in a small format win
python3 air/scripts/view_device.py run rest orig all lit-uneven late-uneven lit.fade.4 and python3 air/scripts/view_summary.py run. air/raw/views/{orig-rest.log,aggregate.log,summary.csv}. Preserve existing pilot and both split cohorts.

Next — Finish the offline audit and check format plus prefix in a compact panel with strong controls. No runtime edit is justified yet.

### 2026-12-15 21:04:04 · air · Format study audit complete, moving to combination controls
bash air/scripts/view_audit.sh audit completed with inputs, guard, proof, negative records, 88 archives, saved replays and aggregate. See air/raw/views/audit.log and VIEW-FORMAT.md. Inspected prefix 8c99 via lp.pd.library with the same matcher.

Next — Keep generated planes readable with APFS copy-on-write where duplicate. Test the incremental edit on the retained prefix panel with original, cleaned and guarded controls.

### 2026-12-15 21:05:06 · rt · Physical duplication in private synthetic outputs measured
python3 rt/scripts/plane_clones.py placement scan and same for family. Copy-on-write test on two scratch planes verified distinct inodes and independent edits. No runtime files involved.

Next — Keep every path, permission and modification time. Use APFS copies only where each new byte stream equals the prior output. Audit all saved hashes again afterwards.

### 2026-12-15 21:05:57 · rt · All 16650 synthetic Gather planes reverified after APFS sharing
For placement and family in turn ran python3 rt/scripts/plane_clones.py STUDY share followed by the same command with audit, across only our generated synthetic gpu-*.bin planes. See rt/raw/{placement,family}/plane-sha256.csv. Use audit only for routine verification.

Next — Return to AIR. Use the same proof and combo timing with a four-way per-backend factor comparison against prefixed and original programs.

### 2026-12-15 21:06:54 · air · Prefixed libraries preserve all admitted view choices
python3 air/scripts/view_combo.py run proof panel. Rechecked actual guard configurations and compared (operation, mode, root, byte bias, slot) multisets from all 40 prefixed programs to the unmodified sources. air/raw/views/combo-proof.log and HASH/prefix/matches.csv.

Next — Emit matched controls and view variants for prefixed AIR, archive strictly and interleave the four arms per backend.

### 2026-12-15 21:07:30 · air · 80 prefixed format AIR builds verified
python3 air/scripts/view_combo.py run build panel. See air/raw/views/combo-build.log, per-program prefix/build-clean-all.csv and air/artifacts/views/HASH/prefix/. Same unmodified compiler and matched cleanup as the main format test.

Next — Strict compile/reload then four-arm pilot against base, view, prefix and both. Compute trial-paired interaction and group by the independent active-site witness.

### 2026-12-15 21:08:49 · air · Resolve typed read opportunity narrowed to observed components
Inspected view_inputs.choose, Proof.calls, def-use chains and prefix_admit.access over the original 8c99 lit-uneven 256 cpu.log while prefix native controls compile. See msc/raw/coeff/transfer/8c99-lit-uneven-256-split-stock and rt/artifacts/nested/four-6.mm.

Next — Keep writes, dynamic indices and vector uses. Test a bounds-safe R32Uint buffer alternative, separating tiny repeated reads from the rest, after the prefixed panel.

### 2026-12-15 21:09:36 · air · Strict prefix variants and factorial pilot passed
python3 air/scripts/view_combo.py run native panel, then run factor pilot lit-uneven late-uneven. python3 air/scripts/view_interaction.py run factor pilot lit-uneven late-uneven. See air/raw/views/combo-{native,pilot}.log and interaction-pilot.log.

Next — Repeat the four-way on the remaining 19 programs. Break down by 0/1/2 active prefix sites.

### 2026-12-15 21:09:36 · air · A handwritten buffer read uses another intrinsic signature
Built air/src/word.metal with metal -std=metal3.1 -fmodules-cache-path=... -c, metal-opt -S -passes=verify and metallib to air/artifacts/word/probe.*. Default module cache was blocked so the cache is local.

Next — Compile the four crossed AIR cases, use distinct immutable backing buffers containing the same words to respect MSL no-alias metadata, and record all lanes.

### 2026-12-15 21:11:42 · air · Format benefit largely survives prefix specialization
python3 air/scripts/view_combo.py run factor rest lit-uneven late-uneven and python3 air/scripts/view_interaction.py run factor panel lit-uneven late-uneven. First summary attempted the empty two-site late group. Limit the breakdown to nonempty strata, retaining all observations. See air/raw/views/interaction-panel.log and combo-factor-panel-*.csv.

Next — Compare against unmodified libraries in the same command. Direct cleanup can double as an identical-main timing control.

### 2026-12-15 21:11:42 · air · Five isolated read controls built
python3 air/scripts/word_probe.py run build. air/src/word.m and word.metal, probe variants in air/artifacts/word, signatures in air/raw/word/libraries.csv.

Next — Compare saved output against CPU for all coordinates and nine sizes, including edge coordinates, then compare archived bodies.

### 2026-12-15 21:12:03 · air · R32Uint spelling and mode controls produce identical native reads here
python3 air/scripts/word_probe.py run device and audit build and audit device. See air/raw/word/{device.log,native.csv,checks.csv} with all .bin rows. Apple MSL spec section on texture buffers page 45 defines the expected OOB value for R formats.

Next — Lower single-component reads with known nonempty immutable R32Uint views via safe pointer index and zero selection. Skip unknown, multi-component and written slots.

### 2026-12-15 21:13:38 · air · 736 scalar read candidates per compiler path
python3 air/scripts/word_ir.py run panel on the actual 20 programs. air/raw/word/plan.log plus HASH/proof.csv trace the matching aggregate and sole X use after all view guards.

Next — Build separate bounds-safe readers for all, 67/95 only, and other singleton views. Compare within the same format specialization to isolate the access cost.

### 2026-12-15 21:13:46 · air · Unmodified library control confirms two-site combination
python3 air/scripts/view_combo.py run unmodified panel lit-uneven late-uneven then python3 air/scripts/view_interaction.py run unmodified panel lit-uneven late-uneven. See air/raw/views/interaction-orig.log and combo-unmodified-panel-*.csv.

Next — Complete independent combo audit before extending the read test. Keep guard-only evidence separate from an actual runtime selection rule.

### 2026-12-15 21:14:46 · air · Six guarded word-read pilot libraries verified
python3 air/scripts/word_build.py run build pilot. Baseline exactly the matched format-only input. Partition X-only reads into 18 repeated and 19 other sites, plus both, for each path. air/raw/word/build-pilot.log and 8c99…/build.csv.

Next — Archive then compare all four libraries on identical synthetic CPU-gated fixtures. Inspect timer and native main deltas separately.

### 2026-12-15 21:15:12 · air · Independent combination audit complete
bash air/scripts/view_combo_audit.sh audit. Preserved air/raw/views/audit-combo.log and VIEW-FORMAT.md. Entries for the emerging scalar study are in WORD-READS.md.

Next — Continue the new scalar read experiment. Keep the untouched controls available for the next pass.

### 2026-12-15 21:15:24 · air · Six scalar variants reached strict Metal PSOs
python3 air/scripts/word_build.py run native pilot. See air/raw/word/native-pilot.log and 8c99…/native-repeated-other-both.csv.

Next — Check all three independent fixtures and both orders against the original view-only input before extending.

### 2026-12-15 21:16:05 · air · Bounded R32Uint pilot has a backend-dependent gain
python3 air/scripts/word_device.py run device pilot lit-uneven late-uneven lit.fade.4 and corresponding summary. First try stopped before GPU because the new output folder lacked commands.csv. The experiment now copies and verifies the original proof file. See air/raw/word/{pilot2.log,pilot-summary.log}.

Next — Build the other 19 programs. Test both original uneven inputs with the same control and gather data on whether small-range address slots predict performance.

### 2026-12-15 21:16:46 · air · Sixteen scalar and binding controls reject
python3 air/scripts/word_controls.py run. See air/raw/word/negative.csv and host.csv. Uses in-memory records only. Fixture code and executable identities checked in all four Resolve runners.

Next — Keep these rejections in the saved audit and examine the panel across the two independent backend routes.

### 2026-12-15 21:17:11 · air · All 120 word and split AIR variants verified
python3 air/scripts/word_build.py run build rest with the pilot retained. See air/raw/word/build-rest.log and HASH/build.csv. Checked counts using per-program host access records in msc/raw/coeff/transfer/.

Next — Continue strict native capture then compare both conditions. The narrow read footprint might justify testing a small constant window only with a direct proof.

### 2026-12-15 21:17:42 · air · Scalar pilot and combination sources ready for reuse
bash air/scripts/word_audit.sh audit pilot. Prior combination audit complete. See air/raw/word/audit-pilot.log, WORD-READS.md and VIEW-FORMAT.md.

Next — Allow the existing native capture of the other 114 pipelines to finish. Then test the two input conditions and compare with the original assignment of hot slots.

### 2026-12-15 21:19:29 · air · 120 strict word pipelines show nonrepresentative pilot sizes
python3 air/scripts/word_build.py run native rest. 114 additional archives in air/artifacts/word and HASH/native-repeated-other-both.csv. Combine with six pilot PSOs.

Next — Finish the running two-condition transfer, then audit all results. Prepare a generic pre-DXIL sign-decision prototype in the isolated compiler based on the prior format gains.

### 2026-12-15 21:19:29 · air · Before preparing the isolated SSA prototype
Retain air/raw/word/rest.log and existing four-arm hosts for the active timing transfer. Prefix and format results are in b443ae6. Keep compilation of other studies away from active device trials.

Next — Inspect live branch records and guard requirements without building during timing. Finish scalar analysis before any further device runs.

### 2026-12-15 21:21:15 · air · Negative transfer on bounded word loading
python3 air/scripts/word_device.py run device rest lit-uneven late-uneven then run summary panel with the same labels. python3 air/scripts/word_analysis.py run. air/raw/word/{summary.log,effects.csv,analysis.log}. Includes retained pilot for those labels.

Next — Audit all scalar outcomes. Prioritize the pre-DXIL format guard. Revisit bounded reads only with a new direct range proof or independent cost hypothesis.

### 2026-12-15 21:21:16 · replay · Upstream recheck at 21:20 UTC
Read the 60 recently updated pulls via gh api repos/sahib453/WinMac/pulls with state all, sort updated descending. Inspected full descriptions and file lists for #194, #221, #226 and #227. replay/raw/pr-refresh-2120.tsv and pr-*-2120.{json,tsv}. Literal file targets used after the dynamic redirect guard.

Next — Keep the latest compatible replay on the existing local revision. Continue the private compiler experiment.

### 2026-12-15 21:21:46 · msc · Move the verified format decision before both serializers
Inspected isolated msc/artifacts/coeff/compiler shader.rs, bitcode.rs Module::term and plan, and the first and last typed choices in the retained SSA. Testing against the committed AIR proof b443ae6. No working runtime edits.

Next — Implement a private opt-in hook with no hash list or per-program slot constants. Require known immutable view snapshots, check both typed handle origins and fall back to the ordinary route for missing or changed evidence. Compare unchanged outputs and retained AIR variants.

### 2026-12-15 21:22:34 · air · Scalar transfer audit complete before the compiler study
bash air/scripts/word_audit.sh audit. air/raw/word/audit-panel.log and WORD-READS.md include the full join with native bytes and CPU read ranges. Completed without additional GPU measurement.

Next — Implement and test only the guarded sign predicate at WinMac SSA. Use the assigned disposable compiler and keep pointer-load interventions separate.

### 2026-12-15 21:24:41 · msc · Isolated WinMac matcher builds, finds 42 of 43 first-program sites
python3 msc/scripts/sign_build.py run install initial and python3 msc/scripts/sign_build.py run emit pilot off inspect. Built from the existing prefix compiler with an extra module in msc/artifacts/view/compiler. msc/raw/view/compiler-initial.log and 8c99…-off-{off,inspect}.log.

Next — Trace the missing store without relaxing the binding proof, then test guard fallbacks and pass-off identities across programs.

### 2026-12-15 21:25:13 · msc · Join proof recovers the second store
python3 msc/scripts/sign_build.py run install join and sign_build.emit(run, first, inspect, tag=join). Earlier source and executable in msc/artifacts/view/history/initial*. Inspection log msc/raw/view/8c99…-off-join.log.

Next — Generate validated snapshots, compare every root and bias to the independent AIR proof, and force guard failures before GPU.

### 2026-12-15 21:26:13 · msc · Opt-in format decisions emitted before both serializers
python3 msc/scripts/sign_matrix.py run variants pilot off all. See variants-pilot.log, HASH-{off,all}-variants.csv and actual.snapshot in msc/raw/view.

Next — Test all-or-nothing admission against missing and changed words, unsupported table shapes, rebasing and float polarity. Then send the emitted graph through both routes.

### 2026-12-15 21:26:34 · msc · Format-key fallbacks and alternate polarity pass pilot checks
python3 msc/scripts/sign_matrix.py run negative pilot. msc/raw/view/guard-pilot.log and HASH-guards.csv. All controls compile only. No modified descriptor snapshots ever sent to the real replay host.

Next — Build the remaining stock and prefixed cases and verify separate backend PSOs, plus a no-optimization baseline. Test mixed sign and missing evidence with the key function.

### 2026-12-15 21:27:34 · msc · All 160 pilot and transfer graphs agree with independent AIR signatures
python3 msc/scripts/sign_matrix.py run variants rest off all after pilot. msc/raw/view/variants-rest.log and 40 HASH-PREFIX-variants.csv files with 4 modes each. All six fixture snapshots per program are rechecked.

Next — Compare the generated rooted DXIL, AIR and native components on each route. Preserve any mismatch before attributing device effects.

### 2026-12-15 21:28:21 · msc · First four WinMac variants reached strict archives
python3 msc/scripts/sign_routes.py run PHASE pilot both off all for msc direct verify native. Initial MSC invocation lacked a device in the sandbox. PR58 converter with Metal access succeeded. msc/raw/view/{msc-pilot2.log,direct-pilot.log,native-pilot.log}.

Next — Generate the same arms for all 20 and run per-backend factorial comparisons with stock, sign only, prefix only and both. Isolate the second cleanup and compare native equality.

### 2026-12-15 21:29:26 · msc · Eighty specialized libraries emitted without runtime edits
python3 msc/scripts/sign_routes.py run PHASE rest both off all for phases msc, direct, verify. PR58 converter and retained direct RT backend operate on the same isolated compiler export. Logs msc/raw/view/{msc,direct,verify}-rest.log and HASH-*-ir.csv.

Next — Complete strict reload and one-group admissions, then compare paired timings of original vs compiler and compiler vs post-processing.

### 2026-12-15 21:29:48 · msc · Compiler-only format pilot reproduces the gain
python3 msc/scripts/sign_device.py run device factor pilot lit-uneven late-uneven and matching summary. msc/raw/view/factor-pilot-summary.log and per-arm CSVs under 8c99…/factor-*.

Next — Continue strict native capture. Screen the recognizer on the remaining RT programs without specializing them, then run the two-condition timings and direct comparisons with AIR.

### 2026-12-15 21:30:52 · msc · All retained RT graphs contain at least one fixed format test
python3 msc/scripts/sign_screen.py run. Reused the 20 current inspections, ran 111 additional ones. See msc/raw/view/{reach.csv,keys.csv,screen.log}. This is an unmodified graph screen only.

Next — Exhaustively test sign-key behavior on the 13 distinct observed inputs. Inspect additional Gather binding evidence separately before specializing any further graph.

### 2026-12-15 21:31:19 · msc · Rust view-key checks covered every sign vector per admitted graph
python3 msc/scripts/sign_keys.py run. Compiles msc/src/view_key_test.rs with the exact private compiler guard. See msc/raw/view/key-{test,identity}.csv. All modified snapshots are CPU-only.

Next — Trace when the existing runtime sets view words and how dispatch signatures could become stale. Do not connect the isolated pass to the runtime.

### 2026-12-15 21:32:00 · msc · Native stride entries can be published after initial pipeline lookup
Read crates/winmac-gpu/src/{descriptor/metal.rs:753,1270,1393,1542,descriptor/host.rs:1964,2078,list/metal.rs:929,1160,2275}. Compared native descriptor writes, user-data values and dispatch order.

Next — Keep snapshot collection as an unverified runtime prerequisite. Any future collector must account for final heap publication, fixups, mutation and lifetime through GPU completion.

### 2026-12-15 21:32:20 · msc · Repeatable native differences by transformation stage
python3 msc/scripts/sign_routes.py run native rest both off all completed. See msc/raw/view/native-rest.log and per-program native.csv records. Compared each with the corresponding post-processed AIR archive.

Next — Check whether a second identical cleanup explains the systematic size offset. Compare early and late GPU times with actual CPU controls.

### 2026-12-15 21:35:24 · msc · Compiler-only panel reproduces conditional improvements
python3 msc/scripts/sign_device.py run device factor rest lit-uneven late-uneven and run summary factor panel with the same conditions. See msc/raw/view/factor-{rest,summary}.log and summary-factor-panel-*.csv. Pilot included once.

Next — Compare optimizer placement in the same command. Test one additional cleanup with exact native checks and run mutated-match tests in a separate compiler.

### 2026-12-15 21:36:13 · msc · Second cleanup separates MSC main code from its preamble
python3 msc/scripts/sign_cleanup.py run delta, run build, run native. Three programs crossing both prefix states including first independent metadata mismatch. msc/raw/view/{component-deltas,second-build,second-native}.csv.

Next — Run the head-to-head placement test on matched inputs. Use a separate compiler for invalid-SSA pattern tests, never emit the mutations.

### 2026-12-15 21:36:51 · msc · Twenty-one thousand negative SSA checks passed
python3 msc/scripts/sign_tests.py run build initial and run test panel. msc/raw/view/{shape-tests.log,mutants-panel.csv}. A second isolated binary mutates one field at a time then restores it before emission. Fixed the test driver accounting from 24 to 25 checks per site after counting the swapped-edge case.

Next — Run same-command placement controls for lit-uneven. Preserve unsuccessful and successful commands in the audit recipe.

### 2026-12-15 21:39:23 · msc · Matched early and late format placements on device
python3 msc/scripts/sign_device.py run {device,summary} location panel lit-uneven in order. msc/raw/view/location{,-summary}.log and summary-location-panel-lit-uneven.csv. Four arms at one and 256 groups, both timed orders.

Next — Audit the saved compiler panel, then examine applicability on Gather.

### 2026-12-15 21:42:01 · msc · Format selection study archived and audited
bash msc/scripts/sign_audit.sh audit > msc/raw/view/audit.log. See SIGN-KEY.md for the compiler, snapshot contract and negative controls.

Next — Transfer the guard to all seven Gather programs with the existing place_grid host. Verify slot words and output surfaces, then compare against identical-program timing controls.

### 2026-12-15 21:42:47 · msc · Actual class-list and mask view snapshots for Gather
python3 msc/scripts/sign_gather.py run emit. Compile msc/src/view_gather.cpp against the retained wide.hpp and check the exact place_grid source. msc/raw/view/gather/{emit.log,snapshots.csv,emit.csv}.

Next — Convert and compare actual MSC and direct AIR calls. Verify 8 × 4 PSOs before device trials.

### 2026-12-15 21:43:41 · msc · Fourteen strict Gather variants from one compiler pass
python3 msc/scripts/sign_gather.py run PHASE for msc direct check native. msc/raw/view/gather/{ir.csv,native.csv}. Compare calls in rooted DXIL, exported SSA, both AIR forms and archived components.

Next — Test full 1,024-group images against retained references with a repeated reference arm inside each timing series.

### 2026-12-15 21:44:46 · msc · A null control weakens the case for general Gather format selection
python3 msc/scripts/sign_gather.py run device then run summary. msc/raw/view/gather/{pairs,summary}.csv. Six rotated builds with two identical references per backend and reverse order. Full 1,024-group grids.

Next — Separate class and optional RGBA view sites on the three eligible programs with longer commands and retained duplicates. Check that the opposite signs survive.

### 2026-12-15 21:45:59 · msc · Specialize only selected view origins
python3 msc/scripts/sign_choose.py run build then run emit. New isolated compiler includes msc/src/view_choose.inc. msc/raw/view/gather/selected.csv. Limit the key to the class list or the RGBA pair.

Next — Reload both partial variants with each compiler and check type counts. Repeat the three crossover cases in each of two mask states using eight sets.

### 2026-12-15 21:46:42 · msc · Separating the optional view decision leaves f1 unchanged
python3 msc/scripts/sign_choose.py run PHASE for msc direct native. msc/raw/view/gather/selected-native.csv and log. Compare list-only and RGBA-only with full selection.

Next — Run both orders on the full six-case subset. Compare null and each partial key to the full key.

### 2026-12-15 21:47:50 · msc · Longer Gather trials confirm a specific direct regression
python3 msc/scripts/sign_choose.py run device then run summary. msc/raw/view/gather/selected-{pairs,summary}.csv. Three intact programs, mask zero and one, ten rotated arms, reverse order, eight independent grids per command.

Next — Record the lost view-table dependency and compare f1 against precise metadata records. Audit and checkpoint before testing float and mixed dispatches.

### 2026-12-15 21:48:41 · msc · Root view pointer and metadata tracked across forty Gather libraries
python3 msc/scripts/sign_metadata.py run. msc/raw/view/gather/metadata.csv and metadata-typed.log. Retained first failure in metadata.log when a float pointer defeated the initial byte-only matcher.

Next — Run saved-evidence audit and document this transfer. Next exercise mixed typed views with valid committed bindings and explicit fallback.

### 2026-12-15 21:49:54 · msc · Gather format study and offline recheck complete
bash msc/scripts/sign_gather_audit.sh audit > msc/raw/view/gather/audit.log. GATHER-KEY.md lists commands and scope.

Next — Test the opposite sign dynamically on synthetic mixed-format bindings. Validate class payloads as finite normal values, ensure no extra memory or output ownership risk in the CPU interpreter and run only admitted snapshots, including fallback.

### 2026-12-15 21:52:01 · msc · Mixed format fixture exercised every polarity in the independent model
python3 msc/scripts/mix_probe.py run cpu. Reuse family_typed interpreter and marker, add a separate class record and normalize the upper class payload. msc/raw/view/mixed/87df99711607dd60-cpu.csv.

Next — Compile all four static choices and both late diagnostic programs. Validate exact root and typed operands before runtime selection.

### 2026-12-15 21:53:55 · msc · Mixed input choices survive both routes into compiled archives
python3 msc/scripts/mix_compile.py run PHASE for emit msc direct check trace native. msc/raw/view/mixed/*-{ir,trace,native}.csv. Reuse family_typed inserts and extend the separate buffer for list records.

Next — Check actual signatures at Metal encode time and exercise fallback and matching dispatches in each layout. Revisit native deltas with full archive records.

### 2026-12-15 21:54:56 · msc · Standalone host links the exact compiler key checker
python3 msc/scripts/mix_device.py run build. Link msc/src/view_live.rs with the same view_key.rs, compile retained placement and typed host copies with msc/src/view_encode.inc. msc/raw/view/mixed/host-1.csv.

Next — Exercise all four requests per layout in both compilers, verify selected index and run device and CPU record comparisons.

### 2026-12-15 21:55:54 · msc · Both float branches observed on device with checked fallback
python3 msc/scripts/mix_device.py run pilot. msc/raw/view/mixed/mix-87df-ff-trace/verification.csv and run.log. Dense 1,024 groups with a nonzero normal alpha marker and finite class payload.

Next — Exercise the remaining three polarities and every intact build. Preserve the native component comparison.

### 2026-12-15 21:56:53 · msc · All four type layouts passed direct and MSC with live selection
python3 msc/scripts/mix_device.py run trace then run plain. msc/raw/view/mixed/87df99711607dd60-{trace,plain}-verify.csv. The initial float pilot is reused.

Next — Record native main and preamble factorization. Check space and share only synthetic, byte-identical test outputs on this APFS volume. Test transfer to a second shared-storage program.

### 2026-12-15 21:57:30 · msc · Checksum inventory before sharing duplicate synthetic planes
python3 msc/scripts/view_clones.py placement scan and gather scan. Per-file ledgers under air/raw/placement/ and msc/raw/view/gather/. Independent of the earlier RT plane study.

Next — Reuse exact APFS clone checks on these two fixed file sets and recheck the immutable ledgers. No device work during sharing.

### 2026-12-15 21:57:56 · msc · Only the list choice changes the 87df preamble
python3 msc/scripts/mix_native.py run. msc/raw/view/mixed/87df99711607dd60-components.csv. Predict ii from ff, if, fi for intact and diagnostic builds. Compare aligned bytes and counts of missing 16-byte windows.

Next — Prediction before transfer to 8a7b shared storage — intact main groups 0011, prefix 0101 and metadata 0000 across ff, if, fi, ii on both routes. Diagnostic mains may differ at disjoint sites. Validate on an independent graph.

### 2026-12-15 21:58:32 · msc · APFS sharing verified before the shared-output transfer
python3 msc/scripts/view_clones.py AREA share then audit for placement and gather. In parallel with CPU-only preparation of mix_probe.py run cpu 8a7b, mix_compile.py run emit and direct 8a7b and mix_device.py run build 8a7b. Retain msc/raw/view/*plane* and gather/plane-*.

Next — Compile, archive and score the shared-storage holdout before dispatch.

### 2026-12-15 21:59:12 · msc · 8a7b falsifies the ordinary main prediction
python3 msc/scripts/mix_compile.py run PHASE 8a7b for msc check trace native, then mix_native.py run 8a7b. msc/raw/view/mixed/components-shared.log.

Next — Run both 8a7b device panels. Compare relocation offsets relative to the start of each main.

### 2026-12-15 22:00:19 · msc · Mixed guard holds on shared outputs and relocations normalize
python3 msc/scripts/mix_device.py run trace 8a7b then run plain 8a7b. python3 msc/scripts/mix_offsets.py run 87df 8a7b. msc/raw/view/mixed/*-{offsets,verify}.csv.

Next — Audit and link the evidence. Next investigate late Metal function constants in original MSC and direct AIR to avoid multiplying translation work for known inputs.

### 2026-12-15 22:01:02 · msc · Mixed-format study audited before AIR specialization work
bash msc/scripts/mix_audit.sh audit > msc/raw/view/mixed/audit.log. MIXED.md gives the separate diagnostic ABI and exact runtime guard limits.

Next — Switch to AIR. Study optional Metal function constants in MSC and direct modules so a single library can retain dynamic fallback and multiple keys. Reuse the constant and replay hosts.

### 2026-12-15 22:02:22 · air · Apple optional function constant donor at the retained language level
metal -std=metal3.2 -mmacosx-version-min=15.0 -fmodules-cache-path=air/artifacts/constant/modules -c air/src/constant.metal -o air/artifacts/constant/optional.air then metallib and loop_panel.typed. air/artifacts/constant/optional.final.ll. Default module location failed, local cache worked. Compare agx/src/constants.m.

Next — Compare the native donor, a shorter initializer and CNST removal on the 64-word synthetic test before editing translated AIR.

### 2026-12-15 22:04:08 · air · Optional initializer works without an AIR constructor
python3 air/scripts/fc_control.py run prepare then run device. air/raw/constant/{controls,device}.csv. Retain prepare.log and missing-attribute.log. Remove static constructor/global copy, then compare exact donor and no-tag controls.

Next — Recover predicate and typed handles in Gather AIR, then inject the minimal initializer and optional choice on both routes.

### 2026-12-15 22:06:05 · air · Eight translated libraries with optional uint layouts built
python3 air/scripts/fc_edit.py run 87df 8a7b. air/raw/constant/*-{plan,lib}.csv and {gather,dual,unwrapped}.log. Existing AIR proof recovers root 5 + 32 once and 4 + 160 twice in each ordinary graph. Check signs against compiler keys, then reuse the same edits for trace copies.

Next — Test reflected key, all four specializations and omitted key for each of the two programs. Compare strict archive components before device comparison.

### 2026-12-15 22:07:45 · air · One-library requests pass 40 strict pipeline checks
python3 air/scripts/fc_archive.py run 87df 8a7b. air/raw/constant/*-native.csv and per-library times.csv. One opening for each of eight libraries. Use empty values then indices 0–3.

Next — Exercise the empty, matching and mismatched cases in the prior mixed-layout hosts. Measure function request costs on immediate reuse separately.

### 2026-12-15 22:09:12 · air · A single library serves four live layouts and the general fallback
python3 air/scripts/fc_grid.py run PHASE 87df 8a7b for build trace plain. air/raw/constant/grid/*-verify.csv and per-layout runtime archives. Reuse the exact view gate and mixed fixtures. Open two libraries per process, one per compiler.

Next — Compare reuse inside the same process, opening a new library, requesting redundant upper bits, and strict cross-archive acceptance.

### 2026-12-15 22:11:01 · air · Checkpoint before worktree-only space reclamation
air/raw/constant/reuse.log and check-repeat.log show the first reuse audit stopped before dispatch. xcrun now resolves MetalToolchain 27.3. Both 27.2 and 27.3 are mounted. Use explicit 27.2 bin directory for earlier research. User requested regenerable artifacts cleaned in this worktree only.

Next — Pause experiments. Inventory and clean regenerable worktree files with recovery notes. Then pin 27.2, rerun the failed audit and proceed to reuse tests.

### 2026-12-15 22:13:28 · audit · Local Cargo intermediate cleanup completed
From research/ ran python3 air/raw/storage/prune_build.py plan then apply. air/raw/storage/{before-df.txt,after-build-df.txt,targets.list,compiler-caches.csv}. Only 38 self-built Rust target directories with Cargo cache tags. No symlinks. Retain the dependency output used directly by sign_trace and all runnable tools.

Next — Consolidate regenerable derived outputs into verified compressed recovery storage in the same worktree. Leave original inputs and measurement logs alone.

### 2026-12-15 22:15:34 · audit · Generated-file recovery pilot verified
python3 air/raw/storage/collect.py plan then pack pilot, python3 scripts/derived.py verify, local release pilot, then restore rt/artifacts/placement/queue-direct/mixed/device. All paths worktree-local. Class inventory and candidate manifest under air/raw/storage/.

Next — Consolidate only inventoried generated images, CPU planes, replay copies and regenerable listings. Verify stored assets before releasing any originals.

### 2026-12-15 22:16:52 · audit · Repeated replay outputs stored and verified
python3 air/raw/storage/collect.py pack queue planes reference copies then python3 scripts/derived.py verify. See air/raw/storage/outputs-{pack,verify}.log.

Next — Release only rechecked loose outputs. Consolidate per-run Metal duplicates and text listings next. No research experiments running.

### 2026-12-15 22:19:51 · audit · Complete compressed set verified before release
python3 air/raw/storage/collect.py pack replay listing then python3 scripts/derived.py verify passed for 27,295 unique payloads over 227,535 generated paths. The parallel read during the pack stopped cleanly at a database lock after 49,140 releases. See library-{pack,verify}.log, outputs-release.log and release.csv in air/raw/storage.

Next — Resume from the recorded paths with a read-only store, then verify space and representative extractions.

### 2026-12-15 22:21:42 · audit · Cargo example intermediates and supplemental inventory
Inventoried debug and release examples with a Cargo cache tag. python3 air/raw/storage/objects.py discarded 1,569 .rcgu.o files (879,492,640 bytes). python3 air/raw/storage/extra.py plan enumerated 7,817 synthetic planes, staged local libraries and diagnostic text outputs. See objects.csv and extra.csv.

Next — Verify the remaining ledger and store before releasing the supplemental outputs.

### 2026-12-15 22:22:23 · audit · 227,504 generated paths compacted
python3 air/raw/storage/collect.py release queue planes reference copies replay listing then python3 air/raw/storage/verify_ledger.py. The ledger matches every catalog path and SHA. Explicitly left 21 active top-level listings and 10 pilot planes loose (33,032,058 bytes).

Next — Test a representative extraction of each class after the supplemental pack and verification.

### 2026-12-15 22:23:02 · audit · Additional generated outputs verified
python3 air/raw/storage/extra.py pack many reports staging then python3 scripts/derived.py verify passed with 28,495 unique blobs. See air/raw/storage/combined-{stats,verify}.log.

Next — Complete selective release and test a sample from every class, including preservation of pre-existing files.

### 2026-12-15 22:23:41 · audit · Worktree cleanup complete with verified recovery
Sequential extra.py release many reports staging, then verify_ledger.py and test_restore.py under air/raw/storage. All 235,352 entries accounted for. Nine representative files restored byte-exactly. See STORAGE.md and final-{du.tsv,df.txt}. Generated outputs, logs and the store remain ignored.

Next — Resume the optional function-constant archive audit with Apple LLVM 32023.922.4 pinned, then compare warm strict requests. Use scripts/derived.py window for saved panel checks.

### 2026-12-15 22:24:08 · air · Pinned AIR assembly reproduces the specialization set
export PATH using MetalToolchain-v27.2 bin. python3 air/scripts/fc_archive.py audit 87df 8a7b > air/raw/constant/pinned.log. Checked byte reconstruction and strict archive records after cleanup.

Next — Request the same keys from retained and reopened libraries, then deliberately cross archives and request unused upper bits.

### 2026-12-15 22:24:39 · air · Key identity and function requests measured on four Gather libraries
python3 air/scripts/fc_reuse.py run 87df 8a7b. See air/raw/constant/*/reuse.csv, reuse-errors.log, *-reuse.csv. Four rounds of ordinary and specialized requests with preloaded archives followed by a 5x5 cross and four high-bit aliases per library. No dispatch.

Next — Test if a stored function or a pipeline descriptor can avoid initial specialization work in another process. Establish version sensitivity separately.

### 2026-12-15 22:26:06 · air · Full saved Gather audit in bounded space
python3 air/scripts/fc_saved.py 87df 8a7b. First run lacked model CPU refs. Added those to the temporary window. See air/raw/constant/recovery2.log. No new dispatch.

Next — Try Metal 4 archive reads from a specialized descriptor. SDK MTLBinaryArchive.addFunction is for visible or intersection functions, so do not infer a compute entry is supported there.

### 2026-12-15 22:26:57 · air · Metal 4 opens the older archives but misses synthetic specialization
xcrun clang -mmacosx-version-min=26.0 -Wall -Wextra -O2 -fobjc-arc air/src/fc_four.m -framework Metal -framework Foundation -o air/artifacts/constant/four. Run four read on the init.metallib donor and old init/case archives. See air/raw/constant/probe4.{csv,log}.

Next — Create matched archives with an MTL4Compiler and pipeline dataset serializer and try a second process with the identical descriptor.

### 2026-12-15 22:27:46 · air · Metal 4 script captured, subsequent binary flush returned false
fc_four.m write init.metallib. See air/raw/constant/make4.log and make42.log, air/artifacts/constant/{probe4,probe42}/build/case-1.archive.script. Retried with absolute URL and explicit NSError after method. Same symptom.

Next — Isolate script-only and binary-only capture and run metal-tt on saved descriptor where feasible.

### 2026-12-15 22:28:09 · air · Split serializers enable cross-process Metal 4 hits
fc_four.m binary on init.metallib, then read via newArchiveWithURL from a new process. Script-only pass separately. See air/raw/constant/{make43,read43,script43}.csv and air/artifacts/constant/probe43/{build,read,scripts}.

Next — Test combined configuration without prior script serialization, inspect offline script compatibility and transfer to translated libraries.

### 2026-12-15 22:28:42 · air · Cumulative script builds a single five-state Metal 4 archive
Copy probe43/scripts/case3.archive.script to metal4/init.mtl4-json. metal-tt -target air64-apple-macosx26.6 -arch applegpu_g17s -pack-metallibs -pack-scripts -disable-disk-cache -verbose air/artifacts/constant/metal4/init.mtl4-json air/artifacts/constant/init.metallib -o air/artifacts/constant/metal4/offline0.archive. Save air/raw/constant/metal4/offline0.log.

Next — Validate against the 5 synthetic outputs and a high-bit key. Test both capture flags without script export.

### 2026-12-15 22:29:16 · air · Offline Metal 4 descriptor archive executes all included synthetic keys
four4 read with keys -1,0,1,2,3,4,5 and one metal4/offline0.archive. Compare exact output and canaries to init/case*.out. four4 dual sets both serializer flags and performs only the binary flush. See air/raw/constant/metal4/{test,dual}.{csv,log}.

Next — Transfer binary-only and descriptor-only captures to Gather. Compare offline and device archives in fresh processes including first use and missing keys.

### 2026-12-15 22:30:11 · air · Binary-only success reproduced with the dual-flag test executable
python3 air/scripts/fc_metal4.py run binary init. See air/raw/constant/metal4/init-binary.csv and host.csv. Same four4 executable and init library as failed dual configuration.

Next — Capture translated programs and test 5x5 device lookups before offline pack transfer.

### 2026-12-15 22:30:33 · air · All 20 standalone Metal 4 Gather captures succeeded
python3 air/scripts/fc_metal4.py run binary 87df 8a7b. See air/raw/constant/metal4/*-binary.csv, per-run commands and input digests. Same function keys, shapes and libraries as the previous API.

Next — Check diagonal, mismatches and native images, then test script serialization.

### 2026-12-15 22:30:47 · air · Matching Metal 4 archives load without a separate function request
python3 air/scripts/fc_metal4.py run load 87df 8a7b then run script 87df 8a7b. agx/scripts/extract over 20 independent archives. See air/raw/constant/metal4/{load,script}-panel.log, native4-extract.log, per-command JSON and CSVs.

Next — Translate all cumulative scripts with metal-tt, then test each offline archive on the device against matching and excluded values.

### 2026-12-15 22:31:33 · air · Offline packs for 20 translated functions hit exactly the intended keys
python3 air/scripts/fc_metal4.py run offline 87df 8a7b then run deploy 87df 8a7b. See air/raw/constant/metal4/{offline,deploy}-panel.log and per-program assets. Compared pg.sections per key against v3 and searched complete __TEXT in packs.

Next — Replay actual dispatch in the existing guarded harness. Include a missing-key pack to test dynamic fallback and use in-memory hashes to constrain disk use.

### 2026-12-15 22:33:28 · air · Full and sparse specialization packs prepared for replay
python3 air/scripts/fc_pack.py run 87df 8a7b then fc_launch.py run build. Used the emitted Metal 4 descriptor script with path substitutions only to package instrumented libraries. See air/raw/constant/metal4/{templates.log,*-files.csv,grid/hosts.csv}.

Next — Dispatch every layout against both packs in two shader programs. Require a real archive miss and the live-binding guard for the fallback cases.

### 2026-12-15 22:33:54 · air · Guarded diagnostic replay exposes cold specialization costs
python3 air/scripts/fc_launch.py run trace 87df 8a7b. All 16 trace runs passed, including absent valid keys in reduced packs. See air/raw/constant/metal4/grid/*-1-verify.csv and per-case run.log.

Next — Test ordinary dispatch, and isolate cache dependence by compiling unseen keys offline without first creating device PSOs. Compare cross-process lookup costs under reversed order.

### 2026-12-15 22:34:18 · air · Ordinary and diagnostic full-grid launches agree on both paths
python3 air/scripts/fc_launch.py run plain 87df 8a7b. See air/raw/constant/metal4/grid/*-0-verify.csv. Same dispatch, root tables, and 1,024 groups as original matched grid. Reused per-backend setup and selector.

Next — Use matched high-bit aliases unknown to earlier Metal 4 loads. Compare previously hit, previously missed, and previously unseen requests with a fresh process per leg.

### 2026-12-15 22:35:38 · air · Separate key economics and replay decisions audited
python3 air/scripts/fc_summary.py run 87df 8a7b. See air/raw/constant/metal4/{pilot,host-us,native}.csv. Compares fixed and specialized functions and archive components, checks canaries, literal outputs, and every gate classification.

Next — Test whether initial cost follows function identity even against an archive that lacks that identity. No disk cache flushing.

### 2026-12-15 22:35:44 · air · Unseen key panel compiled before device access
python3 air/scripts/fc_cold.py run prepare 30144 87df 8a7b. Two fresh key sets per library with a shared fallback. Only upper bits changed in a typed unsigned integer descriptor. See cold-build.log and *novel* commands, assets and programs in the two metal4 directories.

Next — Run device 30144 once. A new trial requires a new seed, because lookup itself can change later measurements.

### 2026-12-15 22:36:24 · air · A Metal 4 archive hit does not remove first specialization cost
python3 air/scripts/fc_cold.py run device 30144 87df 8a7b. See air/raw/constant/metal4/cold30144.csv, cold-run.log. Four processes per library. Compare 32 keys not previously requested, including eight deliberate misses followed by successful lookup in a different process.

Next — Compare AIR assembly by the two installed tool versions. Check both native identity and strict reuse in case version strings alone invalidate the expensive work.

### 2026-12-15 22:37:01 · air · Two verify-only writers isolate a two-byte version change
python3 air/scripts/fc_versions.py run prepare 87df 8a7b. Compare the two local Apple LLVM metal-opt executables. Re-read six bitstreams under both versions. See air/raw/constant/versions/{tools,verify}.csv.

Next — Before creating a pipeline from the changed libraries, probe reuse against the old v4 packs. Then archive the new versions and compare native components.

### 2026-12-15 22:37:35 · air · A two-byte AIR writer change breaks old archive reuse
python3 air/scripts/fc_compat.py run 87df 8a7b. New libraries and old matching Metal 4 archives were tested before creating new ones. See air/raw/constant/versions/compat.csv and metal4/*compat.log.

Next — Compare independently compiled components under the same device driver. Test direct API strict reuse and a deliberately varied metadata field if useful.

### 2026-12-15 22:38:01 · air · All twenty old and new MSC GPU components agree
python3 air/scripts/fc_versions.py run capture 87df 8a7b. Twenty strict new pipelines. See air/raw/constant/versions/components.csv.

Next — Identify the differing object bytes and finish the specialization recovery audit. Keep native versus key identity distinct.

### 2026-12-15 22:38:38 · air · Only opaque statistics bytes distinguish corresponding objects
python3 air/scripts/fc_stats.py run 87df 8a7b. Compare parsed sections and replace old statistics by new in memory only. See air/raw/constant/versions/stats.csv.

Next — Run the combined audit in bounded space, check the recovery guide and commit. Evaluate actual performance economics compared with early keys.

### 2026-12-15 22:39:42 · air · Combined specialization audit passed
bash air/scripts/fc_audit.sh > air/raw/constant/audit.log. Composed old and new API checks, bounded storage windows, Metal 4 device and offline packs, lookup history, compiler version drift and replay correctness.

Next — Finalize the reproduction commands and perform a local source-only commit. Refresh upstream before new timing work.

### 2026-12-15 22:40:25 · air · Specialization report and handoff before upstream check
SPECIALIZATION.md links the donor, controls, guarded Metal 4 replay, first-exposure panel and version experiment. air/raw/constant/audit.log is the latest complete audit. git diff --check passed.

Next — Refresh published work. Compare existing dynamic, early and late variants on matched timed Gather fixtures, with production-sized output checks and bounded disk use.

### 2026-12-15 22:42:03 · replay · Upstream refresh at 22:40 UTC
gh api pulls by update, PRs 193, 71, 45 and 228, frame-replay history and Git blob lists. Compare replay/raw/2240-{head,local}.tsv and 2240-pr193.patch. Current PR 45 is eaf228a. Captured commit list, source diff and review context.

Next — Move back to AIR and measure fixed and late Gather selections, in both orders, after successful pipeline admission.

### 2026-12-15 22:43:26 · air · Ten-arm paired timing host built
python3 air/scripts/fc_time.py run build. See air/raw/constant/metal4/timing/build.csv and air/src/fc_time*.inc. Use two stock controls, early fixed library, dynamic optional state and late keyed state per compiler. Ten rotations and eight independent output sets with checks for every bound heap.

Next — Run 87df float/float first, including SHA comparisons against the saved reference, then expand if clean.

### 2026-12-15 22:44:07 · air · Eight-copy timing pilot passed after correcting one expected setting
python3 air/scripts/fc_time.py run probe 87df. GPU execution completed. First read expected the original STUDY_SETS=1 rather than 8. Checked env delta against original and required exactly eight sets. Re-read the same 110 rows without a new dispatch. See time-{probe,fixed}.log.

Next — Run the full 16 schedules, reusing the pilot. Check for sign consistency on order reversal and changes exceeding duplicate differences.

### 2026-12-15 22:44:55 · air · Full optional-state timing panel does not show a generic gain
python3 air/scripts/fc_time.py run panel 87df 8a7b then fc_score.py run. See air/raw/constant/metal4/timing/{summary,directions,pairs}.csv. Sixteen schedules, ten rotated arms, ten timed trials each, eight dispatched output sets. All 12,800 end-of-run texture comparisons matched.

Next — One bounded order control. Break fixed predecessor relationships with all 90 ordered arm pairs once per layout, retaining identical bindings, timestamp checks and digest verification. Then stop Gather timing and pursue other mechanisms.

### 2026-12-15 22:46:03 · air · Balancing all ordered pairs leaves different outcomes on adjacent programs
python3 air/scripts/fc_balance.py run build and run panel 87df 8a7b. See air/raw/constant/metal4/balanced/{summary,pairs}.csv. Checked ten Latin-square positions per arm and all 90 non-self ordered pairs exactly once in each timed layout.

Next — Audit timing assets, report the negative result and leave Gather key timings. Reassess generic conversion work using the freshly rebased PR 45 reference.

### 2026-12-15 22:46:28 · air · Timing evidence audited before returning to the FP16 path
fc_time.py audit panel 87df 8a7b, fc_score.py audit, fc_balance.py audit panel 87df 8a7b. See SPECIALIZATION.md and air/raw/constant/metal4/timing-audit.log. No active experiments.

Next — Check the rebased native FP16 PR and target unresolved observable values or contracts. Continue isolating all new artifacts and avoid expanding old outputs.

### 2026-12-15 22:48:06 · msc · Residual FP16 trace pilot locates a raw path through sign extension
Compare 2240-pr45-files.tsv to git rev-parse fae81fc:PATH. Reuse demand-match/target/release/examples/vote_emit with STUDY_DEMAND=1 STUDY_TRACE=1 STUDY_VOTES=2 RECORD_MODULES=... on f842. See msc/raw/residual/pilot.log and msc/artifacts/residual/sample.*.

Next — Trace only remaining cases with exact returned-bitcode selection. Test whether arithmetic producers with canonicalized half inputs admit a stronger rule without losing NaN payloads on raw writes.

### 2026-12-15 22:48:50 · msc · Trace census of all remaining FP16 repairs
python3 msc/scripts/residual_trace.py run. Reuse private demand-match build, enable diagnostic keep traces, select only emitted modules by equality with returned DXIL. Save per-program module digests, source logs and msc/raw/residual/{rejections,pr45}.csv.

Next — Use the full MatMul fadd of two half widenings as the first producer predicate. Test an actual MSC-library expression against a fresh integer oracle for every half pair. Preserve arbitrary f32 control failures.

### 2026-12-15 22:50:53 · air · Producer isolation libraries built on the retained synthetic MSC ABI
python3 air/scripts/residual_pair.py run build. Reuse the x4 round shader and bounded sweep host for add, subtract, multiply, negated sum and raw binary32. Separate repaired, bare and observed FP32 PSOs. air/raw/residual/{programs,host}.csv. Original BC exact, old listing omitted nocallback. Fixed Objective-C array types.

Next — Pilot high half NaNs, arithmetic and arbitrary raw payload controls before a full pair sweep.

### 2026-12-15 22:51:28 · air · Signed dependency separates arithmetic from two negative controls
python3 air/scripts/residual_pair.py run 4. Repaired and raw half kernels plus observed FP32 in each command, 16,777,216 words per case. See air/raw/residual/summary-4-01234.csv and per-kernel frames, including first mismatches.

Next — Check all 2^32 input pairs for each positive operation in bounded buffers. Then measure a controlled AIR edit on real raw-store sites before building any generic emitter candidate.

### 2026-12-15 22:51:59 · air · Complete ordered half-add pair sweep passes on M5 Pro
python3 air/scripts/residual_pair.py run 1024 add sub mul, first leg completed. See air/raw/residual/add-1024.csv, .json, .extract. The three PSOs run on the same inputs, streamed in 1,024 ranges of 4,194,304.

Next — Finish other arithmetic and compare matching surviving add chains in two complete translated MatMul programs.

### 2026-12-15 22:52:30 · air · All three producer sweeps complete with sign counterexamples retained
python3 air/scripts/residual_pair.py run 1024 add sub mul. Reused input and guarded staging buffers across 3,072 chunks. See air/raw/residual/{full.log,summary-1024-012.csv} and each producer CSV.

Next — Use existing guarded MatMul replay to evaluate selective AIR variants and identity reprints on complete programs. Preserve untouched reference images.

### 2026-12-15 22:54:01 · air · Four real MatMul inputs each have sixteen matching producer chains
python3 air/scripts/residual_matrix.py run build. See air/raw/residual/matrix/{chains,modules}.csv. Resolve signed test, payload, both widenings, plain add and same-source fptrunc. Keep original, reprinted and controlled alternatives on demand, source, direct graph and optimized AIR.

Next — Run the existing PR 71 descendant guarded replay using fresh private copies and all 15 edge fixtures. Compare reference and round-trip native bodies before performance conclusions.

### 2026-12-15 22:57:14 · air · Kept first replay path refusal
air/scripts/residual_run.py run pilot exited 1 before dispatch. See air/raw/residual/matrix/pilot/layout-64-128-128/run.log. Switched to the original guarded.py temporary output convention and retained the failed attempt.

Next — Try the smoke panel in private staging and copy the generated measurements into ignored raw storage.

### 2026-12-15 22:57:31 · air · Whole matrix smoke and archive controls pass
python3 air/scripts/residual_run.py run smoke. Reused guarded frame-replay on layout-64-128-128, edge-inf and edge-nan. See air/raw/residual/matrix/smoke/{words.csv,layout-64-128-128/native.csv}.

Next — Check guards and stock equality over 15 adversarial inputs, then paired timing with reversed order.

### 2026-12-15 22:57:58 · air · All 15 adversarial matrix fixtures pass
python3 air/scripts/residual_run.py run edge. Generated arrays and timing logs in air/raw/residual/matrix/edge. Reused guarded_edge.make().

Next — Measure six ordinary shapes with CPU expectations, then reverse library and case order.

### 2026-12-15 22:58:30 · air · Forward run suggests a small effect on long matrices
python3 air/scripts/residual_run.py run forward. See air/raw/residual/matrix/forward/effects.csv. Corrected the lower size bound from the directgraph row, 9,926 minus 8,728.

Next — Reverse all 13 modes and six cases and score paired samples across orders.

### 2026-12-15 22:58:49 · air · K32 shows the largest marginal improvement, both orders
python3 air/scripts/residual_run.py run back then python3 air/scripts/residual_score.py run. See air/raw/residual/matrix/{back,comparisons.csv}.

Next — Check actual observed dimensions, particularly K32 on the two smaller, distinct programs. Compare both original and no-edit. Run audits before changing direction.

### 2026-12-15 22:59:48 · air · Producer match transfers across all three recorded layouts
Checked shapes/h{0,1,2}-{tagged,srcsrv,ssaBR,viewthrp}.metallib via residual_matrix.rewriter. The optimized independent writer uses LLVM 14 and the MSC-style reassociated payload shape after cleanup. Apple verify rejects its missing module flags.

Next — Reuse replay/scripts/shape_bench.py and shape_check.py against private copies. Preserve the 68-size table and CPU validation, compare two orders on disjoint bindings.

### 2026-12-15 23:00:58 · air · Twelve matched libraries and no-edit controls prepared
python3 air/scripts/residual_shapes.py run build. See air/raw/residual/shapes/{modules,chains}.csv. Audits through residual_score.py passed, see matrix-audit.log.

Next — Check strict archive equivalence and adversarial outputs in the existing synthetic descriptor-heap runner.

### 2026-12-15 23:01:18 · air · All twelve identity controls preserve native sections
python3 air/scripts/residual_shapes.py run diag. See air/raw/residual/shapes/diag/{native.csv,checked.json}. Existing recorded-shape replay, three programs, 14 modes and one or three accumulations.

Next — Test all 68 recorded dimensions in rotated blocks of 32 dispatches and both orders.

### 2026-12-15 23:02:11 · air · Shape-weighted producer result on the original tagged compiler
python3 air/scripts/residual_shapes.py run forward and python3 air/scripts/residual_weights.py run forward. 14 rotations of all 14 paths on 68 recorded dimensions. Logs in air/raw/residual/shapes/forward and forward-effects.csv.

Next — Reverse the order and check the relative effect, then measure one dispatch per command.

### 2026-12-15 23:03:00 · air · All four paths retain small benefits under reversed order
python3 air/scripts/residual_shapes.py run back and python3 air/scripts/residual_weights.py run forward back. See air/raw/residual/shapes/forward-back-effects.csv.

Next — Remove serial batching to test single-dispatch transfer. Inspect isolation before enabling an experimental private pre-DXIL rule.

### 2026-12-15 23:03:55 · air · Single commands amplify both the change and noise
python3 air/scripts/residual_shapes.py run one and python3 air/scripts/residual_weights.py run one. Same phases and data, one dispatch per command.

Next — Reverse the order again. Compare within each cohort only and keep the small effect in context.

### 2026-12-15 23:04:27 · air · Unbatched reverse confirms transfer within the cohort
python3 air/scripts/residual_shapes.py run oneback and python3 air/scripts/residual_weights.py run one oneback. See air/raw/residual/shapes/one-oneback-effects.csv.

Next — Audit raw data and commit this milestone. The measured standalone benefit warrants testing a narrow opt-in producer condition before DXIL.

### 2026-12-15 23:05:32 · air · Residual study audited before the WinMac prototype
bash air/scripts/residual_audit.sh with Apple LLVM 32023.922.4. See RESIDUAL.md and air/raw/residual/audit.log.

Next — Switch to msc. Implement a narrow tagged pre-DXIL decision in a private compiler with rejected forms retained. Check emitted byte identity with the gate off and run returned-module tests.

### 2026-12-15 23:08:38 · replay · Reprioritized for recorded matrix and tensor coverage
Paused the pre-DXIL producer extension after 3eda8de. Reviewed external matrix/README.md, kernels.metal, control.metal and native-abc/report.md in the preserved 08b545c5 scratch bundle, 972f9fd4/matrix isolation study, compiler-next handoff, PR 58 layout_simd and current replay scripts.

Next — Use a multi-capture coverage join and source-level recognizer. Test unchanged heap and exact rounding alternatives with hardware and overhead controls. Do not repeat the old square sweep.

### 2026-12-15 23:11:51 · replay · Name-independent packed tile scan found six candidates
python3 replay/scripts/matrix_survey.py run. Used existing local WinMac range::build census of 19,098 programs plus 2,734 compute containers. First table replay/raw/matrix-hardware/{inventory.log,compute.csv,keywords.csv}.

Next — Widen name extraction, inventory all floating-point FMA spellings, join three scale grids, opening event traces and 531-frame RT profile. Reject non-matrix reductions despite high counts.

### 2026-12-15 23:13:41 · replay · Eight independent capture tables joined to the entire 2,734 CS inventory
python3 replay/scripts/matrix_reach.py run. First draft filtered kind 0 and failed its cross-check. The prior activity schema also reports compute kind 2. Both now reconcile to all 744 work.csv active Cs entries. See replay/raw/matrix-hardware/{profiles,grids,coverage,windows,capture-inputs}.csv and reach-both.log.

Next — Check broader arithmetic lookalikes, optimize for the real grid and shape distributions, and test direct matrix hardware against a local FP16 library.

### 2026-12-15 23:15:31 · replay · Only one family dominates useful matrix products
python3 replay/scripts/matrix_context.py run context. Read single-matrix prior checks and checked all three frequency copies. The old batch-four rows have no GPU comparison and are excluded. See replay/raw/matrix-hardware/{prior.csv,bounds.log,shape-bounds.csv}.

Next — Export all 10 MatMul graphs plus packed lookalikes using the existing WinMac analysis. Test fusion and narrowing structure. Preserve the smaller dockside grids separately.

### 2026-12-15 23:16:04 · replay · Recovered live SSA for all ten named MatMul programs
python3 replay/scripts/matrix_context.py run graphs. Reused the direct module compiler offline. See replay/raw/matrix-hardware/ssa/{programs,refused}.csv. Early attempt stopped at unsupported atomic, then recorded refusals individually without re-emitting prior results.

Next — Trace producer-to-consumer edges through packed halves. Establish executable matrix-only paths on retained heap inputs and a native, zero-intermediate-copy ABI.

### 2026-12-15 23:18:13 · replay · Verified register coordinates for SIMD-group tails
python3 replay/scripts/matrix_build.py run compile laneB then run lane laneB. Compare ownership.csv and slots.csv in replay/raw/matrix-hardware/laneB. Initial laneA attempted vector assignment to the opaque storage type and failed. Use indexed components and the pinned Metal PATH.

Next — Use safe masked loads and stores in a single dispatch. Start with strict SIMD-group and MPP paths sharing the same descriptor table, old C epilogue and physical buffers.

### 2026-12-15 23:19:59 · replay · Six cooperative variants compile, including dynamic K=1
python3 replay/scripts/matrix_build.py run gpu v2. Saved v1 failed source and log locally. Fixed K=1 is rejected by the SDK assertion for a multiple of 16. Cooperative tensor copy construction also failed. Used dynamic views with first extent one and row stride K, separate initialized cooperative tensors and per-element transfer.

Next — Load strict archived pipelines and compare retained f16, six-switch and MSL controls. Preserve raw outputs including any errors, and inspect surviving cooperative AIR calls.

### 2026-12-15 23:21:27 · replay · First exact cooperative trajectories on three real layouts
python3 replay/scripts/matrix_device.py run build fixture then run v2 pilot. Reused private bench-study and shape_bench.py. See replay/raw/matrix-hardware/pilot/{results,differences,native}.csv.

Next — Check all 68 layouts and exceptional values including midpoints, tails, prior C, subnormals, infinities and signed zeros. Then time steady sequences.

### 2026-12-15 23:21:56 · replay · All recorded matrix dimensions executed on both hardware APIs
python3 replay/scripts/matrix_device.py run v2 all. See replay/raw/matrix-hardware/all/{results,differences,native}.csv and outputs.bin. All 68 shapes in fractional and small-integer modes.

Next — Challenge with signed zero, cancellation, denormals, arbitrary raw data, very large values and repeated accumulation. Keep exact and non-equivalent timings separate.

### 2026-12-15 23:22:28 · replay · Original test runner rejects long-K midpoint plans
python3 replay/scripts/matrix_device.py run v2 stress. The preexisting shape harness refuses mode 3 when K differs from four, before dispatch. See stress.log. Compiled the corrected repeated quartet as private mode 6 with run build midpoint.

Next — Run the corrected fixture in stressDense and store full outputs.

### 2026-12-15 23:22:59 · replay · Both K=1 schedules match all 456,240 stress words per path
python3 replay/scripts/matrix_device.py run v2 stressDense. Six layouts, six data patterns, one and three dependent accumulations. See replay/raw/matrix-hardware/stressDense/outputs.bin and differences.csv.

Next — Check the shifted A, separate allocation case, and time matched sequences on the precise dockside grid distributions using preserved sequence.inc.

### 2026-12-15 23:23:20 · replay · Shifted split-source layout matches the matched input case
python3 replay/scripts/matrix_device.py run v2 split. Check replay/raw/matrix-hardware/split/differences.csv and outputs.bin.

Next — Replay the smaller 15/33/33 sequences with both API paths and an identical baseline duplicate in balanced orders.

### 2026-12-15 23:24:27 · replay · Exact SIMD schedule wins only the narrow dockside shape in the first trial
python3 replay/scripts/matrix_sequence.py run build then run dock v2 0 2 30 0. Reused sequence.inc with real 15/33/33 grid counts, modeled dimensions, integer views, barriers between triples, stable output checks every trial and a balanced Latin square. See replay/raw/matrix-hardware/dock/{medians,outputs,timing}.csv.

Next — Complement the order and repeat using float and integer layouts. Isolate a matching 8×8 ordinary ALU path before drawing arithmetic conclusions.

### 2026-12-15 23:24:41 · replay · Complemented timing agrees on all three integer-view sequences
python3 replay/scripts/matrix_sequence.py run reverse v2 0 2 30 1. Reversed program order and complemented variant order. See replay/raw/matrix-hardware/reverse.

Next — Measure float layouts on the same modeled sequences, then put the non-matrix arithmetic in exactly the same thread ownership.

### 2026-12-15 23:24:59 · replay · Integer vs float layout does not erase the narrow exception
python3 replay/scripts/matrix_sequence.py run floats v2 1 2 30 0. Same code and groups as dock. See replay/raw/matrix-hardware/floats/medians.csv.

Next — Check shifted allocation and use-weighted 68 shapes including M=200 absent from dockside. Separate matrix work from changing texture operations and lane participation.

### 2026-12-15 23:25:50 · replay · Weighted serial estimates across 68 recorded sizes
python3 replay/scripts/matrix_device.py run v2 timing then python3 replay/scripts/matrix_rates.py run timing. See replay/raw/matrix-hardware/timing/{weights,rates}.csv. 10 rotated trials per shape with 16 serialized dispatches and two warm-ups.

Next — Validate ALU, register mapping, buffer access and fence controls. Retain the actual GPU references, compare direct unrolled work at fixed threads and memory access.

### 2026-12-15 23:27:49 · replay · Eight-capture and six-kernel comparison verified
bash replay/scripts/matrix_hardware.sh audit. First attempt unexpectedly included rates.csv and weights.csv written after the fixture ledger. The corrected audit independently recomputes both derived files and checks the original manifest. See replay/raw/matrix-hardware/audit2.log and MATRIX.md.

Next — Next test same-lane ALU controls with the same heap, matched hardware sources and exact rounding. Deepen recognition and coverage for the three vector shaders. Keep original measurement code immutable.

### 2026-12-15 23:31:37 · replay · Matched controls pass pilot
Test matrix attribution by replacing cooperative arithmetic with direct two-column lanes, matched shuffled lanes and four-column lanes. Also fill the unused half of the 8x8 tile with a guarded second pair for N=3. Run python3 replay/scripts/matrix_controls.py run c1 build and then c1 pilotControl. See replay/src/matrix_controls.metal, replay/raw/matrix-hardware/{c1,pilotControl}.

Next — Check all sizes, shifted allocations and stress data before timing controls.

### 2026-12-15 23:32:33 · replay · Lane and pair controls preserve captured arithmetic
Test new mappings on the full cases. python3 replay/scripts/matrix_controls.py run c1 LABEL for allControl, splitControl, stressControl. Per-word audit in replay/raw/matrix-hardware/LABEL/{outputs.bin,differences.csv}.

Next — Compare same views, sequence and barriers, then all 68 sizes. Check both load and arithmetic attribution.

### 2026-12-15 23:33:12 · replay · Direct arithmetic beats matrix instructions on narrow dispatches
Test whether cooperation explains the N=3 win. python3 replay/scripts/matrix_controls.py run c1 followed by dockControl 0 2 30 0, revControl 0 2 30 1, floatControl 1 2 30 1 or timingControl. See corresponding replay/raw/matrix-hardware directories.

Next — Measure barrier sensitivity on independent inputs. Then improve the exact hardware control by reusing a loaded 8×8 tile per eight steps and explicitly probe half accumulation.

### 2026-12-15 23:33:29 · replay · Barrier controls leave the ranking intact
Bound extra synchronization cost at matched dispatch counts. Run python3 replay/scripts/matrix_controls.py run c1 freeControl 0 0 30 0 and strictControl 0 1 30 1 from research/. Compare dockControl policy 2.

Next — Save these controls, then measure exact hardware alternatives with cooperative operand reuse.

### 2026-12-15 23:35:40 · replay · MPP cooperative inputs restrict tile shape
Test retaining both operands across full exact inner loops. python3 replay/scripts/matrix_reuse.py run b1 build failed for 16×16×16. Preserve replay/artifacts/matrix-hardware/b1/failed.metal and replay/raw/matrix-hardware/b1/compile.log. Use b2 build for 16×16×32 with separate masked operands and an 8×8 SIMD alternative.

Next — Create the b2 pipelines and compare explicit rounding with half destinations on the pilot.

### 2026-12-15 23:36:11 · replay · Tensor reuse fails first correctness gate
Run python3 replay/scripts/matrix_reuse.py run b2 pilotReuse. Two static cooperative inputs from indexed component views, strict arithmetic, one outer product per rounding. Raw replay/raw/matrix-hardware/pilotReuse.

Next — Isolate MPP cooperative input coordinates, validity, and reduction using a standalone diagnostic before deciding how to measure hardware reuse.

### 2026-12-15 23:36:56 · replay · Deployment version fixes cooperative input arithmetic
Inspect installed MPP __impl/MPPTensorOpsMatMul2dImpl.h get_multidimensional_index and target conditional. Run python3 replay/scripts/matrix_version.py run b3 26.2 then python3 replay/scripts/matrix_reuse.py run b3 pilotReuseB. Source unchanged from b2.

Next — Test full and stress inputs on b3. Measure coverage of input coordinates directly at both deployment versions before generalization.

### 2026-12-15 23:37:27 · replay · F16 matrix destinations expose midpoint rounding
Compare reused tiles on all inputs with python3 replay/scripts/matrix_reuse.py run b3 allReuse then splitReuse and stressReuse. See replay/raw/matrix-hardware/stressReuse/differences.csv.

Next — Time these matched alternatives. Check cooperative coordinates before attributing the target effect. Isolate double rounding with deterministic finite operands.

### 2026-12-15 23:38:04 · replay · Reusing operands helps SIMD and hurts this MPP mapping
Run python3 replay/scripts/matrix_reuse.py run b3 with dockReuse 0 2 30 0, revReuse 0 2 30 1 and timingReuse. Compare matched shuffled arithmetic mxblock, direct mxvec and dynamic mpstep.

Next — Verify exact operand coverage in the minimal probe. Keep this comparison distinct from unequal full-dot tests and investigate a leaner MPP arithmetic path.

### 2026-12-15 23:38:22 · replay · Input coordinates truncated at old MPP deployment target
Remove multiplication and tensor data entirely. python3 replay/scripts/matrix_coordinates.py run build then run probe. Use the same shader, 32 threads, MPP descriptor 16×16×32, target 26.0 vs 26.2 only. See replay/raw/matrix-hardware/coords{0,2}/locations.csv.

Next — Audit the stage, preserve the failure, and move to pre-DXIL recognition and active vector coverage. Follow up with directed midpoint arithmetic and leaner device MPP.

### 2026-12-15 23:39:06 · replay · Audit complete before semantic recognition
Run bash replay/scripts/matrix_reuse.sh audit to check shader and host identities, 26.0 failure and 26.2 fix, guard, result and timing files. Summarize in MATRIX.md with controls and prior weighted comparisons.

Next — Move to direct graph checks. Read direct SSA helpers then prove recurrence links and operand layout, count deliberate counterexample rejections, and inspect vector geometry. Preserve all b2 and b3 artifacts.

### 2026-12-15 23:41:43 · direct · Pre-DXIL pairing survives half packing
Test whether the actual data flow can separate tiled and vector programs without shader names. python3 replay/scripts/matrix_pattern.py diagnose. Trace byte provenance across integer permutes, shifts, packing and half narrowing. See replay/raw/matrix-hardware/pattern0.log.

Next — Require complete Cartesian products, both loop backedges, outputs and precise rounding. Test mutations and make the resource/layout gap explicit.

### 2026-12-15 23:42:42 · direct · Tile recurrence matcher traces both backedges
Run python3 replay/scripts/matrix_pattern.py run with no program names in acceptance logic. Require 16 independent accumulators, two complete 4-by-4 products, 64 guarded half sources, zero initial values, two loop edges and final additions. See replay/raw/matrix-hardware/{pattern,chains}.csv.

Next — Scan the complete compute census and test rejection sensitivity, especially accepting a correct local recurrence with the wrong storage mapping.

### 2026-12-15 23:44:15 · direct · Arithmetic match is necessary but insufficient
Run python3 replay/scripts/matrix_mutations.py run. Across six exports and three FP16 graphs, mutate one relationship while preserving instruction counts. See replay/raw/matrix-hardware/pattern-mutations.csv.

Next — Check resource indices, uniform phases, lane ownership and exact K order in actual exported graphs for all recorded sizes. Continue the streaming compute scan without starting a second copy.

### 2026-12-15 23:47:00 · direct · E457 needs path-sensitive address checks
Apply the first version of matrix_route.Route.check_control to the three retained graphs. Propagate data dependence from typed loads and LDS to the union of branch and address inputs.

Next — Preserve the static counts and dynamically trace taint along actual predecessor edges, fail on any executed address or branch reading it. Continue the corpus scan.

### 2026-12-15 23:48:06 · direct · Scalar workload triggers a logical B extent failure
Generate instrumented control and address traces with python3 replay/scripts/matrix_route.py run route1 pilot. Retain the original failed run. Per-input marks flow to 30 ambiguous e457 address/control values to check only the chosen predecessor.

Next — Retain address identity for padding, require physical backing and exclude padding from all committed results. Measure the exact extra footprint. Validate the inferred padding behavior on GPU.

### 2026-12-15 23:48:31 · direct · A padding tag isolates one extra B half
Retain physical view bounds while tagging reads beyond the logical matrix as invalid for any active output. Run python3 replay/scripts/matrix_route.py run route2 pilot on the three retained graphs with slots 39,0,137 in two flag modes.

Next — Run all 68 sizes and negative wiring controls. Test poisoning that single value on the GPU using the existing host.

### 2026-12-15 23:49:05 · direct · Address model covers 68 recorded sizes
Run python3 replay/scripts/matrix_route.py run route2 all at each dimension on integer slot 39 and float slots 0 and 137. Per-thread control flow, concrete index tags, barrier phases, LDS conflicts, C read and single-writer checks. See replay/raw/matrix-hardware/route2/all*.csv.

Next — Test padding and deliberate last-legal-word changes on GPU. Run the layout and barrier mutants against the generated traces.

### 2026-12-15 23:49:20 · direct · Full pre-serialization census finished with refusals
Run python3 replay/scripts/matrix_scan.py run. Stream through all 2,734 local compute containers with the existing study exporter, reusing existing graphs and keeping only row-level hashes and diagnostics in replay/raw/matrix-hardware/survey-graph.jsonl.

Next — Inspect all 482 refusals via a read-only isolated exporter. Check actual sizes and addition chains for competing FP32 rectangles. Complete the B padding probe first.

### 2026-12-15 23:50:05 · replay · GPU poison test agrees with the predicted dead read
Run python3 replay/scripts/matrix_padding.py run padA. Replace the first half after B with eight patterns including signed zeros, subnormal, maximum finite, infinities and NaNs. Positive control changes the last valid half instead. All 32 recorded e457 sizes, integer and float views, stock, FP16, six, four-column, SIMD reuse and MPP step.

Next — Retain the CPU trace and run the three wrong-layout controls on every active graph. Complete the coverage check on refused and non-matching graphs.

### 2026-12-15 23:50:31 · direct · Routing checks reject all nine retained storage and sync mutants
Run python3 replay/scripts/matrix_route_checks.py run badRoute on each retained graph. Mutants change one read index, zero a store or disable the first barrier without changing arithmetic. See replay/raw/matrix-hardware/badRoute/checks.csv.

Next — Extend read-only graph inventory to atomics and global constants in a fresh temporary build. Search for alternate product/reduction networks and measure the properties of the vectors.

### 2026-12-15 23:52:21 · direct · Coverage reaches 1,015 of 1,016 observed compute IDs
Run python3 replay/scripts/matrix_missing.py run extra1 build then run extra1 run. A private inventory-only export carries global and atomic records. Temporary build and graphs release space immediately. See replay/raw/matrix-hardware/extra1/complete.csv.

Next — Audit the direct reduction geometry in high-arithmetic graphs. Distinguish element products with shared operands from genuine long repeated matrix dots and independent vector work.

### 2026-12-15 23:56:09 · direct · Broader screen narrows active FP32 candidates
Run python3 replay/scripts/matrix_geometry.py run with SHA-checked graph regeneration and per-program retained metrics. Inspect replay/raw/matrix-hardware/geometry.csv. Follow explicit FP32 products, FMad/FMA and adds to ordered windows. Search operand grids.

Next — Inspect the actual BC7 sources, masks, store uses, order and profile frequency. Cross-check observed graphics stages with inventory-only graphs. No transformation follows from counts.

### 2026-12-15 23:57:27 · direct · BC7 exposes a small symmetric FP32 matrix
Inspect the only active hit with 4-by-4 sharing of eight-term windows. Reconstruct ba2e from the recorded graph SHA using matrix_geometry.recover. Inspect the first select, multiply and the FMad chains. Check the isolated graphics build with python3 replay/scripts/matrix_stages.py run graphics1 pilot.

Next — Verify the complete 16-term geometry, control and live uses on disk. Finish scanning the graphics stages. Test FP32 operand support and rounding feasibility before benchmarking anything isolated.

### 2026-12-15 23:58:33 · direct · Observed graphics programs screened
Run python3 replay/scripts/matrix_stages.py run graphics1 full. Temporarily copy only the private study source, record inventory graphs without emitting game code, and join three openings and the stationary render binds. See replay/raw/matrix-hardware/graphics1/{metrics,graphics}.csv.

Next — Inspect skinning, the BC7 Gram product, and raymarch reconstruction sharing. Keep these separate from the three tiled and three vector compute families.

### 2026-12-15 23:59:21 · direct · Recognition, routing and cross-stage inventory audited
Run bash replay/scripts/matrix_recognition.sh audit. Link MATRIX-MATCH.md to MATRIX.md and the index. Check compiler identities, mutation and census tables, repeat bounded CPU route tests and compare GPU array readbacks.

Next — Continue with the non-GEMM candidates and the active vector reduction families. Give priority to shared weights, arithmetic order and actual group layout.

### 2026-12-16 00:01:33 · direct · Cross-lane data dependencies limit skinning and lighting
Run python3 replay/scripts/matrix_sharing.py run on 169 graphs. Trace lane-origin and indexed-load paths through the products of the most-reused four- and eight-term vectors. See replay/raw/matrix-hardware/sharing.csv and selected private graphs in artifacts/matrix-hardware/outside.

Next — Verify complete versus partial dot paths and the Gram product, then prioritize actual 7de0, b22a and 3d65 vector geometry. Preserve the distinction between possible dependencies and per-lane inequality.

### 2026-12-16 00:02:41 · direct · Recovered a ten-output Gram contraction and five nine-term channel products
Run python3 replay/scripts/matrix_gram.py run after matrix_sharing.py. Verify first exponent-zero gate and product, 15 or 8 DXIL opcode-46 operations, exact vector identity and terminal uses. Per-source evidence in replay/raw/matrix-hardware/{contractions,symmetric}.csv.

Next — Use a small numerical witness for all-FP32 matrix contraction order. Keep this low-coverage case distinct from FP16. Then recover the active vector layouts and test available M5 paths.

### 2026-12-16 00:03:34 · replay · Strict MSL still permits multiply-add contraction
Compile the Gram arithmetic witness with python3 replay/scripts/matrix_version.py run gram1 26.2 matrix_fp32.metal. Save gram1/original.metal privately. Rebuild with an explicit volatile product as gram2. Compare each shader.ll.

Next — Run finite and exceptional values against CPU and GPU contraction-order controls using the same archive driver. Keep results separate from captured-program timing.

### 2026-12-16 00:04:50 · replay · FP32 matrix contraction preserves finite fused cases in the witness
Run python3 replay/scripts/matrix_fp32.py run gram2. A 16-sample Gram arithmetic control compares strict SIMD float, strict MPP float, fused and explicitly separate scalar paths with two CPU references. See replay/raw/matrix-hardware/gram2/{results,values}.csv.

Next — Measure paid redistribution on a small control or show a complete guard. Check that the retained shader actually uses fused FP32 before inferring eligibility. Prioritize the active vector workloads next.

### 2026-12-16 00:07:25 · msc · BC7 and vector routes reach MSC with the expected fused operations
Run python3 replay/scripts/matrix_fixtures.py run cases1 build then run cases1 libraries. Reuse corpus conversion, PR58 and existing rooted dumps. Count AIR calls allowing optional fast-math flags. Retain the failed literal count in libraries-token-negative.csv.

Next — Record BC7 dependency chains against AIR. Estimate the end-to-end cost of carrying register-resident panels through the shared matrix API, then return to the active vector hosts.

### 2026-12-16 00:08:05 · msc · Ten guarded FP32 chains survive into MSC AIR
Run python3 replay/scripts/matrix_gram_air.py run, parse the actual rooted retranslation, verify each exponent mask and first select, reconstruct operand series. See replay/raw/matrix-hardware/cases1/symmetric.csv.

Next — Test register redistribution on identically supplied 8×8 groups and compare to lane-local FP32. Then switch to the higher-frequency vector work.

### 2026-12-16 00:11:33 · replay · Measure the cost of sharing BC7 contraction inputs
Test whether diagonal subtiles can amortize cross-thread exchange. Run python3 replay/scripts/matrix_gram_cost.py run cost1 measure on 16,384 four-by-sixteen panels at 64 threads per group. See replay/raw/matrix-hardware/cost1/{summary,diff,hashes}.csv.

Next — Recheck artifacts, document the screening and then investigate vector–matrix dispatches.

### 2026-12-16 00:12:15 · replay · Checkpoint the FP32 screen and move to the active vector family
Run bash replay/scripts/matrix_secondary.sh audit. Link the graph screen, rooted DXIL, controlled FP32 fidelity and transfer-cost tests from MATRIX-MATCH.md.

Next — Trace active vector dispatch layouts and reductions before deciding how to test both cooperative paths.

### 2026-12-16 00:14:44 · replay · Bound adjacent eight-row vector batches using observed dispatch order
Prior texture-fence survey confirms descriptor permutations and has no vector input dumps. Run python3 replay/scripts/matrix_vector_grid.py run. Check every direct grid in the three scale tables and the four shared-input recurrences against the live SSA. See vector-{runs,grids,bounds,source,profile}.csv under replay/raw/matrix-hardware.

Next — Validate the ABI and K reduction on real FP16 and current MSC libraries with generated vectors, especially nonzero segments and the transpose boundary at 128.

### 2026-12-16 00:17:28 · replay · Replay real vector DXIL and isolate the first 128 positions
Run python3 replay/scripts/matrix_vectors.py run vec1 pilot with the existing PR71 archive helper. Bind separate A/B/C via slots 2/0/1, 1/0/2, 1/2/0, 256 terms, 32 outputs, current and optimized FP16. See vec1/timing.csv and records.bin.

Next — Check the pair order, inputs, routed wave size and second segments before claiming numerical equivalence.

### 2026-12-16 00:18:09 · replay · Validate descriptor orders, typed views and segmented vector writes
Run python3 replay/scripts/matrix_vectors.py run vec2 views. Generate 48 columns, segments 0 and 1, two view and slot combinations and seven stimuli including nonfinites. Check replay/raw/matrix-hardware/vec2/diff.csv.

Next — Identify a working reduction model using full bit patterns and separated finite counterexamples, retaining the GPU baseline as oracle.

### 2026-12-16 00:19:06 · replay · Reject simple reduction-order explanations for b22a
Run python3 replay/scripts/matrix_vector_order.py run vecorder1 vec1 vec2. Recreate deterministic pilot inputs with the retained generator and check 1,920 five-stage XOR-style FP32 or half-rounding schedules against the captured GPU words. See vecorder1/models.csv.

Next — Compare the actual per-lane partial and per-wave sum with an independent scalar control, then inspect the source wave mode and rooted capture.

### 2026-12-16 00:20:04 · replay · Locate all 187 ordinary b22a disagreements at a legacy conversion
Run python3 replay/scripts/matrix_vector_trunc.py run trim1 vec1 vec2. Check the four DXIL waveActiveOp→legacyF32ToF16 edges and the corresponding AIR sum, finite clamp, mantissa mask and narrowing in current and optimized. Compare previously saved outputs, see trim1/models.csv.

Next — Establish which original wave mode and conversion the captured program has and test K dependence. Then compare matrix implementations at common ABI and grid sizes.

### 2026-12-16 00:22:09 · replay · Trace original Wave64 half reductions through WinMac’s simulator
Run python3 replay/scripts/matrix_wave_tree.py run vectorTree1. Copy the existing experimental exporter into a temporary directory, log the masks entering half in wave.rs, decode actual native containers via range::build, retain only the study executable and logs.

Next — Validate every level and simulate adjacent half additions for controlled finite inputs, with a distinct result column for the translated implementation. Check retained capture libraries separately.

### 2026-12-16 00:22:59 · replay · Compare captured rooted vector shaders with both recompilations
Run python3 replay/scripts/matrix_vector_capture.py run vcap1 vec3. Reuse the size-checked PR58 conversion, confirm identical root signatures for each program, and test current, FP16 and earlier DXIL at 12 transpose K choices including segments, pulses and subnormal distributions. See vcap1/layout.csv and vec3/diff.csv.

Next — Quantify source tree differences at effective K≤128 separately. Use real WinMac as timing and translation reference and retain a distinct source model.

### 2026-12-16 00:24:06 · replay · Quantify the difference between original wave dependencies and host arithmetic
Run python3 replay/scripts/matrix_vector_rdna.py run vsource1 vec3. For the eight transpose sections check each mask pair, require the final live low lanes to combine both halves and reject duplicated high results. Recreate inputs and compare the host and adjacent-half software models. See vsource1/tree.csv and vec3.csv.

Next — Record an audit for the active vector path and compare on-device ALU, segmented matrix and ordinary matrix alternatives. Keep captured and modeled references separate.

### 2026-12-16 00:24:56 · replay · Checkpoint the vector ABI, Wave64 trace and reference data
Run bash replay/scripts/matrix_vectors.sh audit after the secondary harness. See MATRIX-VECTOR.md and replay/raw/matrix-hardware/vectors-audit.log.

Next — Benchmark single-call alternatives using the existing modeled ABI. Account for loading, extra lanes, shuffles and scratch in the hardware controls.

### 2026-12-16 00:27:24 · replay · Direct one-row MPP vector descriptor fails on the target
Compile python3 replay/scripts/matrix_version.py run vmetal1 26.2 matrix_vector.metal on the preserved vmetal1/original.metal, then vmetal2 on the updated source. Keep dynamic K and N=16.

Next — Run both whole-block and partitioned native dot products and a matched single-SIMD arithmetic alternative against captured-library references.

### 2026-12-16 00:27:48 · replay · First actual vector GPU alternatives at both references
Run python3 replay/scripts/matrix_vector_call.py run vmetal2 vone1 pilot. Same descriptors and dispatch geometry, 32 columns, K=256. Compare current, optimized, one SIMD arithmetic for both orders, and one or eight subgroups via SG or MPP at M=8 with logical M=1.

Next — Broaden K and segment coverage, stress large widths and time the paths. Test diagonal scaling to preserve per-term rounding.

### 2026-12-16 00:28:23 · replay · Single-call vector tradeoffs with all measured group counts
Run matrix_vector_call.py run vmetal2 with voneSweep sweep, voneEdges edges, and voneTime timing in replay/scripts. Check separate host and source comparisons in fidelity.csv. All trials on full 16-column grids at sampled group counts, generated K, separate inputs and output.

Next — Scale the rows of B with a diagonal tensor and keep the source rounding and reduction boundaries. Compare against matching ordinary staging, then investigate the raw-address assumption.

### 2026-12-16 00:29:46 · replay · Recover exact per-product rounding with diagonal scaling
Run python3 replay/scripts/matrix_vector_diag.py run vdiag2 diag1 pilot. Form diag(A) × B by segments. Keep raw float products in shared memory, then combine with the two distinct trees. Prior vdiag1/original.metal failed the MPP 16×16×16 dual-cooperative constraint. Use a device right operand in vdiag2.

Next — Check numerical stress, small K and measured grid counts. Compare to a staged ALU control and seek a way to avoid intermediate shared storage.

### 2026-12-16 00:30:41 · replay · Measure single-vector diagonal scaling and shared-memory costs
Run matrix_vector_diag.py run vdiag2 with diagSweep sweep, diagEdges edges and diagTime timing. Compare host and source targets for two native and two scalar controls. Inspect diagTime/summary.csv and per-stimulus fidelity.csv.

Next — Challenge with sparse exceptional values and seek a lower-traffic path. Verify raw pointer viability and texture-only alternatives for deployment.

### 2026-12-16 00:32:51 · replay · Recheck the typed ABI and find a sparse nonfinite failure
Run matrix_vector_abi.py run vdiag2 for vstrictSweep sweep, vstrictEdges edges, vstrictViews views and vstrictSparse sparse. Recreate descriptor/host.rs view_stride and view_kind, offsets 256/512/768 in backing objects, signed and unsigned integer and float. See vstrictSparse/special.csv, the abi.csv checks and input guards.

Next — Test a guarded implementation with no uncharged prepacking, and a texture-only arithmetic control with an equivalent four-output mapping.

### 2026-12-16 00:34:26 · replay · Guard matrix scaling and disentangle raw addresses from arithmetic
Run matrix_vector_guard.py run vg2 with vgpilot pilot, vgViews views, vgSparse sparse and vgTime timing. Use synthetic ABI-correct signed, uint, float view data, nonzero physical offsets, and per-panel nonfinite checks. Compare typed and raw four-output kernels against the same replay.

Next — Measure shorter lengths and exact timing at the captured grids with an interleaved, disjoint replay. Review additional approaches to avoid threadgroup staging.

### 2026-12-16 00:35:03 · replay · Pilot short K on the LDS variants
Run python3 replay/scripts/matrix_vector_short.py run vg2 vsPilot pilot. K=32,128,224 and two groups per dispatch, integer inputs. The original AIR can exit before its barriers so whole device SIMD-group participation is the initial boundary.

Next — Stress K across all six short choices and 32, 1,936 or 1,952 columns. Measure full mixed dispatch counts.

### 2026-12-16 00:35:31 · replay · Short-K sensitivity and legal whole-subgroup controls
Run python3 replay/scripts/matrix_vector_short.py run vg2 with vsCheck check and vsTime time. Across the two LDS programs, vary K=32,64,96,128,192,224 across generated cases and use actual full-width grid counts at K=32,128,256 for timings.

Next — Use the exact recorded order for 89 disjoint generated dispatches to reduce repeated-buffer timing bias. Compare typed/raw and a duplicate FP16 control.

### 2026-12-16 00:36:50 · replay · Replay recorded vector order at one conditional length
Run python3 replay/scripts/matrix_vector_schedule.py run vsBatch128 128 0 0 -1 2. Use 89 separate fixtures in observed lo frame 42 order, N=16×groups, K=128, disjoint resources and a single serial encoder. Rotate 12 variants over 24 trials. See vsBatch128/{summary,diff}.csv.

Next — Test short and full K and the reverse order, with and without inter-dispatch barriers. Preserve sequence records, then check sparse and subnormal numerical corners.

### 2026-12-16 00:37:25 · replay · Vary assumed K and scheduling on the captured grid order
Run matrix_vector_schedule.py run vsBatch32 32 0 0 -1 2, vsBatch256 256 0 0 -1 2, vsBatchRev 128 0 1 -1 2 and vsBatchSync 128 1 0 -1 2. Same 89-call schedule and stable-output checks, no extra CPU packing pass.

Next — Compare these outputs with independent CPU models and check signed zero, finite overflow, payloads and cancellation. Capture the schedule and interface assessment in MATRIX-VECTOR.md.

### 2026-12-16 00:38:18 · replay · Check both CPU references over all five measured schedules
Run python3 replay/scripts/matrix_vector_model.py run vm1. Rebuild generated inputs from the recorded dispatch plans and evaluate both finite reference trees offline. Compare raw words with each archived readback, see vm1/diff.csv and vm1/schedule.csv.

Next — Challenge extreme finite values and signed-zero propagation. Finish the vector report, audit and commit before switching to a further hardware or coverage question.

### 2026-12-16 00:39:33 · replay · Find a signed-zero corner surviving the nonfinite guard
Run python3 replay/scripts/matrix_vector_stress.py run vg2 vse1. Test 14 added stimuli including large cancellation, signed zeros, clamp thresholds, arbitrary finite bits, overflows and payloads. See vse1/extremes.csv.

Next — Test a precise second-segment fallback at the output and rerun device and schedule checks. Preserve a result showing when matrices were actually used.

### 2026-12-16 00:40:35 · replay · Correct later-segment negative zeros on the device
Run python3 replay/scripts/matrix_vector_signed.py run vsign1 with signStress stress, signSparse sparse, signViews views and signBatch batch. Verify the schedule independently with matrix_vector_model.py run vm2 signBatch. The writer detects a zero sum plus negative-zero prior C, broadcasts one predicate and re-evaluates that output pair.

Next — Time the second-segment predicate and an all-fallback stress case explicitly. Then audit and commit the vector results.

### 2026-12-16 00:41:05 · replay · Price the explicit negative-zero correction on nonzero segments
Run matrix_vector_later.py run laterPlain 0 and matrix_vector_later.py run laterNegative 18. Set K=512, segment=1, 89-dispatch replay. Use a case with all output pairs requiring correction and retain laterNegative/actual.bin.

Next — Audit the device evidence and write up the findings. Next isolate native library code families and revisit practical dense-tile optimization.

### 2026-12-16 00:42:00 · replay · Vector device checkpoint and separate native code question
Audit using bash replay/scripts/matrix_vectors.sh audit and bash replay/scripts/matrix_vector_device.sh audit. Results and limits are in MATRIX-VECTOR.md. Source in replay/src and replay/scripts, immutable readbacks and measurements in replay/{raw,artifacts}/matrix-hardware.

Next — Before assuming M5 accelerator dispatch, compare archived native bodies and known AIR operations with nearby outcomes. Then prioritize opportunities on dense recorded shapes.

### 2026-12-16 00:44:33 · agx · Compare the archived native matrix bodies and public patterns
Run python3 agx/scripts/matrix_native.py run bodies1. Reuse study/controlled/metal-archive-extractor across eight varied deployment and replay tags. Compare complete text hashes and scan for the archived agx-re 2f/05/20 and cf/54,56 signatures at both parities.

Next — Build a small source-verified ladder using the feasibility driver. Test FP16/FP32/BF16 input, accumulator precision, count, transpose and MPP. Validate complete compiler-emitted mutations in synthetic archives only.

### 2026-12-16 00:47:06 · agx · First controlled SG and MPP native ladder
Run python3 agx/scripts/matrix_probe.py run ladder2 pilot. Reuse the feasibility strict archive driver, installed Metal and local extractor. One 32-thread SIMD group, integer matrices, guard bytes and read-only inputs. Compare raw archived bodies.

Next — Run the expanded control family. Cross-execute only complete compiler-emitted differences in synthetic archives. Distinguish operand effects from marker correlation.

### 2026-12-16 00:48:13 · agx · Complete 132 integer matrix controls and isolate donor pairs
Run python3 agx/scripts/matrix_probe.py run ladder2 full. Inputs include BF16, FP16, FP32, repetition counts zero to eight and four MPP tile shapes. See ladder2/full.csv. Inspect strict hit and all untouched bytes.

Next — Cross-execute the exact compiler differences in both directions with common raw bytes that mean different numbers in the two input formats. Check field and shape transfers.

### 2026-12-16 00:51:17 · agx · Exchange native SG and MPP regions on synthetic archives
Run python3 agx/scripts/matrix_exchange.py run flip1 against ladder2. Inputs share bytes across operand orders, transposes and formats. Compare agx/raw/matrix/flip1/{windows,check}.csv, control and patched hashes by donor and seed.

Next — Test partial K rounding against the FP16 differences. Isolate operand selectors using legal mixed control sources, then test individual K and output subtiles.

### 2026-12-16 00:53:08 · agx · Identify SG rounding on unseen finite fractions
Run python3 agx/scripts/matrix_round.py run round1. Reuse 8 strict archived kernels with/without C, 16 new seeds, compare 15 models under the same storage conversion in agx/raw/matrix/round1/models.csv. Save exact donor equivalence for flip1.

Next — Use controlled halfway, zero and cancellation inputs and native donors. Check whether pairwise SG can preserve WinMac before timing any new path.

### 2026-12-16 00:54:46 · agx · Separate source FMA and translated rounding on two-term probes
Run python3 agx/scripts/matrix_pair.py run pair1. Put odd then even at the start or end of one cooperative dot. Use WinMac host16.rs midpoint witnesses, zeros and seeded dyadics. Inspect agx/raw/matrix/pair1/{summary,first}.csv.

Next — Check whole recurrences with independent source and FP16 references on recorded shapes. Before moving to replay, finish bounds on actual matrix regions and mixed-input format evidence.

### 2026-12-16 00:56:01 · agx · Produce real mixed BF16/half controls
Run agx/scripts/matrix_mixed.py run mixsg1 sg build, then run in place of build. Repeat for mixmp1 mp. Save controls.csv and compiled source, AIR and archives. Test each input type independently with FP32 destination.

Next — Test each individual selector by substituting complete donor differences with identical data. Verify transfer to multiple commands on the same tile.

### 2026-12-16 00:56:26 · agx · Validate four 16-bit matrix operand selectors
Run python3 agx/scripts/matrix_mixed.py run mixsg1 sg swap and mixmp1 mp swap. Compare the saved full donor in both directions with two fresh readings, in mixsg1sw and mixmp1sw.

Next — Exchange complete isolated regions of 32³ and 16×16×32 controls. Predict the changed tile on another seed and the opposite exchange.

### 2026-12-16 00:57:12 · agx · Execution map for 26 individual 10-byte MPP regions
Run python3 agx/scripts/matrix_subtile.py run tile1. Substitute one exact archived 10-byte compiler region between mixed-format controls, preserving all other regions. Fit a 16³ affected region from 31, then predict seed 89 and reverse exchange on 53 and 107. See tile1/{tiles,runs}.csv.

Next — Apply a bounded candidate recognizer to replay, negative and control archives and bound false positives. Then return to the paired execution experiment.

### 2026-12-16 00:58:26 · agx · Bound the matrix scan on retained shaders
Run python3 agx/scripts/matrix_regions.py run regions1. Compare expected control multiplicities, replay presence and negative controls, then scan unrelated archived bodies. See agx/raw/matrix/regions1/{inventory,regions}.csv.

Next — Save the synthetic-only study and audit. Revisit SG pair routing and full workload cost with a source-aware CPU comparator.

### 2026-12-16 00:59:51 · agx · Matrix decoder checkpoint before returning to replay
Run bash agx/scripts/matrix_native.sh audit. Store raw checks in agx/raw/matrix/audit1.log, link MATRIX-NATIVE.md to controls, masks and failed predictions.

Next — Replay a single SG half operation per reversed pair. Compare with a separate fused-half CPU oracle and WinMac, control the routing overhead, and use the actual shape schedule.

### 2026-12-16 01:01:51 · replay · Classify the prior 4,824 SG half differences
Run python3 replay/scripts/matrix_fused.py run fused1 stressReuse. Reuse fixture bytes, original CPU answer and device readback. Cross-check integer-scaled 128-bit rounding with scalar Arm FP16 on each finite triple. Inspect replay/raw/matrix-hardware/fused1/stressReuse*.

Next — Check the ordinary and exact recorded-size runs, then fold odd/even values into one ordered SG instruction with arithmetic and data-layout controls.

### 2026-12-16 01:02:09 · replay · Test both CPU contracts against all 68 recorded sizes
Run python3 replay/scripts/matrix_fused.py run fused1 all allReuse splitReuse on existing retained outputs. Compare both models and original CPU bytes for every array. See fused1/all-sum.csv.

Next — Use the directional tie panel plus ordinary and broad distributions. Compare a one-instruction pair and a scalar fused control against identical recorded shapes.

### 2026-12-16 01:03:26 · replay · Reverse adjacent K positions inside one SG operation
Run python3 replay/scripts/matrix_reversed.py run order1 build, then pilotOrder. Existing 3×2 shape pilot. Test reversing via lane load, shuffle and one-sided finite masking with fallback. Compare ordinary 4×4 fused and translated arithmetic controls.

Next — Exercise midpoint, subnormal, nonfinite and broad random on real extents. Reject or repair any discrepancy before reporting a usable speedup.

### 2026-12-16 01:03:52 · replay · One SG pair recovers the modeled fused operation through the entire tile
Run python3 replay/scripts/matrix_reversed.py run order1 stressOrder. Use the retained stress generator on six sizes, modes 5/6/13/27/35/43, one and three C updates. Compare fused1/stressOrder-sum.csv and stressOrder/results.csv.

Next — Time all 68 shapes with the equal-work controls, measure dockside sequences and verify split buffer ownership. Assess costs against both arithmetic references.

### 2026-12-16 01:04:30 · replay · Time fused pairs on all recorded dimensions
Run python3 replay/scripts/matrix_reversed.py run order1 timingOrder. Twelve rotated trials of 16 dependent dispatches, agreed ordinary input grid. See timingOrder/{rates,weights}.csv.

Next — Run the dispatch schedule and split/ordinary validations. Separate one-time performance wins on tiny grids from a benefit attributable to matrix arithmetic.

### 2026-12-16 01:04:56 · replay · Put reversed pairs in a modeled 81-dispatch sequence
Run python3 replay/scripts/matrix_reversed.py run order1 dockOrder 0 2 24 0. Same allocations, dispatch boundaries, validation and every-third-call dependency as matrix_sequence.py. See dockOrder/medians.csv.

Next — Check the split allocations and integer inputs, then evaluate schedule granularity with equivalent output ownership and honest launch assumptions.

### 2026-12-16 01:05:15 · replay · Check all 68 paired dimensions with fractional and integer controls
Run python3 replay/scripts/matrix_reversed.py run order1 allOrder. Compare allOrder/results.csv with fused1/allOrder-sum.csv.

Next — Check split A and complemented timings. Assess how active grid size limits execution independently of the numerical rule.

### 2026-12-16 01:05:39 · replay · Separate the tiled A and C allocations
Run python3 replay/scripts/matrix_reversed.py run order1 splitOrder. PR71-derived shape harness, 68 fractional cases with independent A offset and write guards.

Next — Check complemented trials. Compare the costs to ordinary arithmetic and historical participation before further tuning.

### 2026-12-16 01:06:08 · replay · Complement the paired sequence with float views
Run python3 replay/scripts/matrix_reversed.py run order1 complementOrder 1 2 24 1 for complemented order and float-view sensitivity. Check every measured result, older event logs and native-abc/report.md.

Next — Quantify grid participation using actual opening traces and weight the matched results by the two historical dimension sources. Test scale and layout overhead on real recorded grids.

### 2026-12-16 01:08:04 · replay · Weight trials by two historical distributions and recheck attributed GPU spans
Run python3 replay/scripts/matrix_weight.py run timingOrder. Rejoin native-abc A/B/C unmixed spans after 1350, scale split frame IDs 22–41 and two independent dimension tables. See matrix-opening.csv, matrix-dock.csv and timingOrder-weights.csv.

Next — Save a replay checkpoint, then investigate the underfilled-grid effect and equivalent view access. Preserve exactly the same numerical checks on adjusted internal scheduling.

### 2026-12-16 01:09:11 · replay · Checkpoint the two-contract replay
Run bash replay/scripts/matrix_reversed.sh audit. See order-audit.log and MATRIX-PAIRS.md. Verify prior, sidecar, SG, direct and serial weighting together.

Next — Test a constrained launch subdivision for the same output grid. Distinguish it from an unchanged runtime launch and retain ordinary arithmetic as a matched control.

### 2026-12-16 01:11:08 · replay · Prove output ownership for a grid subdivision model
Run python3 replay/scripts/matrix_grid.py run g1 build. Generate private specializations of order1 kernels with 8×8 or 16×16 output blocks per 32-thread group. Multiply both source grid dimensions by the same static factor. No matrix dimension readback.

Next — Compare a three-program GPU pilot against the same baseline and source models. Keep the original launch as control.

### 2026-12-16 01:11:30 · replay · Verify the subdivided GPU launch against the pilot
Run python3 replay/scripts/matrix_grid.py run g1 pilotGrid. All 48 pipelines created from the recorded descriptors with the new required thread dimensions set in isolation. See pilotGrid/load.log and fused1/pilotGrid-sum.csv.

Next — Time compatible dispatch sequences then validate extended controls on all sizes if useful.

### 2026-12-16 01:11:51 · replay · Strong grid sensitivity on the modeled 81 calls
Run python3 replay/scripts/matrix_grid.py run g1 dockGrid 0 2 32 0. Same A/B/C and boundaries. Expand each original group to an array of 8×8 output tiles, 32 threads each. Compare to 16×16 tiles and old group mapping.

Next — Run exactness and timing over all 68 shapes. Build a two-output arithmetic control with identical lane ownership, plus real texture access preserving typed views, before attributing gains to SG.

### 2026-12-16 01:12:36 · replay · Expanded SG scheduling beats FP16 on 68 recorded extents
Run python3 replay/scripts/matrix_grid.py run g1 timingGrid. 16 rotated trials of 16 dispatches per shape, including adverse tails. Compare timingGrid/rates.csv and timingGrid-weights.csv.

Next — Run stress and independent allocation with this dispatch policy before interpreting any source compatibility. Validate the competing ordinary arithmetic and typed variant on the same 32-thread geometry.

### 2026-12-16 01:13:01 · replay · Stress 8×8 execution against both references
Run python3 replay/scripts/matrix_grid.py run g1 stressGrid. Use the same midpoint, denormal and special panels for full and reduced groups.

Next — Check split allocation and float-view sequence. Proceed with the equal-lane arithmetic panel.

### 2026-12-16 01:13:55 · replay · Tail and split allocation on the subdivided grid
Run python3 replay/scripts/matrix_grid.py run g1 splitGrid. Separate A offset from the read/modify/write C allocation with bounds checks.

Next — Test all-lane typed and raw controls. Measure effects of 4-channel load sharing and paired output writes on the 8×8 schedule.

### 2026-12-16 01:14:46 · replay · Bind 32-lane controls to actual texture slots
Run python3 replay/scripts/matrix_equal.py run eq2 build then pilotEq. Reuse retained Metal helpers for integer/float views. Check 68 shape pixel ownership, then 54 pipeline hits. eq1/compile.log preserves an original field-name mismatch corrected to w[4].

Next — Measure integer and float view costs, stress NaN and signed-zero details, and compare live resource requirements to raw device loads.

### 2026-12-16 01:15:07 · replay · Control for layout and lane reuse with 32 lanes
Run python3 replay/scripts/matrix_equal.py run eq2 dockEq 0 2 36 0. Integer-format views. Same two outputs per lane, same ordering of loads for SG and shuffle controls. Compare 36 balanced trials with C restore.

Next — Repeat complemented float views and independent 68-size sensitivity. Determine whether a cheaper typed access path is worthwhile.

### 2026-12-16 01:15:27 · replay · Cross-check typed controls with float views
Run python3 replay/scripts/matrix_equal.py run eq2 revEq 1 2 36 1. Use the existing float-view loader and complement the comparison order. See revEq/{medians,outputs}.csv.

Next — Run all 68 shape comparisons and stress the typed paths, including correct output encoding across both view formats.

### 2026-12-16 01:16:10 · replay · Equal-work timing on 68 shapes
Run python3 replay/scripts/matrix_equal.py run eq2 timingEq. Compare full translated, FP16, raw, true typed and direct two-output variants. 18 rotated trials. See timingEq-weights.csv, timingEq/rates.csv and weights.csv.

Next — Validate special, split and integer format data, and check the actual native classes for this schedule. Compare against typed MPP and inspect any alternate matching opportunities.

### 2026-12-16 01:16:29 · replay · Compare stress through actual texture access
Run python3 replay/scripts/matrix_equal.py run eq2 stressEq. Record both output and CPU references and the independent fused model. Payload comparisons in fused1/stressEq-sum.csv.

Next — Check separate A/C with all the placements and explicit integer descriptors. Reuse coordinate proof for an MPP cooperative load from actual views.

### 2026-12-16 01:16:59 · replay · Verify typed split and cooperative lane groupings
Run python3 replay/scripts/matrix_equal.py run eq2 splitEq. Audit adjacent slots in coords2/locations.csv before designing MPP texture I/O.

Next — Preflight all MPP coordinates in the build script. Compare direct typed loads with raw addresses, and two equivalent exact masks where useful. Include typed descriptor handling on both scalar and vector views.

### 2026-12-16 01:18:36 · replay · Load cooperative MPP tiles from existing texture slots
Run python3 replay/scripts/matrix_typed.py run tt1 build then pilotTT. Verify all 2,560 coordinate records at target 26.2 and use 4-channel typed fetches, scalar R16 or raw addresses with and without public helpers.

Next — Compare both sequence formats and adversarial data. Investigate the real cost of admitting smaller launches with ABI safety checks.

### 2026-12-16 01:18:56 · replay · Keep typed MPP data in cooperative registers
Run python3 replay/scripts/matrix_typed.py run tt1 dockTT 0 2 24 0. Compare raw device tensor, raw cooperative vectors, texture vectors, coordinate helpers and per-position masked tensors.

Next — Test stress first. Study raw masked and helper controls, especially 200×128×128. Inspect the actual archived operation choice.

### 2026-12-16 01:19:17 · replay · Check typed MPP register masks against special values
Run python3 replay/scripts/matrix_typed.py run tt1 stressTT. Regenerate the two oracles on 72 stress arrays per method. Inspect replay/raw/matrix-hardware/fused1/stressTT-sum.csv.

Next — Add raw and public-coordinate mask controls, preserve the original tt1 pilot, and test the 68 shapes. Measure fallback cost with retained guard tooling.

### 2026-12-16 01:20:24 · replay · Bound MPP overhead from actual resource views
Run python3 replay/scripts/matrix_tensor_cases.py run tt2 build then timingTC. 14 rotated trials on 68 shapes, masked raw/typed/helper controls. See timingTC/{weights,rates}.csv.

Next — Verify new raw controls on stress and split cases. Estimate guard and per-dispatch cost without changing the stock bridge.

### 2026-12-16 01:20:46 · replay · Check raw versus accessor MPP masks
Run python3 replay/scripts/matrix_tensor_cases.py run tt2 stressTC. Compare immutable output blobs with fused1/stressTC-sum.csv and CPU regeneration.

Next — Recheck 68 split shapes, validate ABI and native transfers in saved outputs, checkpoint before the routing study.

### 2026-12-16 01:21:12 · replay · Cross-check split allocation for all MPP routes
Run python3 replay/scripts/matrix_tensor_cases.py run tt2 splitTC. Compare sizes, typed output encodings, raw guards and independent reference data.

Next — Collect side-by-side AIR and archived signatures to check each implementation reached the expected hardware class. Verify and commit scheduling checkpoint, then extend the existing fallback guard.

### 2026-12-16 01:22:26 · replay · Check implementation identity across scheduling studies
Run python3 replay/scripts/matrix_grid_audit.py run. Traverse reachable AIR definitions. Apply the bounded AGX scans to 144 replay bodies. Compare every saved output digest with the older independent order1 FP16, half FMA or full MPP control.

Next — Save a reproducible scheduling checkpoint. Address integration overhead and immutable descriptor requirements with an isolated experiment reusing existing guard work.

### 2026-12-16 01:23:32 · replay · Checkpoint the expanded schedule
Run bash replay/scripts/matrix_grid.sh audit. Preserve the isolated implementations and cross-run hashes. See MATRIX-GRID.md, grid-audit.log, grid-references.csv.

Next — Inspect the retained isolated guard implementation closely before adding an eligibility and fallback-cost experiment. Preserve live runtime unchanged.

### 2026-12-16 01:27:19 · replay · Admit a subdivided grid and indirect FP16 fallback
Run python3 replay/scripts/matrix_admit.py run adm1 build then guardI 0 2 32 0. Extend the earlier same-view snapshot in the private study and use the original frame-replay guard tail. Guard inside each group, route at slot 3, compare actual indirect dimensions and five injected refusal reasons. See guardI/{decisions,medians,outputs}.csv.

Next — Complement with float views. Assess barriers independently, validate a real valid-but-out-of-domain GPU input routed to FP16, and measure the influence of batching on the modeled workload.

### 2026-12-16 01:27:43 · replay · Guard float views and distinguish extra fences
Run python3 replay/scripts/matrix_admit.py run adm1 guardF 1 2 32 1. Same 16 arms on actual float textures in complemented order. Original three PR59 fences versus decision-to-indirect fence only (sgl08).

Next — Use actual eligible and out-of-domain constant changes on valid buffer views and the earlier guard to bound failure behavior. Revisit layout opportunities after a checkpoint.

### 2026-12-16 01:28:52 · replay · Force a real data-dependent fallback after the host snapshot
Run python3 replay/scripts/matrix_late.py run adm1 build then lateK. A Metal blit changes the actual K on odd calls to 64 or 16 before execution. No injected test flags are sent. Compare against simultaneous FP16 with those headers and guardI unmodified headers.

Next — Report the routing cost and output eligibility. Compare against prior typed ordinary baselines on the same dispatch schedule and reduce loading overhead without requiring raw pointers.

### 2026-12-16 01:29:48 · replay · Admission study checkpoint
Run bash replay/scripts/matrix_admit.sh audit. See MATRIX-ADMISSION.md, admit-audit.log and per-call reason codes in decisions.csv.

Next — Investigate loading a typed four-channel element only once under the same admission conditions. Test the benefit of matrix operations against the best equal-access controls and close open coverage questions.

### 2026-12-16 01:31:34 · replay · Load four-channel texture elements once and preserve odd-even order
Run python3 replay/scripts/matrix_components.py run co1 build then pilotCo. Two choices, share the second B pair across neighbors or calculate four full output components per thread. Check all input shuffle selections and original rectangular ownership in co1/{map,coverage}.csv.

Next — Measure whether fewer texture fetches pay for an extra lane shuffle or two SG output tiles per group. Test the winning variants on the full panel.

### 2026-12-16 01:31:52 · replay · Share complete texture reads in the dockside model
Run python3 replay/scripts/matrix_components.py run co1 dockCo 0 2 32 0. One A quartet per lane with paired B lanes versus 8×16 four-output scheduling. Compare 32 balanced trials per arm.

Next — Check stress, 68 shape-weighted sensitivity and special cases. Investigate realistic eligibility across recorded resource/dispatch traces.

### 2026-12-16 01:32:42 · replay · Check the four-component controls at all sizes
Run python3 replay/scripts/matrix_components.py run co1 timingCo. Use timingCo/rates.csv and timingCo-weights.csv.

Next — Verify the improvements with stress data, then check the independent ablation control captures for evidence of sensitivity to barriers and direct versus indirect launch.

### 2026-12-16 01:33:03 · replay · Component-sharing correctness checkpoint
Run python3 replay/scripts/matrix_components.py run co1 stressCo. Compare replay/raw/matrix-hardware/fused1/stressCo-sum.csv.

Next — Before moving to the remaining high-value numerical boundary, evaluate historical ablation capture grids if compatible and characterize the setup.

### 2026-12-16 01:36:22 · replay · Direct dispatch coverage and independent historical controls
Run python3 replay/scripts/matrix_windows.py run. Compare direct tuples across five texture fence controls and three scale settings, preserving windows-*.csv. Check historical split timestamps separately.

Next — Keep fallback proof separate from direct grid multiplication. Audit components and windows before testing ordinary half inputs against both arithmetic targets.

### 2026-12-16 01:39:38 · replay · Normal-input witness at both rounding boundaries
Run python3 replay/scripts/matrix_normals.py run n1 dry I 0. Reuse co1 and the PR replay. Compare integer-view results using matrix_normals.inc with the 128-bit half oracle. See n1Oracle/dryn1IBase.csv.

Next — Expand across six sizes with less constrained normal data. Measure recurrence of observable differences and integer versus float backing.

### 2026-12-16 01:40:11 · replay · Invalid signed fixture detected by oracle
Run python3 replay/scripts/matrix_normals.py run n1 normal I 0. Check n1Oracle/normaln1IBase.counts before interpreting outputs.

Next — Fix integer promotion explicitly, assert every finite input before replay and require zero special triples. Use a new input/version tag.

### 2026-12-16 01:40:50 · replay · Finite normals and cancellation across both hardware paths
Run python3 replay/scripts/matrix_normals.py run n2 normal I 0. Inputs are signed normal halves with magnitude [1/128,1], separately bounded signs, exponents and quantization with one and three chained calls. n2Oracle/normaln2IBase-modes.csv.

Next — Cross-check float and integer typed views including split A offsets and special values. Trace a representative divergence to the original pair and quantify ordered differences.

### 2026-12-16 01:41:27 · replay · Normal data with split A view and float resource formats
Run python3 replay/scripts/matrix_normals.py run n2 normal F 1. Compare normaln2FAlt/outputs.bin with normaln2IBase/outputs.bin, retest guards including A with an independent offset.

Next — Test the nonfinite and signed view boundary. Keep format specificity independent of rounding equivalence.

### 2026-12-16 01:41:49 · replay · Special values through split integer views
Run python3 replay/scripts/matrix_normals.py run n2 special I 1. See n2Edge/specialn2IAlt-sum.csv for payload counts.

Next — Check a signed resource control and reconstruct all seven normal-input disagreements.

### 2026-12-16 01:42:07 · replay · Signed integer stress control
Run python3 replay/scripts/matrix_normals.py run n2 special S 1 with the signed conversion flag and same nonzero descriptor slot.

Next — Compare actual C readbacks against a standalone pair-by-pair normal-input reconstruction.

### 2026-12-16 01:42:40 · replay · Replay every non-directed rounding disagreement independently
Run python3 replay/scripts/matrix_divergence.py run n2 and inspect n2Oracle/{observed,rounding,equal_views}.csv. Regenerate only normal-case streams and reconstruct changed cells in binary64, checking both GPU words.

Next — Publish arithmetic constraints, audit the pack, then check the recognition and scheduling evidence for additional useful work.

### 2026-12-16 01:45:01 · replay · Descriptor contract checkpoint
Review crates/winmac-metal-proto/src/texel.rs metadata and entry, crates/winmac-gpu/src/native_metal.rs mirror::write, crates/winmac-shader/src/emit/shader.rs VIEW_GAP_SHIFT and the retained snapshot at adm1seq/host.m. No runtime edits.

Next — Generate runtime-format entries with the actual Rust encoder, test previous refusal and a corrected private gate, check GPU fallback on tag, byte count and shifted backing cases.

### 2026-12-16 01:46:05 · replay · Reuse real Rust typed descriptor encoder
Run python3 replay/scripts/matrix_descriptors.py run de1 metadata. Compile the isolated matrix_texel.rs probe against WinMac texel.rs and check FP16 options. Preserve de1/entries.csv and rust.json.

Next — Check old and adapted resource validator on Metal handles at slot 39 and nonzero buffer offsets. Compare timing and guards with runtime-format metadata.

### 2026-12-16 01:47:31 · replay · Tagged Metal views with nonzero root slot and real offsets
Run python3 replay/scripts/matrix_descriptors.py run de1 build then taggedI 0 2 32 0. Generate Metal from co1 and corrected bounds checks. Validate Rust metadata for 64 and 128 byte offsets, root slot 39 and ten tests per call. See taggedI/{marks,descriptors,medians,outputs}.csv.

Next — Confirm with float views and reversed order. Test correct refusal and exact fallback after one actual descriptor change, not just test-bit differences.

### 2026-12-16 01:47:51 · replay · Complemented float descriptor cohort
Run python3 replay/scripts/matrix_descriptors.py run de1 taggedF 1 2 32 1. Compare de1 float cohort with tag-preserving bounds and guard against uniform historical FP16 readback.

Next — Exercise real descriptor rebinding at the boundary of cached and revalidated decisions. Document historical limitations.

### 2026-12-16 01:49:09 · replay · Stale GPU-visible view and stride metadata
Run python3 replay/scripts/matrix_rebind.py run de1 build then rebind. Bind and keep resident alternate B texture views. Restore before each sample, blit a different offset or format after the CPU snapshot with no test bits. See rebind/{binding,decisions}.csv.

Next — Quantify stale admission tolerance without blits inside the timed region. Measure under the tagged ABI to distinguish the user-visible implementation risks.

### 2026-12-16 01:50:19 · replay · Admission sweep with actual competing cached snapshots
Run python3 replay/scripts/matrix_acceptance.py run de1 build then acceptI 0 2 32 0. Build a valid older B snapshot with a different offset for each call and choose a reproducible subset. Compare 32 balanced variants across six admission levels. See acceptI/accept.csv.

Next — Repeat with float views, reversed rank assignment and order to bound sensitivity. Avoid extrapolating to actual admission rates.

### 2026-12-16 01:50:55 · replay · Reverse stale call order, view type and iteration order
Run python3 replay/scripts/matrix_acceptance.py run de1 acceptF 1 2 32 1. Compare acceptF/accept.csv with acceptI/accept.csv on the six measured levels.

Next — Audit the tagged replay and threshold tables. Revisit scene coverage from cross-block and loop accumulators.

### 2026-12-16 01:51:42 · replay · Descriptor experiment checkpoint before coverage review
Audit bash replay/scripts/matrix_descriptors.sh audit and bash replay/scripts/matrix_normals.sh audit. Read MATRIX-ADMISSION.md and MATRIX-PAIRS.md.

Next — Check cross-block FP32 and half recurrence candidates missed by the same-block screen before final reporting.
