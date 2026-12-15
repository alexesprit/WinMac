# Reproducing the M5 Pro experiments

Some prior runs have [compacted generated files](STORAGE.md). Use the recovery guide before auditing saved data. Raw timing logs and verification tables remain in place.

For [matrix hardware](MATRIX.md#reproduce), run `bash replay/scripts/matrix_hardware.sh audit`.

For [producer-qualified FP16 narrowing](RESIDUAL.md#reproduce), select Apple LLVM 32023.922.4 and run `bash air/scripts/residual_audit.sh`.

For [Metal 4 archive lookup and function constants](SPECIALIZATION.md#reproduce), use `bash air/scripts/fc_audit.sh` from the study directory.

For [mixed-format dispatch and fallback](MIXED.md#reproduce), run `bash msc/scripts/mix_audit.sh audit` after the Gather checks. For the independent APFS checksum ledgers use `python3 msc/scripts/view_clones.py placement audit` and `python3 msc/scripts/view_clones.py gather audit`.

For [Gather format selection](GATHER-KEY.md#reproduce), use `bash msc/scripts/sign_gather_audit.sh audit` after the compiler-side format and placement panels.

For [compiler-side format selection](SIGN-KEY.md#reproduce), run `bash msc/scripts/sign_audit.sh audit` after the two AIR format checks below.

For [guarded buffer formats](VIEW-FORMAT.md#reproduce), run `bash air/scripts/view_audit.sh audit` from this directory. It rechecks fixtures, branch edits, saved Metal comparisons and the full set of 4,536 planes. Then run `bash air/scripts/view_combo_audit.sh audit` for 5,760 further planes and [the prefix comparison](VIEW-FORMAT.md#combining-with-the-winmac-prefix-change). See also the [synthetic scalar controls](WORD-READS.md).

For the standalone 2D/3D resource test, combined compiler, synchronization experiment and local artifact audit, see [LLVM 23 commands](LLVM-WRITER.md#reproduce). The later private builds used SDK 27.3 after an SDK change. The [paired IR, attribute and loop controls](ATTRIBUTES.md#reproduce) use those writer objects and the same retained replays.

Commands below use Bash from the repository's **research** subdirectory. Start with the audit. Archived reports are already present here. A source-only checkout cannot recreate the private fixtures without the owner's local inputs.

```bash
cd research
python3 scripts/bootstrap.py
python3 scripts/verify.py
python3 agx/scripts/test.py | tail -4
```

The verifier reads the saved data without compiling or running GPU code. It regenerates [summary.csv](replay/raw/summary.csv) from trial arrays and hashes full output files. Each replay directory has a manifest with the invocation and library digests, per-case logs and a directory per fixture with report.json, buffers and optional resolved images. Use a **fresh label** for every new run. An existing label is refused. Some build scripts refresh local generated binaries and sidecars. Preserve the current raw results when making changes.

## Local dependencies and boundaries

- Measured on Apple M5 Pro, macOS 26.6.2 build 25G83, SDK 27.2, system Clang, Rust 1.99.1. A standalone process needs access to Metal. The sandbox returned no usable device. No Wine process or game launch is needed. The converter and DXC helper are x86_64 and use the installed Rosetta and D3DMetal resource directory under `~/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources`.
- Base 781f76d. The local Git object database also needs 8d32b8d (replay), 174dd03 (RT study) and 5ba47ffb (guarded conversion). [Local inputs](agx/raw/local-sources.txt) records full revisions and file digests. Bootstrap copies missing prerequisites only. It reads the prior AGX study from Orca scratch, synthetic conversion from `/tmp/winmac-apple10-experiments`, original HairOnly libraries and fixtures from `/tmp/replay71-results`, and four decoder source trees under `/tmp/m5-*`. The retained [study](agx/artifacts/study/Report.md), [tools](agx/artifacts/tools/), [air inputs](air/artifacts/) and [replay inputs](replay/artifacts/) are sufficient after those temporary directories are lost.
- The private MatMul input is `~/WinMac/reports/compiler-next/containers/f8425d3c03df62a0.cdxil`. RT emission additionally needs the profile in [build.py](rt/scripts/build.py). The converter dump program uses `~/WinMac/reports/compiler-next/dump.cpp`. These paths are local. Never commit or send any of the resulting raw or artifact trees. Check `git status --short --untracked-files=all` before committing sources.
- For the already prepared machine, skip installation and rebuilding unless needed. First builds may download only llvmlite 0.43.0 or the pinned LLVM fork and private build dependencies. The python wrapper uses the system Python and local wheel. Xcode's component tools live beside `xcrun -f metal-as`. A plain `xcrun metal` lookup was misleading on this installation.

## Single compute library and four-path unsigned conversion

```bash
bash air/scripts/start.sh
bash direct/scripts/run.sh
air/scripts/py air/scripts/round.py
ROUND_TEST=1 msc/artifacts/run air/artifacts/{guard,select,unsafe,uno}.metallib
agx/scripts/extract air/artifacts/{uint-base.dxil,typed,scale}.metallib.archive
```

Use [container_air.py](air/scripts/container_air.py) to unwrap and repack one MTLB entry. [transform.py](air/scripts/transform.py) modes typed, scale and fold select identity, the controlled behavioral edit and the algebraic edit. Inspect .original.ll, .ll, .bc, .metallib, .archive, .archive.obj and .archive.bin from each stem. The last file is the archived main. The intentionally unsafe mode in round.py is a negative control. The modern reassembly failure is saved in [air/raw](air/raw/). No need to repeat it.

## MatMul and lighting

```bash
python3 replay/scripts/build.py
(cd direct && cargo run --offline --target-dir artifacts/cargo --bin matrix -- \
  ~/WinMac/reports/compiler-next/containers/f8425d3c03df62a0.cdxil)
bash replay/scripts/convert.sh
for s in current A-hair A-nohair; do
  air/scripts/py air/scripts/transform.py replay/artifacts/$s.metallib replay/artifacts/$s-typed typed
done
air/scripts/py air/scripts/narrow.py replay/artifacts/current guard select uno
python3 air/scripts/scratch.py replay/artifacts/A-hair storage color unique single
python3 replay/scripts/edges.py
air/scripts/py direct/scripts/views.py
python3 air/scripts/fences.py replay/artifacts/current-{select,typed}
python3 msc/scripts/lowering.py
python3 msc/scripts/convert.py dguard dselect
cargo test --offline --manifest-path msc/artifacts/compiler/Cargo.toml -p winmac-shader --lib f16_host_tests
```

The upstream runner is materialized with git archive inside [replay/artifacts/tool](replay/artifacts/tool/). [build.py](replay/scripts/build.py) applies the local edits with checks for a single occurrence. [run.py](replay/scripts/run.py) takes label, original library stem, second stem, trial count and one or more fixtures. Absolute paths are derived from replay/artifacts. For other libraries copy them there under unique stems and verify ABI compatibility first. The script clears inherited WINMAC and MTL options. Run label examples below are distinct from the recorded ones.

```bash
export STUDY_DIRECT=direct/artifacts/gemm.metallib
python3 replay/scripts/run.py check-four current current-select 36 \
  layout-64-128-128 wide-64-520-128 wide-64-1536-128 layout-128-256-64 layout-8-32-8 wide-80-264-72
python3 replay/scripts/run.py check-dx dguard dselect 48 wide-64-1536-128 wide-64-520-128
python3 replay/scripts/run.py check-edge current dselect 3 layout-edge-{initial,multiply,add,random,zero}
python3 replay/scripts/run.py check-views view viewf 36 wide-64-1536-128
unset STUDY_DIRECT
python3 replay/scripts/run.py check-hair A-hair A-hair-color 120 center full scattered multi corner edge
python3 replay/scripts/run.py check-back A-hair-color A-hair 120 full multi
```

With STUDY_DIRECT, slots dxil/candidate use the original heap encoder and direct/reference use the standalone buffer encoder. Without it the upstream half4 comparator occupies the extra MatMul slot. The names of the two input files in the manifest take precedence over slot names. The heap and view controls occupy the dxil slot in some runs. Edge fixtures deliberately put a sentinel in the expected output, so only differential comparisons and guards apply. At K1536 an optional half4 mismatch also makes the overall report fail. Inspect the per-mode results in both cases. For lighting, multi selects the center fixture and the two-light mode. PR71 uses synthetic resources, including the masks and sampler state.

## LLVM backend

```bash
bash direct/scripts/build.sh
bash direct/scripts/test-llvm.sh
msc/artifacts/run direct/artifacts/{fork0,fork2,two,c}.metallib
/opt/homebrew/opt/llvm/bin/llvm-as direct/artifacts/gemm.ll -o direct/artifacts/gemm-opaque.bc
direct/artifacts/build/bin/llc -march=air -O2 -filetype=obj \
  direct/artifacts/gemm-opaque.bc -o direct/artifacts/fork-gemm.metallib
STUDY_DIRECT=direct/artifacts/fork-gemm.metallib python3 replay/scripts/run.py check-fork \
  dguard dselect 36 wide-64-520-128 layout-8-32-8 wide-64-1536-128
```

The source and build tree are already retained. Avoid competing with the LLVM build when measuring small timing differences.

## RT controls and actual container comparison

```bash
python3 rt/scripts/adaptive.py
(cd rt/artifacts && ./bench mask.metal > ../raw/check-adaptive.csv)
python3 rt/scripts/med.py rt/raw/check-adaptive.csv
python3 rt/scripts/build.py
bash rt/scripts/convert.sh
for dx in rt/artifacts/*.dxil; do
  stem=${dx%.dxil}
  python3 air/scripts/passes.py "$stem" "$stem-cse" 'function(early-cse,instcombine,simplifycfg,gvn,dce)'
done
xcrun clang -O2 -fobjc-arc -framework Foundation -framework Metal rt/src/archive.m -o rt/artifacts/archive
rt/artifacts/archive rt/artifacts/????????????????*.metallib
agx/scripts/extract rt/artifacts/*.metallib.archive
agx/scripts/extract replay/artifacts/{current,current-typed,A-hair,A-hair-typed,A-hair-color,current-select}.metallib.archive
python3 msc/scripts/stages.py
```

First run the MatMul and lighting identity controls if their .archive sidecars are missing. Use the same pass list for current and A-hair to regenerate the CSE controls. The four captured RT entries only create pipelines. The synthetic mask experiment is the only RT execution here.

## AGX controls

```bash
python3 agx/scripts/build.py
python3 agx/scripts/corpus.py
python3 agx/scripts/deltas.py
python3 agx/scripts/swap.py
python3 agx/scripts/test.py
python3 agx/scripts/tools.py
xcrun clang -O2 -fobjc-arc -framework Foundation -framework Metal agx/src/constants.m -o agx/artifacts/constants
agx/artifacts/constants
agx/artifacts/constants opposite
agx/scripts/extract agx/artifacts/spec{0,1}.archive
python3 agx/scripts/cross.py > agx/raw/check-cross.csv
```

The corpus driver accepts names to run a subset. Rebuild only when changing tools, fixtures or hypotheses. The first saved corpus log has 103 entries, the held-out log adds 12. The swap runner changes standalone synthetic copies using a known equal-length compiler result and runs the original descriptor in a new process. It refuses broad changes. Do not point it at game archives. The cross test needs the primary and transformed replay and RT archives from the previous sections.

## Additional compiler and upstream checks

Run the earlier lowering build first. The examples below recreate isolated compiler copies and generated examples under msc/artifacts. The coverage scripts reuse prior rows and retry only ambiguous or timed-out inputs. The ordinary audit does not need another scan.

```bash
python3 replay/scripts/pr71.py
python3 msc/scripts/convert.py pr-{uniform,ballot,lighting,multi}
for v in uniform ballot lighting multi; do
  python3 air/scripts/scratch.py "replay/artifacts/pr-$v" color
done
python3 replay/scripts/run.py check-combo pr-multi pr-multi-color 144 full multi center scattered
python3 msc/scripts/vote.py
cargo test --offline --manifest-path msc/artifacts/vote/Cargo.toml -p winmac-shader --lib vote_coloring_all_four_site_directed_graphs
python3 msc/scripts/convert.py hair-v{1,2,3,4}
python3 replay/scripts/run.py check-vote hair-v2 A-hair 160 full multi center scattered corner edge
xcrun clang -O2 -fobjc-arc -framework Foundation -framework Metal replay/src/stats.m -o replay/artifacts/stats
replay/artifacts/stats 8 8 replay/artifacts/{A-hair,hair-v2}.metallib
python3 msc/scripts/census.py
python3 msc/scripts/recover.py
python3 msc/scripts/retry.py
python3 msc/scripts/count.py
python3 msc/scripts/panel.py emit
xcrun clang -O2 -fobjc-arc -framework Foundation -framework Metal msc/src/panel.m -o msc/artifacts/archive-panel
python3 msc/scripts/panel.py run
python3 agx/scripts/link.py
```

The private VSH2 is read from the verified copy at replay/artifacts/hair.vsh2 or its original scratch location. The coverage set requires the earlier local work.csv in compiler-next and hot.csv from the RT setup. For the [panel](msc/raw/panel.csv), a is default, h is signed selection, v is two-slot scratch, hv is both. The 15.0 minimum-target translator error in [link.csv](agx/raw/link.csv) is excluded by default.

## Full synthetic GFX10 programs

From research/ after msc/scripts/lowering.py created the private signed emitter and the typed Python environment is ready. Build for the local SDK. Converter and GPU runners require Metal access. The two labels below are fresh to protect the recorded gfx and exceptional runs.

```sh
python3 direct/scripts/full.py
air/scripts/py direct/scripts/full_air.py
python3 msc/scripts/convert.py --synthetic uint logic chain float fma widen rtz rne rne.signed arithmetic arithmetic.signed round round.signed split split.signed mixed mixed.signed
python3 direct/scripts/full_run.py check-gfx 5 uint logic chain float fma widen rtz rne arithmetic
python3 direct/scripts/full_run.py check-edges 5 round mixed split
```

See direct/src/synthetic.rs for fixture generation, direct/src/oracle.h for CPU expectations, direct/artifacts/full for each stage and direct/raw/{gfx,exceptional}/PROGRAM for outputs and timing. Columns in the console give program, library, bit equality against stock for this path (earlier runs printed a cumulative comparison), worst oracle mismatch count and median µs after two warmups. The first saved output is the stock reference. The first 65,536 widening inputs cover all half encodings. The CPU cast preserves NaN payload here. The narrow-widen oracle explicitly assumes Apple canonicalization. The packed arithmetic reference is stock WinMac alone.

## Eliminate corrections with no observable raw bits

Use the signed-selection build (dselect). Run from research/. Scripts refuse to replace existing replay result directories. Change labels on reruns.

```sh
air/scripts/py air/scripts/demand_test.py
air/scripts/py air/scripts/demand.py replay/artifacts/dselect replay/artifacts/immediate immediate
air/scripts/py air/scripts/demand.py replay/artifacts/dselect replay/artifacts/packed2 packed
for n in round mixed split; do
  air/scripts/py air/scripts/demand.py direct/artifacts/full/$n.signed direct/artifacts/full/$n.immediate immediate
  air/scripts/py air/scripts/demand.py direct/artifacts/full/$n.signed direct/artifacts/full/$n.packed2 packed
done
CHECK_VARIANTS='immediate packed2' python3 direct/scripts/full_run.py check-demand 5 round mixed split
export STUDY_DIRECT="$PWD/direct/artifacts/gemm.metallib"
python3 replay/scripts/run.py check-imm dselect immediate 64 wide-64-520-128 wide-64-1536-128 layout-64-128-128 layout-8-32-8 layout-128-256-64 wide-80-264-72
python3 replay/scripts/run.py check-pack immediate packed2 72 wide-64-520-128 wide-64-1536-128 layout-64-128-128 layout-8-32-8 layout-128-256-64 wide-80-264-72
python3 replay/scripts/run.py check-pack-edge current packed2 4 layout-edge-{initial,multiply,add,random,zero}
python3 replay/scripts/run.py check-pack-base packed2 current 64 wide-64-1536-128 wide-64-520-128 layout-64-128-128
agx/scripts/extract replay/artifacts/{dselect,immediate,packed2}.metallib.archive
```

Per-site decisions are in the .decisions.json siblings of the output libraries. For exceptional inputs, compare the whole saved payload with the baseline and check guards. These inputs deliberately violate the finite CPU acceptance criteria. The fourth library of the synthetic controls is the intentional bare negative test. Columns 5 and 6 should recover all raw bits. Confirm by comparing each directory's 5.out and 6.out with 1.out.

## Tagged WinMac pass and cross-program checks

First create the private signed tree and full synthetic programs described above. All examples run from research/. The helper adds tags inside the private signed emitter only, then runs the proof before the optional cleanup passes and serialization. `STUDY_DEMAND=1` opts in for that copy. The normal tree has no switch.

```sh
python3 msc/scripts/demand_build.py
python3 msc/scripts/convert.py demand
python3 msc/scripts/convert.py --synthetic arithmetic.demand rne.demand round.demand mixed.demand split.demand
CHECK_VARIANTS=demand python3 direct/scripts/full_run.py check-emitter 5 round mixed split arithmetic rne
export STUDY_DIRECT="$PWD/direct/artifacts/gemm.metallib"
python3 replay/scripts/run.py check-emitter dselect demand 80 wide-64-520-128 wide-64-1536-128 layout-64-128-128 layout-8-32-8 layout-128-256-64 wide-80-264-72
python3 replay/scripts/run.py check-emitter-edge current demand 4 layout-edge-{initial,multiply,add,random,zero}
python3 replay/scripts/run.py check-emitter-reverse demand packed2 64 wide-64-1536-128 wide-64-520-128 layout-64-128-128
agx/scripts/extract replay/artifacts/{dselect,packed2,demand}.metallib.archive
cmp replay/artifacts/{packed2,demand}.metallib.archive.bin
```

[Full-domain scan](msc/scripts/widen_scan.py) uses the generated full-program runner and cached libraries. Run `python3 msc/scripts/widen_scan.py --run` once for 512 chunks, about two minutes here, or set `NAN_ONLY=1` for the two infinity/NaN chunks. The script protects existing output files. Use a fresh name or move the earlier measurements aside for a deliberate repeat. Inspect [chunk results](msc/raw/float-scan.csv) and `python3 scripts/verify.py`. Variant 1 is stock, 2 is the tagged pass, 3 is direct bare AIR. GPU timestamps here are diagnostics.

The coverage run needs the prior joined.csv and candidate-match tree from recover.py. It reuses the exact module matcher to count live sites after candidate selection. Preserve the old data under a new name before measuring a changed pass. Only previously counted f16 inputs are reevaluated.

```sh
python3 msc/scripts/demand_census.py --build
python3 msc/scripts/demand_summary.py
python3 msc/scripts/demand_panel.py emit
python3 msc/scripts/demand_panel.py run
```

The last command uses the archive-panel executable above. [Paired archives](msc/raw/demand-panel.csv) preserve root and thread geometry. No dispatch. The active set and RT sets overlap.

For the independent program compositions use the same private encoder trees and libraries.

```sh
python3 msc/scripts/composition.py build
python3 msc/scripts/composition.py convert
python3 direct/scripts/full_run.py check-composition 5 probe_{serial,mac,short,long,pack,escape,feedback,expose}
```

The [generator](msc/src/composition.rs) uses four x4 lanes per thread for serial FMA, changing packed operands, propagation of raw bits and bitwise payload tests. Inputs for packed chains include every half pattern in each half, a deterministic exceptional panel and pseudorandom words. The original full-program runner rotates paths. Timings use 12 post-warmup command buffers per path with 16 dispatches and inter-dispatch buffer barriers each. The oracle for these probes is stock WinMac. See [GPU log](msc/raw/composed-gpu.log) and [saved buffers](direct/raw/composed/).

**Negative extension.** After composition and census, `python3 msc/scripts/masked.py --build` handles masked constant shifts in another private tree. Then `python3 msc/scripts/convert.py --synthetic probe_pack.masked probe_escape.masked` and `CHECK_VARIANTS=masked python3 direct/scripts/full_run.py check-masked 5 probe_pack probe_escape`. The pack case retained 8/12 repairs. It saved no additional sites on the [126 partially covered inputs](msc/raw/masked.csv), and the control showed timing movement comparable to the change. Leave this extension out of the primary pass.

## Additional native probes

After the original feasibility bundle is restored and agx/scripts/build.py has produced the local probe, use Python with math.fma (3.13 or later). Commands from research/. These are authored synthetic inputs. All substituted binaries must be exact matches to another compiler-emitted body.

```sh
python3 agx/scripts/operands.py
python3 agx/scripts/operands.py --held
python3 agx/scripts/fma_fields.py --held
python3 agx/scripts/field_swaps.py
python3 agx/scripts/fused.py
python3 agx/scripts/fpview_test.py --swap
python3 agx/scripts/fpview_hold.py --run
python3 agx/scripts/fpview_hold.py --extra
python3 agx/scripts/store_field.py
python3 agx/scripts/divergence.py --run
python3 agx/scripts/archive_ir.py d1_active d1_vote d1_sum d1_prefix
python3 agx/scripts/explicit.py --swaps --run
```

[AGX details](agx/README.md#follow-up-on-operands-and-arithmetic-framing). The mask diagnostic saves both predictions even where they disagree. Test inputs, per-lane outputs, source, emitted main and containers are in agx/artifacts/operands.

## Wave32 and participation semantics

Run after the additional native probes, full GFX10 controls and compiler panel preparation. The converter, pipeline and execution steps require Metal access. Keep this order since the scripts successively extend a disposable test crate. A fresh dynamic label is required on reruns.

```bash
python3 msc/scripts/waves.py make
python3 msc/scripts/waves.py convert
python3 msc/scripts/waves_run.py
python3 air/scripts/ballot.py
python3 air/scripts/ballot.py --run
python3 msc/scripts/crosslane.py build
python3 msc/scripts/crosslane.py convert
python3 msc/scripts/crosslane_run.py
for x in first first_fix; do
  for step in build convert run; do python3 msc/scripts/$x.py "$step"; done
done
python3 msc/scripts/first_dynamic.py build
python3 msc/scripts/first_dynamic.py convert
python3 msc/scripts/first_dynamic_run.py dynamic-repeat
python3 msc/scripts/first_reach.py --build
python3 msc/scripts/first_survival.py --build
python3 msc/scripts/first_survival.py --strict --build
python3 msc/scripts/first_summary.py
python3 msc/scripts/first_panel.py build
python3 msc/scripts/first_panel.py convert
python3 msc/scripts/first_panel.py archive
python3 msc/scripts/first_context.py
```

[Controls and intentional mismatches](WAVE32.md). The two survival sweeps skip completed hashes in their CSV, appending failures to separate logs. Archive and context steps are independent. The archive host creates pipelines without dispatching the game shaders.

## Nested selection and guarded sampling

Use the Wave32 tools and strict scan above. At one point Xcode stopped finding the installed Metal component. Adding its bin directory to PATH fixed the lookup without installing anything. The commands below use Bash. The private compiler overlays are order-sensitive. All diagnostic loop tests use the built-in limit option and retain the original production default separately.

```bash
for bin in /var/run/com.apple.security.cryptexd/mnt/com.apple.MobileAsset.MetalToolchain-*/Metal.xctoolchain/usr/bin; do
    if test -x "$bin/metal-opt"; then export PATH="$bin:$PATH"; break; fi
done
for op in make convert build; do python3 msc/scripts/waterfall.py "$op"; done
python3 msc/scripts/waterfall.py run wf-repeat
python3 msc/scripts/waterfall.py run wf-reverse direct inner nested
python3 msc/scripts/inner.py install test cap controls compile convert cconvert
python3 msc/scripts/inner_run.py build
SINGLE=1 SHORT=1 python3 msc/scripts/inner_run.py inner-one-repeat
python3 msc/scripts/inner_run.py inner-repeat base inner
python3 msc/scripts/inner_run.py inner-reverse inner base
python3 msc/scripts/inner_scan.py emit summary convert
python3 msc/scripts/inner_panel.py archive
python3 msc/scripts/inner_order.py
python3 msc/scripts/inner_escapes.py
python3 msc/scripts/inner_dynamic.py cap cconvert build convert
python3 msc/scripts/inner_dynamic_run.py build
python3 msc/scripts/inner_dynamic_run.py dyn-cap-repeat base40 inner40
python3 msc/scripts/inner_dynamic_run.py dyn-repeat base inner
python3 air/scripts/texture.py
python3 msc/scripts/inner_dynamic_run.py air-repeat base inner clean guard both
python3 msc/scripts/inner_guard.py install test compile emit convert
python3 msc/scripts/inner_dynamic_run.py guarded-repeat base inner guard branch
python3 msc/scripts/inner_dynamic_run.py guarded-reverse branch guard inner base
python3 msc/scripts/inner_final.py convert archive report
python3 scripts/texture_audit.py
```

[Interpretation and raw results](TEXTURES.md). The audit reads the original labels. New runs require fresh labels. In the HLSL study the name branch denotes the deliberately divergent diagnostic. In the GFX10 study it denotes the final WinMac guarded version. Both are synthetic.

For explicit mip levels, run after the guarded compiler installation.

```bash
python3 msc/scripts/inner_lod.py build convert
python3 msc/scripts/inner_lod_run.py build
python3 msc/scripts/inner_lod_run.py mip-repeat base inner branch
python3 msc/scripts/inner_lod_run.py mip-reverse branch inner base
python3 scripts/mips.py
```

## Stock MSC AIR and typed resources

From the research directory, after MatMul reconstruction, vector AIR generation, full GFX10 controls and the two archive panels. Put the component tools on PATH. Use a fresh replay label for each invocation. Each retained manifest under `replay/raw/` records the actual arguments, input SHA-256 and runner SHA-256.

```bash
bin=(/var/run/com.apple.security.cryptexd/mnt/com.apple.MobileAsset.MetalToolchain-*/Metal.xctoolchain/usr/bin)
export PATH="${bin[0]}:$PATH"  # Bash
export STUDY_DIRECT="$PWD/direct/artifacts/gemm.metallib"
p=replay/artifacts
air/scripts/py air/scripts/stock_demand.py $p/current $p/stock-demand strict
air/scripts/py air/scripts/stock_demand.py $p/current $p/stock-exact
python3 air/scripts/stock_test.py --scan
air/scripts/py air/scripts/stock_panel.py build
python3 air/scripts/stock_panel.py archive
cases=(layout-64-128-128 wide-64-520-128 wide-64-1536-128 layout-128-256-64 layout-8-32-8 wide-80-264-72)
python3 replay/scripts/run.py freshFour current stock-exact 72 "${cases[@]}"
python3 replay/scripts/run.py freshEdge current stock-exact 4 layout-edge-{initial,multiply,add,random,zero}
python3 air/scripts/fences.py $p/stock-exact
python3 air/scripts/formats.py
bash air/scripts/texels.sh
python3 air/scripts/views.py
python3 air/scripts/fences.py $p/fmt-combined
python3 replay/scripts/run.py freshFormats stock-exact fmt-combined 64 "${cases[@]}"
python3 replay/scripts/run.py freshBound fmt-combined view-bounded 64 "${cases[@]}"
agx/scripts/extract $p/{current,stock-exact,fmt-combined,view-bounded}.metallib.archive
floats=(arithmetic probe_{serial,mac,short,long,pack,escape,feedback,expose})
integers=(rne round mixed split probe_{escape,feedback,expose,pack})
for n in "${floats[@]}"; do
  a=direct/artifacts/full/$n
  air/scripts/py air/scripts/stock_demand.py "$a" "$a.stock"
done
for n in "${integers[@]}"; do
  a=direct/artifacts/full/$n
  air/scripts/py air/scripts/stock_demand.py "$a" "$a.intstock" integer
done
CHECK_VARIANTS=stock python3 direct/scripts/full_run.py new-graph 5 "${floats[@]}"
CHECK_VARIANTS=intstock python3 direct/scripts/full_run.py new-integer 5 "${integers[@]}"
python3 scripts/verify.py
```

The [stock audit](scripts/stock_audit.py) checks retained original runs and artifacts. The replay audit also checks fresh manifest directories. Use the [resource table](AIR-MATMUL.md#isolating-resource-costs) to select pairs, e.g. `fmt-combined-read` and `view-bounded-relaxed`. Only run these resource variants with the designated aligned, non-aliasing MatMul fixtures.

## Wave64 control flow and scratch lifetime

Work from the research directory with the earlier AGX probe, replay build, msc/raw/joined.csv and original and two-slot HairOnly libraries present. Use Metal access for conversion as well as execution. The build exports pinned sources to a private tree. The new scripts reuse the upstream Rust test inputs and callbacks and the earlier archive harness. Set PATH for the component tools as above. Use a fresh copy of the raw directories or new labels when repeating timings. The saved verification operates on the named runs.

```bash
curl -fLsS https://gpuopen.com/download/machine-readable-isa/latest/ -o msc/artifacts/amd-spec.zip
unzip -p msc/artifacts/amd-spec.zip amdgpu_isa_rdna2.xml >msc/artifacts/amd-rdna2.xml
shasum -a 256 msc/artifacts/amd-rdna2.xml
python3 msc/scripts/halves.py build
python3 msc/scripts/halves.py convert
python3 msc/scripts/halves_run.py
python3 msc/scripts/lock.py build
python3 msc/scripts/lock.py convert
python3 msc/scripts/lock_run.py
python3 msc/scripts/vcc_reach.py --build
python3 msc/scripts/vcc_context.py
for op in build convert run; do python3 msc/scripts/lock_exact.py "$op"; done
python3 msc/scripts/lock_scale.py build
python3 msc/scripts/lock_scale.py convert
python3 msc/scripts/lock_bench.py lock-scale
PYTHONPATH=msc/scripts python3 -c 'from lock_bench import *; execute("lock-back",names[::-1],["v3","v2","v0"])'
for test in lock_positions lock_traffic; do
  python3 msc/scripts/$test.py build
  python3 msc/scripts/$test.py run
done
python3 msc/scripts/lock_ratios.py
cases=(full multi center scattered corner edge)
python3 replay/scripts/run.py hairWriter hair-v2 hair_writer 144 "${cases[@]}"
python3 replay/scripts/run.py hairPeer hair-v2 hair_peer 144 "${cases[@]}"
python3 replay/scripts/run.py hairBoth hair-v2 hair_both 144 "${cases[@]}"
python3 replay/scripts/run.py hairPeerBack hair_peer hair-v2 200 multi full center
python3 replay/scripts/run.py hairWriterBase A-hair-writer hair_writer 180 multi full center scattered corner edge
python3 replay/scripts/run.py hairWriterBack hair_writer A-hair 180 center multi full
agx/scripts/extract replay/artifacts/{A-hair-writer,hair_writer,hair_peer,hair_both}.metallib.archive
python3 scripts/verify.py
```

The [Wave64 report](WAVE64.md) identifies the expected negative controls. The exact reference XML from AMD is stored locally. Its SHA-256 is `d671ecbc36543674ab59e9b2feffd56718fd2137e7ad913c314f2e2508b9f4f7`. The public latest URL can change. To add a case, provide a bounded GFX10 program in `msc/src/lock_scale.rs`, an expected result in `msc/src/lock_oracle.h`, and an independent check in `scripts/lock_audit.py`. Keep normal and forced selection separate.

## Native addressing, synchronization and loop controls

Run from the research directory with the Metal component in PATH as above. Raw directories named by replay and lock benchmarks must be fresh. Use the audits to inspect existing data.

```bash
python3 scripts/sync_audit.py
python3 scripts/verify.py
# Regeneration on an M5 Pro. Prepare agx/artifacts/probe.m, the extractor,
# msc/artifacts/waves/run and large wave fixtures as in the preceding sections.
for s in sync atomic shared; do python3 agx/scripts/sync.py "$s"; done
python3 agx/scripts/scope_grid.py build
python3 agx/scripts/scope_grid.py run
python3 agx/scripts/pressure.py run
python3 agx/scripts/tg_fields.py
python3 agx/scripts/tg_fields.py --held
python3 agx/scripts/tg_swap.py execute
for n in 64 16; do
    python3 agx/scripts/tg_wide.py "$n"
    python3 agx/scripts/tg_wide.py "$n" --held
done
python3 agx/scripts/wide_swap.py
python3 agx/scripts/wide_swap.py execute
python3 agx/scripts/unroll.py build
python3 agx/scripts/unroll.py run
for v in v0 v2; do
    for action in build run report; do python3 agx/scripts/loop_sweep.py "$action" "$v"; done
done
```

Prepare stock-exact, view-bounded-relaxed and the replay runner first. The loop and fence experiments are isolated AIR files. Never deploy the narrowed scopes to unknown bindings. The program refuses a workgroup barrier reachable after any recognized device write in these MatMul variants. The disjoint allocation assumption still comes from the caller.

```bash
python3 air/scripts/scope.py stock-exact fmt-combined fmt-combined-read view-bounded view-bounded-relaxed current-typed
for f in stock-exact stock-exact-local view-bounded-relaxed-local; do
    python3 agx/scripts/loop_sweep.py mat "$f"
done
python3 air/scripts/scope_parts.py stock-exact stock-exact_inner2
export STUDY_DIRECT="$PWD/direct/artifacts/gemm.metallib"
six=(layout-64-128-128 wide-64-520-128 wide-64-1536-128 layout-128-256-64 layout-8-32-8 wide-80-264-72)
python3 replay/scripts/run.py checkLoop stock-exact stock-exact_inner2 72 "${six[@]}"
python3 replay/scripts/run.py checkScope stock-exact stock-exact-local 72 "${six[@]}"
python3 replay/scripts/run.py checkAll current view-bounded-relaxed-local_inner2 48 "${six[@]}"
python3 replay/scripts/run.py checkStress current view-bounded-relaxed-local_inner2 12 layout-edge-{initial,multiply,add,random,zero}
agx/scripts/extract replay/artifacts/{stock-exact_inner2,stock-exact-local,view-bounded-relaxed-local_inner2}.metallib.archive
```

See the [recorded comparisons](SYNC.md). All other invocations are recorded in `replay/raw/<label>/manifest.json` under argv (substitute a new label). The archives are produced by replay, so extract every variant to be analyzed first. On the complete recorded set use
```bash
python3 agx/scripts/sync_view.py stock-exact{,_inner2}-bar-{device,texture,shared,s1,s2} stock-exact_{inner2,inner4} {stock-exact,view-bounded-relaxed}-local_{inner2,inner4,outer2,outer4}
python3 agx/scripts/sync_cross.py
```

### Isolated WinMac narrowing and replay guard

Use the demand-match tree from the conversion census and the instrumented PR71 copy. The generated runner resides in replay/artifacts. Keep variant selection off for arbitrary workloads.

```bash
python3 msc/scripts/scope_build.py build check
(cd msc/artifacts/scope-build && cargo test --offline --release -q -p winmac-shader --lib scope_graph_tests)
python3 msc/scripts/convert.py scope-off scope-dx
python3 air/scripts/scope.py scope-off-typed
python3 replay/scripts/scope_tool.py
export STUDY_DIRECT="$PWD/direct/artifacts/gemm.metallib"
python3 replay/artifacts/run_scoped.py guardCheck scope-off scope-dx 72 "${six[@]}"
python3 replay/artifacts/run_scoped.py guardEdge scope-off scope-dx 12 layout-edge-{initial,multiply,add,random,zero}
python3 replay/artifacts/run_scoped.py guardAir scope-off scope-off-typed-local 56 wide-64-1536-128
for why in duplicate overlap overflow zero descriptor; do
    STUDY_REFUSE="$why" python3 replay/artifacts/run_scoped.py "guard-$why" scope-off scope-dx 8 wide-64-520-128
done
agx/scripts/extract replay/artifacts/scope-{off,dx,off-typed-local}.metallib.archive
python3 msc/scripts/scope_census.py
python3 msc/scripts/scope_archives.py
python3 scripts/scope_audit.py
```

The census resumes completed rows. The audit reads the original labels and their tool hashes. Preserve those hashes and use a fresh directory if changing the replay tool.

## Profile-wide traversal

Use the previous RT build and adaptive test to prepare hot, hot.csv, mask.metal and bench.m. Also prepare the wave probe dxc, archive-panel and Metal component PATH. These paths are all local. The series script skips existing anchors and completed entries. Check the saved hashes before regenerating.

```bash
python3 rt/scripts/series.py emit
python3 rt/scripts/series.py convert
python3 rt/scripts/series.py archive
python3 air/scripts/tile.py current stock-exact scope-off scope-dx A-hair hair-v2 view-bounded-relaxed-local
python3 air/scripts/tile_test.py --scan
python3 rt/scripts/mask_source.py source convert
python3 rt/scripts/mask_run.py build
# On a fresh output tree. Otherwise use the saved mask-fwd and mask-rev.
python3 rt/scripts/mask_run.py run mask-fwd
python3 rt/scripts/mask_run.py run mask-rev reverse
xcrun clang++ -std=c++17 -O3 -ffp-contract=off rt/src/mask_cpu.cpp -o rt/artifacts/mask-cpu
rt/artifacts/mask-cpu rt/raw/mask-fwd
python3 rt/scripts/mask_check.py
python3 rt/scripts/traversal.py profile
python3 rt/scripts/traversal_audit.py
```

All game-derived series inputs and outputs remain ignored. The only executable kernels in this section are the earlier mask source and synthetic variants. The optional tagged matrix trials used the guarded runner with scope-off as original and scope-off-tile2 or scope-dx-tile2 as candidate. A binding check message of narrow means the candidate was allowed, independent of which library the experiment provided.

### Control flow and guarded mask edits

After the profile series and CPU mask check, run from this directory with the Metal component on PATH. The profile commands only compile, extract or inspect shaders. Only the synthetic fixtures enter the GPU timing runner. Keep existing folders intact when rerunning trials.

```bash
python3 rt/scripts/check_cfg.py
python3 rt/scripts/mask_shape.py
python3 rt/scripts/mask_guard.py
python3 rt/scripts/mask_effects.py
python3 rt/scripts/mask_fixture.py build
python3 rt/scripts/mask_negative.py
python3 rt/scripts/mask_fixture.py run model-fwd
python3 rt/scripts/mask_fixture.py run model-rev reverse
python3 rt/scripts/model_check.py
python3 rt/scripts/clear_test.py build
python3 rt/scripts/clear_test.py run clear-fwd
python3 rt/scripts/clear_test.py run clear-rev reverse
python3 rt/scripts/clear_test.py check
python3 rt/scripts/mask_panel.py build
python3 rt/scripts/mask_panel.py archive
python3 rt/scripts/mask_audit.py
```

### Isolated Resolve arithmetic

Run after the previous profile and mask commands, from this directory, with the Metal component on PATH. All derived IR stays in `rt/artifacts/slice/` and `rt/artifacts/density/`. The build checks a specific typed AIR hash and exits on a different artifact. The first block rebuilds synthetic bindings for one arithmetic region. The second operates on local profile modules without dispatch. Named run directories must be fresh. Use the last two audit scripts to check saved experiments in place.

```bash
python3 rt/scripts/slice_memory.py
python3 rt/scripts/slice_build.py
python3 rt/scripts/slice_run.py slice-probe probe
python3 rt/scripts/slice_extra.py build
python3 rt/scripts/slice_partial.py build
python3 rt/scripts/slice_cap.py build
# Each suite runs the same programs in opposite submission orders.
run_slice_pair() {
    program="$1"
    label="$2"
    shift 2
    python3 "rt/scripts/slice_${program}.py" run "${label}-fwd" "$@" &&
    python3 "rt/scripts/slice_${program}.py" run "${label}-rev" "$@" reverse
}
run_slice_pair extra slice
run_slice_pair mix mix
run_slice_pair short short 4
run_slice_pair short mid 16
run_slice_pair spread full4 short
run_slice_pair spread full
run_slice_pair partial part
run_slice_pair partial part16 mid
run_slice_pair cap cap
run_slice_pair cap cap4 short
python3 rt/scripts/slice_cpu.py build slice-fwd mix-fwd short-fwd mid-fwd
```

```bash
python3 rt/scripts/density_panel.py build
python3 rt/scripts/density_panel.py archive
python3 rt/scripts/slice_check.py
python3 rt/scripts/slice_audit.py density
```

The audit reconciles the saved programs, CPU buffers, case manifests, all four tables, controls and archived body hashes. The one-record host function is compiled by Xcode clang for arm64. Its target triple override warning is expected. Metadata and resource indices for the isolated module follow the mask probe, independent of the full Resolve interface.

### Native conversions and FMA attribution

Run after the signed operand probes and the typed stock-exact MatMul, wide 80 × 264 × 72, direct AIR, archive-panel and PR58 runner builds. Keep the Metal component on PATH. These commands for the synthetic controls use strict hits with the original descriptor.

```bash
python3 agx/scripts/conversions.py
python3 agx/scripts/conversions.py held
python3 agx/scripts/cv_test.py
python3 agx/scripts/cv_swap.py
python3 agx/scripts/cv_vector.py
python3 agx/scripts/cv_vec_swap.py
python3 agx/scripts/cv_vec_swap.py run
python3 agx/scripts/cv_edge.py run
python3 agx/scripts/mixed_fma.py run
python3 agx/scripts/mixed_contract.py run
python3 agx/scripts/mixed_pairs.py run
python3 agx/scripts/archive_ir.py h0120 packed_h0120 mf_low_012_packed mf_low_012_native mf_low_012_separate mf_low_012_separate_off
python3 agx/scripts/cv_audit.py
```

Use the following for the full MatMul. Generated modules and basis fixtures stay in `agx/artifacts/fma-map/`. The runner is the same binary as the main study, with a separate results root in `agx/raw/fma-trials/` and `agx/raw/fma-holdout/`. Retain exit-2 reports for the intentional differences. Rerun the two final checks from saved outputs without GPU access. The build and dispatch scripts resume complete labels. Use a fresh folder for changed compiler settings.

```bash
python3 agx/scripts/fma_map.py build archive check
python3 agx/scripts/fma_sign.py build archive check
python3 agx/scripts/fma_sign.py build archive check full
python3 agx/scripts/fma_replay.py build
python3 agx/scripts/fma_replay.py run
python3 agx/scripts/fma_extend.py build run
python3 agx/scripts/fma_attribution.py
python3 agx/scripts/fma_extend.py check
```

### Cross-stage signs and loop distances

First finish the tagged compiler, loop variants and native FMA experiments. Start from the same private WinMac copy and Metal toolchain PATH as above. The following create private copies, emit deliberately altered shaders and run only compiler-produced programs. Run prepare on a fresh marker directory. Keep the original container and other inputs unchanged.

```bash
python3 msc/scripts/markers.py prepare emit full
python3 msc/scripts/markers.py convert archive full
python3 msc/scripts/marker_check.py
python3 msc/scripts/marker_run.py build run check
python3 agx/scripts/fma_panel.py build archive check
python3 agx/scripts/fma_repeat.py build archive check
python3 agx/scripts/distance_test.py run short long nested verylong
python3 agx/scripts/fma_reconcile.py build archive check
python3 agx/scripts/distance_audit.py
```

For saved runs only, run marker_check, marker_run check, fma_reconcile check and distance_audit. The last also reads all 131 original Resolve and Gather mains. To inspect one file independently, run `python3 agx/scripts/distance.py agx/artifacts/corpus/loop1.bin`. It prints the input filename, offset, raw window, displacement, target and adjacent bytes. Read the [scope of the masks](BRANCHES.md) before using them on another program.

### Matrix dimensions and heap controls

Requires the earlier direct GEMM, stock/signed/tagged/scope compilers, saved 16×16 AIR variants, local three containers and the Metal toolchain on PATH. The [source resolver](replay/scripts/shapes.py) accepts STUDY_ABC pointing to the earlier native-abc folder containing bench.m, frequency.csv and matrix.metal. It verifies their hashes and retains a local copy. `metal` on PATH must point to the actual toolchain binary. Here the Xcode `xcrun metal` stub reported a missing toolchain. All output folders are local and ignored. For a repeat on the same machine choose fresh labels in the experiment wrapper so no results are replaced.

```bash
python3 replay/scripts/shapes.py inputs emit convert passes
python3 replay/scripts/shape_bench.py build pilot
air/scripts/py direct/scripts/tails.py
python3 replay/scripts/shape_bench.py six full split
air/scripts/py direct/scripts/heap_gemm.py
python3 replay/scripts/shape_bench.py binding heapall heapsplit
# Offline checks and summaries
python3 replay/scripts/shape_check.py pilot six full split binding heapall heapsplit
python3 replay/scripts/shape_table.py
```

Each replay/raw/shapes subfolder retains the plan, library and archive hashes, load log, measurements and an outputs.bin with the GPU and CPU halves in validation-row order. The time of a validation row (trial −1) is never used. See [recorded dimensions](SHAPES.md).

### Typed reader experiment

Start from the [matrix contracts](SHAPES.md), previous scope-build compiler, scope-census hashes and the unchanged study harness. The following are local, disposable builds and controlled replays. Use a fresh run label for repeated measurements.

```bash
python3 air/scripts/shape_sync.py build fence fence-rev
python3 msc/scripts/readers.py install prepare convert check
python3 msc/scripts/reader_test.py build srv srv-rev native
python3 msc/scripts/reader_census.py
python3 msc/scripts/reader_panel.py compile archive review
python3 replay/scripts/shape_guard.py build run check
# Saved results only
python3 replay/scripts/shape_check.py fence fence-rev srv srv-rev
python3 msc/scripts/readers.py check
python3 msc/scripts/reader_test.py native
python3 msc/scripts/reader_panel.py review
python3 replay/scripts/shape_guard.py check
```

The corpus scan resumes completed rows. Keep its output separate from other builds. See [qualification and limitations](READERS.md).

## Threadgroup addresses

After the typed readers, scoped runner, shape and view builds, set the Metal component on PATH. From this directory run the following. Use fresh labels for any new measurements. The benchmark programs refuse to overwrite prior run directories.

```sh
python3 msc/scripts/phase_build.py build trace
python3 air/scripts/phase_ir.py
python3 air/scripts/phase_lds.py build phase phase-rev
python3 air/scripts/phase_extra.py native phase-k phase-check
python3 air/scripts/phase_bounds.py build bounds bounds-rev
air/scripts/py air/scripts/lds_test.py test
clang -fobjc-arc -Wall -O2 air/src/lds.m -framework Foundation -framework Metal -o air/artifacts/lds/probe
air/artifacts/lds/probe
air/scripts/py air/scripts/lds_test.py check
python3 air/scripts/lds_bench.py build lds lds-rev lds-wide lds-wide-rev native aligned
export STUDY_DIRECT="$PWD/direct/artifacts/gemm.metallib"
python3 replay/artifacts/run_scoped.py my-range stock-exact lds-stock1 80 wide-64-1536-128
python3 replay/artifacts/run_scoped.py my-srv shapes/h0-srv shapes/h0-srvbound 80 wide-64-1536-128
python3 replay/artifacts/run_scoped.py my-views lds-view1 lds-view2 80 wide-64-1536-128
python3 scripts/verify.py
```

Exact pair names, samples, cases in order and library hashes for each aligned run are in `replay/raw/lds-*/manifest.json`. The last audit checks these against the local files. `python3 replay/scripts/shape_check.py phase phase-rev phase-k phase-check bounds bounds-rev lds lds-rev lds-wide lds-wide-rev` rechecks the other buffers in place.

## Emitter bounds and corpus attribution

From this directory after the preceding threadgroup work, reader corpus scan, lock probes, archive-panel and private Metal tools setup. The installation only writes under ignored `msc/artifacts/study-lds`. Run the commands in sequence, since the converter has a shared private build output. The first four device labels use fresh directories. The corpus scan and panel resume existing rows.

```sh
python3 msc/scripts/lds_build.py install prepare convert
python3 msc/scripts/lds_device.py compare ldssrc ldssrc-rev native ldsstress
python3 msc/scripts/lds_device.py ldspanel ldspanel-rev
python3 msc/scripts/lds_census.py scan
python3 msc/scripts/lds_panel.py prepare archive review
python3 msc/scripts/lds_attribution.py
python3 msc/scripts/lds_controls.py build convert device
python3 scripts/lds_audit.py
```

The final command checks local evidence independently of any Metal execution. The controls import the existing synthetic native layout and standalone lock replay host. See [results and contract](LDS.md#transfer-to-the-winmac-emitter).

## Gather sampling and binary32 controls

Requires the four original RT anchors, typed AIR, Metal toolchain PATH, and previous synthetic full, signed, demand, integer stock and direct AIR builds. New device runs require fresh directories. Run the last three checks to audit the retained outputs.

```sh
python3 rt/scripts/gather_run.py build
python3 rt/scripts/gather_run.py run gather0 0123456 original
python3 rt/scripts/gather_host.py build gather0
python3 rt/scripts/gather_edit.py
python3 rt/scripts/gather_run.py run gather1 0123456 original ftz shift mag drop
python3 rt/scripts/gather_run.py run gather2 6543210 drop mag shift ftz original
python3 air/scripts/sweep.py build pilot full
python3 rt/scripts/gather_run.py check gather0 gather1 gather2
python3 rt/scripts/gather_host.py gather0
python3 air/scripts/sweep.py check
```

The full control streams 4 Mi words per batch to six pipelines. Only counters, first/last words and hashes are needed for the sweep audit. Original per-lane results of the Gather region are under `rt/raw/gather*/`. [Interpretation](GATHER.md).

## Gather texture and scheduling controls

Use the preceding 32,768-lane Gather fixture. These schedules require exactly 1,024 groups. The build obtains Metal intrinsic signatures from the installed compiler using a local module cache.

```sh
python3 rt/scripts/gather_order.py build order order-rev
python3 rt/scripts/gather_views.py types build gviews gviews-rev
python3 rt/scripts/gather_samples.py build device check
python3 rt/scripts/gather_formats.py build negative wide unorm check
python3 rt/scripts/gather_layout.py build glayout glayout-rev
python3 rt/scripts/gather_audit.py
```

The last command recomputes the comparisons for nine runs and checks the sample and format controls from disk. Expected numeric failures are verified separately. [Findings](GATHER.md#sampled-formats-and-locality).

## Direct translation of retained compute graphs

Run from this directory after the range and reader study, including the mixed GFX10 fixtures, the PR58 scoped adapter, shape bench and shape guard build. [Evidence and layouts](SSA-AIR.md). The preserved compiler is a copy of the private study-lds tree. The offline build only needs its local dependencies. Keep the first three packing invocations separate in the order shown to preserve the original shared-context type names. Fresh runs use unused output labels or a separate working copy. Existing runs can be checked without dispatch or overwriting libraries using the final block.

```sh
python3 direct/scripts/module_build.py install controls matrices
air/scripts/py direct/scripts/ssa.py controls matrices
air/scripts/py direct/scripts/ssa.py clean
air/scripts/py direct/scripts/ssa_views.py make
python3 direct/scripts/ssa_test.py device
python3 direct/scripts/ssa_runs.py pilot full long
air/scripts/py direct/scripts/ssa_views.py viewDiag viewRev viewFull viewLong
air/scripts/py direct/scripts/owners_test.py negatives build
air/scripts/py direct/scripts/owner_dispatch.py device check
```

```sh
python3 direct/scripts/ssa_audit.py
air/scripts/py direct/scripts/owners.py
air/scripts/py direct/scripts/owners_test.py negatives
air/scripts/py direct/scripts/owner_dispatch.py check view
```

The graph, source copy, synthetic results, build-time selector, AIR and libraries are in `direct/artifacts/module` and `replay/artifacts/shapes`. The trusted runner binds immutable CPU-created records and uses synthetic input values. Selector checks assume the same compiler-produced graph and the same local runner. Never pass a graph or archive from an untrusted source to these experimental tools.

## Direct lighting replay

Run after the [live graph setup](#direct-translation-of-retained-compute-graphs), lighting reference generation, vote study, AGX probe and Metal toolchain setup. The inventory and audit compare with existing DXIL. The light emitter itself reads only the graph. An absent NoHair disassembly can be made with the same DXC library and dump as the conversion step. Use fresh labels or an isolated output copy for GPU reruns.

```sh
export DXC_LIB="$HOME/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libdxcompiler.dylib"
test -s replay/artifacts/A-nohair.dxil.dis || msc/artifacts/dump replay/artifacts/A-nohair.dxil
python3 direct/scripts/light_graph.py
air/scripts/py direct/scripts/light_air.py hair-2 nohair-0 hair-0
air/scripts/py direct/scripts/light_variants.py base msc
air/scripts/py direct/scripts/light_sampler.py
msc/artifacts/archive-panel 8 8 1 replay/artifacts/light-hair-2.metallib
msc/artifacts/archive-panel 4 8 1 replay/artifacts/light-nohair-0.metallib
msc/artifacts/archive-panel 8 8 1 replay/artifacts/light-hair-0.metallib
python3 direct/scripts/light_check.py run extract check
python3 direct/scripts/any_check.py build device
```

Check existing results without GPU access using `python3 direct/scripts/light_check.py check` and `python3 direct/scripts/any_check.py check`. The check requires the local fixtures and sidecars. [Interpretation and controls](LIGHT-AIR.md).

## Same-block Wave64 votes

Use the previous live lighting graphs, private study-lds tree, reader census, converted light libraries, wave harness, archive-panel and toolchain PATH. These commands build into ignored directories only. The replay commands require fresh labels. The scripts list the names and can be imported to run fresh copies of those steps.

```sh
air/scripts/py direct/scripts/light_reuse.py build
python3 direct/scripts/reuse_check.py run extract
python3 msc/scripts/reuse_build.py install prepare convert
python3 direct/scripts/reuse_check.py emit run extract
python3 msc/scripts/reuse_test.py fixtures convert_tests run
python3 msc/scripts/reuse_test.py --branch fixtures convert_tests run
python3 msc/scripts/reuse_census.py scan
python3 msc/scripts/reuse_panel.py prepare archive review
```

Recheck retained outputs offline.

```sh
PYTHONPATH=direct/scripts python3 -c 'from light_reuse import guard_tests; guard_tests()'
python3 direct/scripts/reuse_check.py check
python3 direct/scripts/reuse_check.py emit check
python3 msc/scripts/reuse_test.py audit
python3 msc/scripts/reuse_test.py --branch audit
python3 msc/scripts/reuse_panel.py review
python3 msc/scripts/reuse_dead.py
```

## Full RT graphs and binding tests

After the live-graph compiler, RT series, private converter and strict archive-panel setup above. Keep the Metal component tools on PATH. Run from this directory. The full program list has no dispatch step. Graph, build and archive tables resume missing hashes.

```sh
python3 direct/scripts/rt_graph.py install first all review
python3 direct/scripts/rt_inventory.py
air/scripts/py direct/scripts/rt_batch.py build review
python3 direct/scripts/rt_batch.py archive review
python3 direct/scripts/rt_compare.py audit
```

The following commands dispatch only the four synthetic fixtures. Existing paths in raw hold the recorded run. Use fresh destinations and corresponding checker labels when taking additional measurements.

```sh
for mode in baseline vertical line explicit
do
    if test "$mode" = baseline
    then python3 direct/scripts/rt_fixture.py build convert verify
    else python3 direct/scripts/rt_fixture.py "--$mode" build convert verify
    fi
done
air/scripts/py direct/scripts/rt_quad.py
air/scripts/py direct/scripts/rt_air.py rtline rtlevel
python3 direct/scripts/rt_four.py build
python3 direct/scripts/rt_four.py run check
```

The labels rtcase-rt and rtquad-rt retain the original incorrect linear mapping. The positive four-path test uses the fixed suffix for these programs. The initial host descriptor error is saved in direct/raw/rtbind/stderr.log. To reproduce the negative and discriminating controls on a clean run, after building the host, use the following.

```sh
a=direct/artifacts/rt
mkdir direct/raw/rtbind1 direct/raw/rtbind2 direct/raw/rtline1 direct/raw/rtlevel1
"$a/host" "$a" direct/raw/rtbind1 rtcase rtcase-rt >direct/raw/rtbind1/runs.csv
"$a/host" "$a" direct/raw/rtbind2 rtcase rtcase-rt rtcase-fixed rtquad rtquad-rt rtquad-fixed >direct/raw/rtbind2/runs.csv
"$a/host" "$a" direct/raw/rtline1 rtline rtline-rt >direct/raw/rtline1/runs.csv
"$a/host" "$a" direct/raw/rtlevel1 rtlevel rtlevel-rt >direct/raw/rtlevel1/runs.csv
python3 direct/scripts/rt_oracle.py
```

For offline review, use only rt_compare.py audit, rt_four.py check and rt_oracle.py. They require the retained local sidecars and regenerate the CSV summaries. [Interpretation](RT-SSA.md).

## Resolve widening attribution

Use the same Apple MetalToolchain bin on PATH as for AIR repacking. Requires the [131 RT graphs](RT-SSA.md) and the [bounded loop](SLICE.md). Full programs are compiled only. The loop uses the original five-descriptor driver with the mixed and short tables.

```sh
python3 air/scripts/rtcv.py inventory report
python3 air/scripts/rtcv_loop.py build bench audit
python3 air/scripts/rtcv_native.py build archive audit summary
```

Only bench and archive need device access. Rerun audit on saved data. To make new timing runs use new labels in rtcv_loop.py and preserve the original control references. The [interpretation](WIDEN.md) separates widened calls from native code.

## Whole Gather

Requires the precomputed RT graphs, MSC and direct libraries and the early-CSE step in [Resolve widening attribution](#resolve-widening-attribution). From research/ the first four commands run without a GPU. The benchmark creates private copies and never changes runtime libraries or the study archives.

```sh
python3 rt/scripts/whole.py
python3 rt/scripts/whole_run.py build pilot negative
python3 rt/scripts/whole_device.py build
python3 rt/scripts/whole_batch.py
python3 rt/scripts/whole_device.py run check01 776d 1 1 1
python3 rt/scripts/whole_device.py run check02 776d 1 1024 9
python3 rt/scripts/whole_device.py run serial-check03 776d 1 1024 12
python3 rt/scripts/whole_device.py run serial-check04 776d 1 1024 12 rev
python3 rt/scripts/whole_audit.py
```

The run arguments are a fresh label, short hash 776d or 8bbc, profile, group count, trial count and optional rev. The serial- prefix selects the batched timestamp implementation. Use 1,024 groups with it. The last command specifically audits the retained sixteen full panels, rejection cases and clock pilots. For new runs use `python3 rt/scripts/whole_device.py audit LABEL` and `PYTHONPATH=rt/scripts python3 -c 'from whole_audit import save; save(["serial-check03","serial-check04"],"check")'`. The [report](WHOLE-GATHER.md) describes the two timing methods. Keep all generated files local.

## Gather stress and exponentials

Build the [whole Gather](#whole-gather) tools first. Use the MetalToolchain bin on PATH. These CPU-only commands document input selection. Frozen modes 2–5 in the driver can be used without a new search.

```sh
python3 rt/scripts/whole_search.py build pilot scan tuned grid
python3 rt/scripts/whole_device.py run active-example 776d 3 1024 2
python3 rt/scripts/whole_device.py run serial-example 776d 3 1024 9
python3 rt/scripts/whole_trace.py host
air/scripts/py rt/scripts/whole_trace.py build
python3 rt/scripts/whole_trace.py run audit trace1
air/scripts/py rt/scripts/whole_weights.py build
python3 rt/scripts/whole_weights.py run audit
python3 rt/scripts/whole_exp.py build run audit traced
python3 rt/scripts/whole_exp_gfx.py rust
python3 rt/scripts/whole_exp_gfx.py convert
air/scripts/py rt/scripts/whole_exp_gfx.py air
python3 rt/scripts/whole_exp_gfx.py prepare
python3 rt/scripts/whole_exp_gfx.py device e0 e1
python3 rt/scripts/whole_exp_check.py table
python3 rt/scripts/whole_exp.py run audit observed
python3 rt/scripts/whole_final.py active audit
```

Only the search and the host, build and audit steps are CPU-only. The last command rechecks all original saved panels including the exponential comparisons. For an audit without rebuilding also use `python3 rt/scripts/whole_trace.py audit trace1` and `python3 rt/scripts/whole_weights.py audit`. Preserve e0, e1 and all other existing labels. New e-series device runs need a fresh suffix ending in 0 or 1. The executable is derived from the full GFX10 streaming runner, so prepare that first. Trace probes skip existing directories.

For the original labels, `whole_device.run` took both hashes with modes 2 through 5, n=1024, reps=2 and labels active-HASH4-MODE. Use kinds for 776d and the reversed kinds for 8bbc. All 776d modes and 8bbc mode 3 additionally used reps=9 in both orders, labels serial-HASH4-MODE-ORDER. See [numerical caveats](EXP.md).

## Unary fields

Use the signed operand driver and the EXP section's retained synthetic e0 panel. These top-level drivers use Homebrew Python with math.exp2. Put the Apple MetalToolchain bin directory on PATH. Run from research/. The archive edits are confined to synthetic probes. For a verification pass use elementary_check, elementary_paths audit and the audit variants of the panel scripts.

```sh
PYTHONPATH=agx/scripts python3 -c 'from operands import build; build()'
python3 agx/scripts/elementary.py pilot components held blind
python3 agx/scripts/elementary_edits.py
python3 agx/scripts/elementary_edits.py run
python3 agx/scripts/elementary_cross.py
python3 agx/scripts/elementary_check.py
python3 agx/scripts/elementary_paths.py build run
python3 agx/scripts/elementary_paths.py audit
python3 agx/scripts/elementary_sites.py 776d,8bbc msc,direct
python3 agx/scripts/elementary_codes.py 9a6e,776d,8bbc msc,direct build
python3 agx/scripts/elementary_segments.py 9a6e direct,msc build
python3 agx/scripts/elementary_pairs.py msc,direct build
python3 agx/scripts/elementary_panel.py fit build
python3 agx/scripts/elementary_panel.py held build
```

The 9a6e failure in elementary_codes is intentional. The next two commands test the recovery. For existing results, replace build with audit in the last five commands. Each source key is immutable for a run. The scripts resume from retained evidence in agx/artifacts/elementary and agx/raw/elementary. Use a fresh experimental folder when changing the source or compiler. Keep those directories local. Details in [UNARY.md](UNARY.md).

Finish unmatched controls using `python3 agx/scripts/elementary_panel.py local build`, then `python3 agx/scripts/elementary_stats.py`. Recheck the saved comparisons with `python3 agx/scripts/elementary_panel.py held audit` and `python3 agx/scripts/elementary_panel.py local audit`. The subset requires CPU-side pipeline creation on a Metal device and never dispatches an edited unary operation in a retained full shader.

## Whole Resolve

Needs the [full graphs](#full-rt-graphs-and-binding-tests), [widening controls](#resolve-widening-attribution) and the private Gather timing source from `python3 rt/scripts/whole_batch.py`. Keep the MetalToolchain on PATH. The following are construction commands for fresh output locations. When using the retained results, run the audit commands below instead. See [WHOLE-RESOLVE.md](WHOLE-RESOLVE.md).

```sh
python3 rt/scripts/resolve_info.py 29be census 9a6e
python3 rt/scripts/resolve_code.py
python3 rt/scripts/resolve_build.py build
python3 rt/scripts/resolve_device.py build
python3 rt/scripts/resolve_gate.py build
python3 rt/scripts/resolve_device.py run probe 1 1
for m in 0 1 2 3 4; do python3 rt/scripts/resolve_device.py run "mask-$m" 256 2 "$m"; done
python3 rt/scripts/resolve_observe.py host prepare
python3 rt/scripts/resolve_observe.py run 4 2 3 1 0
python3 rt/scripts/resolve_first.py prepare
python3 rt/scripts/resolve_first.py run 4 3 2 1 0
python3 rt/scripts/resolve_time.py build
python3 rt/scripts/resolve_time.py run 4 0 3
```

Retained checks with no GPU dispatch use the following commands. Expect zero mismatch counts in all observation columns and zero overlapping clock intervals.

```sh
python3 rt/scripts/resolve_gate.py audit
python3 rt/scripts/resolve_device.py audit probe mask-{0,1,2,3,4}
python3 rt/scripts/resolve_observe.py audit mask-{0,1,2,3,4}
python3 rt/scripts/resolve_first.py audit 0 1 2 3 4
python3 rt/scripts/resolve_time.py audit time-{0,3,4}-{fwd,rev}
```

### Resolve placement and deeper host cases

Follow the preceding builds. The original named no-op fails native identity. Skip its timing run and restore numeric value order first. Keep each timing run in a fresh directory. The check command only consumes retained files and uses metal-opt from the active Metal toolchain.

```sh
python3 rt/scripts/resolve_delay.py prepare
python3 rt/scripts/resolve_renumber.py prepare
python3 rt/scripts/resolve_renumber.py run 0 4
python3 rt/scripts/resolve_delay_check.py
python3 rt/scripts/deep_code.py
python3 rt/scripts/deep_cpu.py build
python3 rt/scripts/deep_admit.py cpu 1 16 256
python3 rt/scripts/deep_admit.py audit 1 16 256
python3 rt/scripts/deep_report.py finite-1-1 39807 39826
```

CPU admission files include executable hashes. A local rebuild may require regenerating CPU runs. Earlier diagnostic traces in rt/raw/resolve/deep use earlier instrumentation. The accepted configurations are deterministic functions of the case ID in deep_admit.py.

With the admitted cases and the previous Resolve baseline and placement captures on disk, run these from research/. The two panel commands with run skip existing directories. Use audit alone to check the local results.

```sh
python3 rt/scripts/deep_device.py build
python3 rt/scripts/deep_panel.py grid run
python3 rt/scripts/deep_panel.py grid audit
python3 rt/scripts/deep_panel.py run
python3 rt/scripts/deep_panel.py audit
python3 rt/scripts/deep_route.py finite-1-1
```

### Typed Resolve and heterogeneous masks

Read [the typed study](WHOLE-MASK.md). Requires the 9a6e texture builds, direct SSA and the two mask-panel libraries. Use explicit Metal toolchain PATH for the AIR assembler. The typed CPU build consumes the private, generated deep CPU sources. The steps through typed_cases are host-only. Grid run, typed_direct run and timing run require Metal. A completed run directory is never silently replaced by those commands.

```sh
python3 rt/scripts/typed_cpu.py build
python3 rt/scripts/typed_cases.py cpu 1
python3 rt/scripts/typed_cases.py cpu 256
python3 rt/scripts/typed_device.py build
python3 rt/scripts/typed_grid.py run
python3 rt/scripts/typed_lane.py build search
python3 rt/scripts/typed_mix.py cpu 1
python3 rt/scripts/typed_mix.py cpu 256
python3 rt/scripts/typed_direct.py prepare
python3 rt/scripts/typed_direct.py run
python3 rt/scripts/typed_direct.py audit
python3 rt/scripts/typed_time.py build
python3 rt/scripts/typed_time.py run
python3 rt/scripts/typed_balance.py cpu
python3 rt/scripts/typed_balance.py run
```

The original divergent probe used run7 from typed_device with the typed_mix.verify_both admission function, name fan8-probe, key fan8 and n=1. Recheck retained results without the GPU as follows.

```sh
for n in 1 256; do
  python3 rt/scripts/typed_cases.py audit "$n"
  python3 rt/scripts/typed_mix.py audit "$n"
done
python3 rt/scripts/typed_grid.py audit
python3 rt/scripts/typed_direct.py audit
python3 rt/scripts/typed_time.py audit
python3 rt/scripts/typed_results.py
python3 rt/scripts/typed_balance.py control
python3 rt/scripts/typed_balance.py audit
```

All typed admission files, first-lane traces, measured samples, strict pipeline archives and bitwise outputs remain local in rt/raw/resolve/typed. Paths in run.json and digests assume the captured workspace and executable builds. Start a separate output directory for a new toolchain.

## Mask pass

Requires the 131 original [RT graphs](RT-SSA.md) and their isolated compiler template, the [AIR mask pass](TRAVERSAL.md), PR58 converter, typed CPU and timing fixtures in [Whole Mask](WHOLE-MASK.md), and the Metal toolchain on PATH. These are conditional experiments. Only dispatch via the CPU-admitted runners. From `research/` inspect the retained data without a GPU as follows.

```bash
s=rt/scripts
python3 "$s/ssa_masks.py"
python3 "$s/ssa_negative.py"
python3 "$s/ssa_tail.py" audit
python3 "$s/ssa_residual.py" audit
python3 "$s/ssa_compare.py"
python3 "$s/ssa_device.py" audit
python3 "$s/ssa_participation.py" audit
python3 "$s/ssa_zero.py" audit
```

To rebuild in a fresh copy, first prepare the dependencies above. Keep existing retained measurements intact. The compiler copy, products, and manifests are under `rt/{artifacts,raw}/ssa-mask`. The typed runner also keeps outputs, clocks and individual archives under `rt/raw/resolve/typed` (emit-, participation-, zero-). The series scripts and panels resume completed entries, so use new output directories after code or environment changes.

```bash
s=rt/scripts
python3 "$s/ssa_masks.py" scan
python3 "$s/ssa_guard.py" all
python3 "$s/ssa_negative.py"
python3 "$s/ssa_tail.py" run
python3 "$s/ssa_build.py" build
python3 "$s/ssa_build.py" emit 9a6e off inspect first local owned compact
air/scripts/py "$s/ssa_air.py" direct 9a6e
python3 "$s/ssa_air.py" msc 9a6e
python3 "$s/ssa_air.py" check 9a6e
python3 "$s/ssa_device.py" probe run
python3 "$s/ssa_device.py" run
python3 "$s/ssa_series.py" emit
python3 "$s/ssa_residual.py" run
air/scripts/py "$s/ssa_series.py" direct
python3 "$s/ssa_series.py" msc
python3 "$s/ssa_series.py" archive msc
python3 "$s/ssa_series.py" archive direct
python3 "$s/ssa_compare.py"
python3 "$s/ssa_observe.py" build emit
air/scripts/py "$s/ssa_observe.py" direct
python3 "$s/ssa_observe.py" msc
python3 "$s/ssa_participation.py" run
python3 "$s/ssa_zero.py" cpu
python3 "$s/ssa_zero.py" run
```

The last compiler build installs a diagnostic only in the experiment copy. Re-running ssa_build.py build restores the isolated version without instrumentation. The [diagnostic](rt/src/ssa_observe.rs) deliberately assumes one inspected graph layout. The [optimizer](rt/src/ssa_study.rs) uses dynamic selection.

## Texture width

[Findings](WIDTH.md) · [Audit on this machine](rt/scripts/water_audit.sh) · [Stored measurements](rt/raw/water/)

From `research/`, `sh rt/scripts/water_audit.sh` rechecks CPU traces, negative controls, library and native hashes, saved snapshots, clock rows and synthetic tests. It rebuilds summary tables. The retained commands and hashes point to the local workspace. For a fresh run prepare the mask pass and typed fixtures above, the inner texture runner in `msc/artifacts/inner/run.m`, the Metal toolchain on PATH and an empty pair of `rt/{artifacts,raw}/water` directories. Use a new copy to preserve previous results. All GPU work is standalone.

```bash
s=rt/scripts
python3 "$s/water_build.py" prepare build host
python3 "$s/water_cpu.py"
python3 "$s/water_cases.py" run 1
python3 "$s/water_cases.py" run 256
python3 "$s/water_survey.py" run
python3 "$s/water_air.py"
python3 "$s/water_device.py" pilot run
python3 "$s/water_runs.py" control run
python3 "$s/water_runs.py" run
python3 "$s/water_final.py" report
python3 "$s/water_emit.py" build base check patch inspect width width-local
python3 "$s/water_synth.py" prepare test kernels all live
python3 "$s/water_rerun.py" counter
python3 "$s/water_series.py" emit
python3 "$s/water_rerun.py" run
air/scripts/py "$s/water_series.py" direct
python3 "$s/water_series.py" msc
python3 "$s/water_archive.py" ir direct msc audit
python3 "$s/water_final.py" run
python3 "$s/water_synth.py" msc
air/scripts/py "$s/water_backend.py"
python3 "$s/water_paths.py" host post metal pilot run larger big
sh "$s/water_audit.sh"
```

The private Rust copy includes the stronger retry check. To reproduce the earlier **compile-only** failure on a disposable copy, drop the `self.inner_retry` line from `rt/src/water_proof.inc` before the patch build and run `water_synth.py prepare test`. Expect the retry mutation assertion to fail. Stop that variant there. The original failing log and test are `rt/raw/water/retry-open.log` and `rt/artifacts/water/open-retry.rs`. The model command needs no GPU. Never run the malformed synthetic retry on device.

## Resolve panel

[Report](RESOLVE-PANEL.md) · [All program differences](rt/raw/siblings/complete-effects.csv)

Recheck the local results from `research/` with `sh rt/scripts/sibling_audit.sh`. This reads the retained CPU walks, shaders, responses and archives, and rewrites summaries. A fresh run requires the typed fixture, SSA mask pass and width experiment above. The output roots are `rt/{artifacts,raw}/siblings`. In addition, the combined program generator keeps its 21 new pairs beside the first one in the ignored width folders. Use the same private Rust build and the Metal tools on PATH. Retain the first large panel, which supplies archives for later panels.

```bash
s=rt/scripts
for part in first all more
do
    python3 "$s/sibling_scan.py" "$part"
done
python3 "$s/sibling_cpu.py" build pilot all next
python3 "$s/sibling_case.py" review build8 dual host
python3 "$s/sibling_series.py" emit
air/scripts/py "$s/sibling_series.py" direct
python3 "$s/sibling_series.py" msc check
python3 "$s/sibling_early.py" run
python3 "$s/sibling_sense.py" run
for kind in u32 early-u32 shared32
do
    python3 "$s/sibling_admit.py" run all "$kind" 1
    python3 "$s/sibling_admit.py" run all "$kind" 256
done
python3 "$s/sibling_device.py" run 8c99,6a20,2302,896c u32 1 probe
python3 "$s/sibling_timer.py"
python3 "$s/sibling_cache.py"
for kind in u32 early-u32 shared32
do
    for order in a b
    do
        python3 "$s/sibling_device.py" run all "$kind" 256 "$order"
    done
done
sh "$s/sibling_audit.sh"
```

The host-only `all` and `next` tests intentionally keep failed binding attempts. Only the combinations accepted in `sibling_admit.py` go to the Metal runner. The `run-9a6e-u32-256-a` folder records an earlier failed host assertion. Successful timing trials use the `clock-` prefix. The harness checks hashes of the saved build products. Keep the scan, host, archive and measurement sets together.

## Nested first-lane reads

[Results and assumptions](NESTED.md) · [Independent replay audit](rt/scripts/nested_verify.sh)

Run after [the Resolve panel](#resolve-panel) and its dependencies. All files below are inside the study. Keep the sibling interpreter, library archives and verified typed input layouts in place. Use the Metal toolchain on PATH as above. Rebuilding host executables may change hashes even for unchanged source. To verify a retained run, start with `sh rt/scripts/nested_verify.sh`. Build commands below target fresh outputs.

```sh
s=rt/scripts
python3 "$s/nested_cpu.py" build plain first shared unit shift plus tilt all lit-shift lit-plus lit-all lit-tilt
for groups in 1 256
do
    python3 "$s/nested_admit.py" run "$groups"
done
python3 "$s/nested_air.py" prepare host
python3 "$s/nested_device.py" run 1 check
for order in check a b
do
    python3 "$s/nested_device.py" run 256 "$order"
done
python3 "$s/nested_audit.py" audit
```

The manual panel includes an intentionally incorrect control. Only run it on the validated fixture. Do not install the libraries or use them in the runtime.

```sh
s=rt/scripts
python3 "$s/nested_guard.py" screen empty
python3 "$s/nested_guard.py" screen preheader
python3 "$s/nested_guard.py" screen
python3 "$s/nested_negative.py"
python3 "$s/nested_emit.py" build
python3 "$s/nested_emit.py" emit
air/scripts/py "$s/nested_series.py" direct
python3 "$s/nested_series.py" msc
python3 "$s/nested_series.py" calls archive native
python3 "$s/nested_panel.py" build
python3 "$s/nested_panel.py" run 1
python3 "$s/nested_panel.py" run 256
python3 "$s/nested_replay.py" build
for order in check a b
do
    python3 "$s/nested_replay.py" run "$order"
done
sh "$s/nested_verify.sh"
```

`rt/artifacts/nested` holds disposable compiler, runner and library products. `rt/raw/nested` holds all logs, gate decisions, models, executable hashes, timing intervals, native outputs and snapshots. The manual device folder names start with `device-`, compiler panels with `series-`. The latter always contain only correct variants. The grouping in `host-series-256.csv` includes the CPU-only negative control for each program.

## Additional word and branch controls

Use the existing [nested experiment](#nested-first-lane-reads) and its strict compiler archives. Extend the trace arrays for eight uints per cell in a separate host. New logs and fixtures go in `rt/raw/words` and host executables in `rt/artifacts/words`.

```sh
s=rt/scripts
python3 "$s/word_cases.py" build pilot
python3 "$s/word_check.py" run 1 all
python3 "$s/word_check.py" run 256 focus
for order in check a b
do
    python3 "$s/word_replay.py" run "$order"
done
python3 "$s/word_replay.py" summary
```

To recheck the saved files, skip the first command after defining `s` and replace `run` with `audit` for both scripts. This larger control only dispatches stock and the paired compiler change. The incorrect reference stays on the CPU.

Use the larger profiles to freeze the cost estimate before creating eight independent fixtures. The second check of `plan` reads and compares the saved predictions. The logged hash of this trial is `a6b192566f38053b47819e3c530374f4b85027d7023260ab6f26428b8c1dd7c8`.

```sh
s=rt/scripts/word_forecast.py
python3 "$s" plan
python3 "$s" cpu run 1
python3 "$s" cpu run 256
for order in check a b
do
    python3 "$s" run "$order"
done
python3 "$s" summary
```

To verify these files without using the GPU, replace `run` with `audit`. Each profile stores its input hash in `rt/raw/words/forecast/predictions.csv`. The two predicted times in that file are savings in µs at the test dispatch size.

The third order and independent clock audit use `python3 rt/scripts/word_repeat.py run` followed by `python3 rt/scripts/word_clock.py`. Preserve the original two runs for comparison even when device conditions change. For a full saved-data check of the additional word experiments use `sh rt/scripts/word_audit.sh`. This never starts Metal.

## Selector transfer and signed operands

[Results](MODIFIERS.md) · [Earlier corpus](#unary-fields) · [Saved-data audit](agx/scripts/exp_verify.sh)

Requires the unary attribution artifacts, the other compiler panels, Metal tools on PATH, and the prior strict probe and archive extractor. Work from `research/`. None of the game-derived libraries produced here is dispatched. The joint swaps are controls for the compiler. This sequence fits only on the earlier retained hashes and locks the predictor before scoring the independent panel.

```sh
s=agx/scripts
python3 "$s/exp_fit.py"
python3 "$s/exp_corpus.py"
python3 "$s/exp_score.py" offline run
python3 "$s/exp_score.py" runtime run
python3 "$s/exp_metrics.py"
python3 "$s/exp_one.py" run 1c4b fd46 ff6f 17af 5567 0452 cbf9 73ac 87bf 9f01
python3 "$s/exp_cfg.py"
python3 "$s/exp_group.py" run fd46
python3 "$s/exp_fanin.py" run
python3 "$s/exp_chunks.py" run tail prefix exp2 log2 r1-96 notr1-96 r29-29 notr29-29
python3 "$s/exp_sign.py" run
```

The following part only dispatches synthetic code. Freeze the complete predicted main hashes before testing the other and mixed kernels. Modified synthetic archives are used only if the entire main equals an independently compiled donor.

```sh
python3 "$s/sign_controls.py" run pilot
python3 "$s/sign_test.py" prepare pilot other mix
python3 "$s/sign_controls.py" run other mix
python3 "$s/sign_test.py" plan pilot other mix
python3 "$s/sign_test.py" run pilot other mix
sh "$s/exp_verify.sh"
```

For retained files use only the final shell command. Logs and tables under `agx/raw/elementary2` and `agx/raw/modifier` correspond to artifacts under identically named directories in `agx/artifacts`. Each hash folder has site rows, original and edited bodies, and individual or paired mappings where tested.

## Source modifier transfer

Requires the marker debug build, private LDS compiler tree, previous signed operand test and archive-panel executable. Use the Metal toolchain PATH above. The unmodified containers are read from the previous study. No game-derived variant is dispatched.

```sh
python3 msc/scripts/sign_trace.py pcs build emit
python3 msc/scripts/sign_trace.py msc
python3 msc/scripts/sign_score.py start ir g17s g17g runtime
# Local checks without recompiling or submitting work
python3 msc/scripts/sign_trace.py verify
python3 msc/scripts/sign_score.py audit ir g17s g17g runtime
```

Look in `msc/raw/signs` and `msc/artifacts/signs`. The two offline target names refer to compilation targets. Only one physical GPU was used.

## Gather volume stores

Requires the complete Gather programs, previous serial and stress outputs and Metal toolchain PATH. Use these checks with the retained local files.

```sh
python3 rt/scripts/gather_flow.py audit
python3 rt/scripts/column.py audit noop u1 u4 team reject noop-axis team-axis switch squad
python3 rt/scripts/column_suite.py audit
```

For a fresh local experiment after the preceding Gather work, build the hosts in dependency order. The suite reads `rt/scripts/column_cases.txt` and skips existing run directories. Each row gives tag, program prefix, fixture, trial count and build order. A new tag preserves the original run. One panel can be run using `python3 rt/scripts/column_replay.py run` followed by its row, then `audit` and its tag. The physical-layout, order and switch checks are included in the suite.

```sh
python3 rt/scripts/gather_flow.py run
python3 rt/scripts/column.py run noop u1 u4 team reject noop-axis team-axis switch squad
python3 rt/scripts/column_axes.py
python3 rt/scripts/column_command.py
python3 rt/scripts/column_toggle.py host
python3 rt/scripts/column_order.py host
python3 rt/scripts/column_suite.py run
```

Run outputs, native code, input lists, normalized and raw texture bytes are in `rt/artifacts/flow/<tag>`. Commands, clocks, digests and scores are in `rt/raw/flow/<tag>`. The different measurement hosts use different reset schedules. Compare within panels.

## MSL volume replay

First run the original list-order panels above. Reuse the Metal toolchain PATH.

```sh
python3 rt/scripts/store_records.py run
python3 rt/scripts/store_bench.py metal host
python3 rt/scripts/store_bench.py run pilot 0 0 72 8 lane-row lane-morton lane-col lane-block lane-random team-row lane-dense
python3 rt/scripts/store_bench.py run second 3 0 72 8 lane-dense team-row lane-random lane-block lane-col lane-morton lane-row
python3 rt/scripts/store_bench.py run layout 3 1 86 8 lane-row lane-row-axis lane-dense lane-dense-axis team-row team-row-axis lane-random lane-random-axis
python3 rt/scripts/store_bench.py run layout-rev 0 0 86 8 lane-random-axis lane-random team-row-axis team-row lane-dense-axis lane-dense lane-row-axis lane-row
metal-opt -S rt/artifacts/store/store.air -o rt/artifacts/store/store.ll
# Retained data only
python3 rt/scripts/store_records.py audit
python3 rt/scripts/store_bench.py audit pilot second layout layout-rev
```

The run arguments are tag, whole-program input profile, private texture flag, physical depth, number of trials and ordered schedule list. See `rt/raw/store` for timings and writer ownership and `rt/artifacts/store` for inputs, AIR, PSOs and physical readbacks.

## Two-pass Gather

Requires the original complete Gather fixtures, volume-store and MSL experiments above. Run from the research directory with the same Metal toolchain PATH. The retained checks do no device work.

```sh
python3 rt/scripts/defer_volume.py audit
python3 rt/scripts/defer_suite.py audit
python3 rt/scripts/depth_tail.py audit
python3 rt/scripts/depth_spans.py audit span1 span6
python3 rt/scripts/depth_suite.py audit
```

For a fresh local run, build the isolated hosts in order and use unique run tags. The case drivers skip directories already containing saved results. If interrupted, read the last run log and preserve the incomplete directory before retrying.

```sh
python3 rt/scripts/defer_volume.py build
python3 rt/scripts/defer_host.py
python3 rt/scripts/defer_suite.py run
python3 rt/scripts/depth_suite.py cpu
python3 rt/scripts/depth_tail.py build
python3 rt/scripts/depth_spans.py metal
python3 rt/scripts/depth_spans.py build span6 span1
python3 rt/scripts/span_time.py build span6
python3 rt/scripts/layer_build.py metal host
python3 rt/scripts/depth_suite.py run
```

[Initial cases](rt/scripts/defer_suite.py) and [depth cases](rt/scripts/depth_cases.txt) contain the exact argument lists. For one new depth panel pass a row with a fresh tag to `python3 rt/scripts/depth_replay.py run`, followed by `python3 rt/scripts/span_time.py run TAG` for a counter build. Each row identifies tag, program, depth profile, plan, private volume flag, order, independent grids per command, sample count and builds in rotation order. The plan suffix `t` adds timestamps and `layers` additionally selects alternative MSL writers. The data under `rt/{artifacts,raw}/defer` and `rt/{artifacts,raw}/depth` include headers and colors, native code for both stages, PSO hashes, clocks, layouts, final views, executable digests and invocation metadata.

### SSA count and overlap extensions to the interval tests

Run after building the interval hosts, the layer writers and `t-high`. Use the Metal toolchain PATH above for the first two build commands and Homebrew LLVM at `/opt/homebrew/opt/llvm/bin/opt`. The overlap run creates new directories and intentionally fails on reuse. Use audit on this machine.

```sh
python3 rt/scripts/queue_promote.py probe
python3 rt/scripts/queue_overlap.py build
python3 rt/scripts/queue_overlap.py run
python3 rt/scripts/queue_results.py run

python3 rt/scripts/queue_promote.py audit
python3 rt/scripts/queue_results.py audit
```

[Panel inputs](rt/scripts/queue_cases.txt) use the depth driver format. The last audit checks both capacities and the 14 performance panels in `rt/{raw,artifacts}/{queue,depth}`, including [paired ratios](rt/raw/queue/comparisons.csv). The compiler probes save stderr and intermediate bitcode disassemblies.

### Family-wide Gather screen

Run after the interval and SSA count experiments. `build` of family_air needs the Apple Metal toolchain on PATH. The host and reflection probe compile with Xcode. Use `audit` on the saved runs to avoid overwriting artifacts.

```sh
python3 rt/scripts/family_screen.py index
python3 rt/scripts/family_check.py index
python3 rt/scripts/family_air.py build
python3 rt/scripts/family_reflect.py build run
python3 rt/scripts/family_trial.py build run

for name in screen check air reflect trial
do
  python3 "rt/scripts/family_${name}.py" audit || exit 1
done
```

The [family report](FAMILY.md) describes all host-side preconditions. The [raw evidence](rt/raw/family/) and [working files](rt/artifacts/family/) include IR, metallibs, PSO reflection, archived native code, final images, scratch snapshots and timestamps. The strict PSO probe runs without dispatch.

### Full seven-program runs and typed checks

After [the screen](#family-wide-gather-screen) and the original [exp2 study](#gather-stress-and-exponentials), use the saved-data audit or a fresh run. The fresh run builds generated sources only inside ignored local directories. The two invalid mask fixtures are CPU-only.

```sh
sh rt/scripts/family_audit.sh
# On an empty set of experiment directories
python3 rt/scripts/family_model.py build
python3 rt/scripts/family_cpu.py build
python3 rt/scripts/family_controls.py run
python3 rt/scripts/family_device.py build
python3 rt/scripts/family_device.py run
python3 rt/scripts/family_exp.py build run
python3 rt/scripts/family_more.py measure
python3 rt/scripts/family_more.py run
python3 rt/scripts/family_typed.py build cpu
python3 rt/scripts/family_typed.py run
sh rt/scripts/family_audit.sh
```

The [control driver](rt/scripts/family_controls.py) verifies correct rejection of the 64-layer input before allowing the wider fixtures. The [device driver](rt/scripts/family_device.py) allows an optional prefix such as `87df` after `run` to restrict a device test. It checks the matching CPU access log before dispatch. All ten panels are required for the aggregate tables. Only `grid-...` timings belong to the full family comparison. The `probe-...` builds include extra instrumentation.

### Sparse Gather tests

Run after [the full family panels](#full-seven-program-runs-and-typed-checks). Keep the previous list permutations and the layer consumer. Use the Metal toolchain PATH for the compact writer. Prefix arguments encode program, light-mask value and private flag, plus the route for the compact runs.

```sh
python3 rt/scripts/sparse_grid.py build
python3 rt/scripts/sparse_grid.py run 776d-0-0 87df-1-1 84ea-0-1
python3 rt/scripts/sparse_tiles.py build
python3 rt/scripts/sparse_dispatch.py build
python3 rt/scripts/sparse_dispatch.py run 776d-0-0-msc 87df-1-1-direct 84ea-0-1-msc
sh rt/scripts/sparse_audit.sh
```

The last command rechecks the stored runs. See [sparse results](SPARSE.md) and [aggregate tables](rt/raw/family/sparse/). Each row has an identically named folder in `rt/{raw,artifacts}/family`.

### Ordering prepass and fixed-membership controls

After [sparse checks](#sparse-gather-tests), use the Metal PATH for `build`. Arguments select hash prefix, mask (0 or 1), private volume flag and main route. [Details](SPARSE.md#reorder-the-input-while-keeping-the-original-shader).

```sh
python3 rt/scripts/list_order.py build
python3 rt/scripts/list_order.py run 776d-0-0-msc 87df-1-1-direct 84ea-0-1-msc
python3 rt/scripts/list_targets.py build
python3 rt/scripts/list_targets.py run 776d-0-0-msc 87df-1-1-direct 84ea-0-1-msc
sh rt/scripts/list_audit.sh
```

The audit uses saved clocks, lists, expected order and surface digests. In the target tables `ymajor` sorts by row, with x varying fastest. `xmajor` sorts by column. The `ready` control receives preordered keys before timing. For prepasses the first counter interval covers ordering and the second covers Gather. For split runs the two stages are producer and writer. All comparisons use enclosing GPU command durations.

## Classification and indirect Gather

After replaying these jobs and the [placement experiment](PLACEMENT.md), use `bash rt/scripts/indirect_audit.sh` to check the [placement transfer](INDIRECT-PLACEMENT.md). For a fresh directory append `run`. Keep each compiler's manifest with the queue results because the existing bank labels are logical positions.

See [CLASSIFICATION.md](CLASSIFICATION.md). Use the same local compiler-next container directory and 531-frame profile as the [RT graphs](#full-rt-graphs-and-binding-tests). Complete the [family](#full-seven-program-runs-and-typed-checks), [sparse and layout](#ordering-prepass-and-fixed-membership-controls) runs first. Keep `direct/artifacts/rt/compiler`, `direct/artifacts/cargo/debug/hot`, `rt/artifacts/family/reflect` and the Metal toolchain PATH. Python 3 with Z3 bindings and the `z3` executable are installed here. Use `air/scripts/py` for the separate typed-LLVM environment. Commands use `research/` as the working directory.

```sh
# With the existing evidence, audit offline without recompiling or dispatching.
sh rt/scripts/class_audit.sh

# On a fresh local experiment tree after the prerequisites
python3 rt/scripts/class_graph.py run
python3 rt/scripts/class_atomic.py build run
python3 rt/scripts/compute_census.py run
python3 rt/scripts/compute_more.py build run
python3 rt/scripts/store_candidates.py run
python3 rt/scripts/class_compile.py emit
air/scripts/py rt/scripts/class_compile.py air
python3 rt/scripts/class_compile.py convert run
python3 rt/scripts/class_holdout.py build reflect
python3 rt/scripts/class_relation.py run
python3 rt/scripts/class_witness.py run
python3 rt/scripts/class_model.py build run
python3 rt/scripts/class_device.py build
python3 rt/scripts/class_device.py run
python3 rt/scripts/class_link.py build
python3 rt/scripts/class_link.py run
python3 rt/scripts/class_indirect.py build
python3 rt/scripts/class_indirect.py run
```

`run 0` on the two link drivers selects the full class-18 job. Extend the job list with another checked fixture and class before generating a new case. Reruns reuse existing tagged directories and verify retained hashes. Use a new tag for a changed harness. Keep the first failed graph records. The second adapter works in a different compiler directory.

[Graph inventory and hashes](rt/raw/classification/graphs-all.csv), [proof files](rt/raw/classification/relation-full/), [producer timing](rt/raw/classification/producer/device.csv), [paired list](rt/raw/classification/link/results.csv) and [fresh indirect timing](rt/raw/classification/indirect/results.csv) are local. The generated headers, Metal libraries and binary outputs are in `rt/artifacts/classification/`. The paired and indirect drivers reuse `rt/{artifacts,raw}/family/{link,indirect}-*`. Each meta.json records the exact executable, environment additions, shape and comparison order. `stream.bin` stores one full active prefix per row of times.csv in dispatch order.

The matched dispatch controls use `python3 rt/scripts/class_dispatch.py build` followed by `python3 rt/scripts/class_dispatch.py run`. They use the same eight cases for each of six dispatch configurations.

### Multiple active classes

```sh
# Complete the single-class prerequisites above, including link job 0.
python3 rt/scripts/many_model.py build run
python3 rt/scripts/many_rank.py build
python3 rt/scripts/many_rank.py run
python3 rt/scripts/many_device.py build
python3 rt/scripts/many_device.py run
python3 rt/scripts/many_queue.py build
python3 rt/scripts/many_queue.py run
# Offline review only
for s in model rank device queue; do python3 rt/scripts/many_$s.py audit || break; done
```

`many_device.py run mixed` and `many_queue.py run mixed` select one near-equal interleaved case. The [multi-class summary](CLASSIFICATION.md#one-classifier-and-seven-consumers) links both tables. Results live in `rt/{raw,artifacts}/classification/many/` with the queued variant in `burst/`. Score each run against the existing checks on the large consumer layout, payload, counter padding, unused list capacity, classifier key sets, original sampler contracts, prior full-grid references, protected memory and original main hashes. All shader records and generated code remain local.

## Guarded MatMul

After the scoped replay build, LDS aligned variants, direct GEMM and SSA-AIR panels. [Detailed comparison](GUARDED.md). Build and measure in fresh output directories. Use the final two commands alone to recheck saved measurements. See `replay/raw/guarded/*/{manifest,native}.json` for input and archive digests, or `replay/artifacts/pr59` for the disposable runner and archive objects.

```sh
python3 replay/scripts/guarded.py build pilot forward back miss
python3 replay/scripts/guarded_edge.py run
python3 replay/scripts/guarded.py check-pilot check-forward check-back check-miss
python3 replay/scripts/guarded_edge.py audit
```

Upstream refresh from the public API at 11:11 UTC, 15 December 2026. [First](replay/raw/pr-refresh.tsv) and [second](replay/raw/pr-refresh-2.tsv) 100-item pages ordered by update. [Replay heads](replay/raw/replay-fork.tsv), [main path](replay/raw/replay-head.tsv) and [pinned PR 59 blobs](replay/raw/pr59-tree.tsv). Re-query for updates without replacing these snapshots.

```sh
gh api --paginate 'repos/sahib453/WinMac/pulls?state=all&sort=updated&direction=desc&per_page=100' --jq '.[]|[.number,.title,.head.sha,.merged_at,.updated_at,.user.login,.state,.base.sha,.head.ref]|@tsv'
gh api 'repos/babyjiang7/WinMac/contents/tools/metal/frame-replay?ref=9d483d581afb3e33d78bb3784a300280ba2adb50' --jq '.[]|[.name,.sha]|@tsv'
```

## Native image stores

Start with the feasibility copy, retained RT pairs, LDS and widening panels and the Metal compiler directory on PATH. Generated MSL, library archives, Mach-O, mains, donor outputs and cross-target objects are in `agx/artifacts/image`. CSV evidence is in `agx/raw/image`. [Method](IMAGE.md). Run from this directory. Use `audit` in place of `run` to recheck saved data. The original pilot and permutation training panels precede the held-out and pressure tests. Their CSV columns `candidates` and `strict` use the original loose and public gates. The revised comparison is `cross-programs.csv`.

```sh
python3 agx/scripts/image_scan.py
python3 agx/scripts/image.py build
for script in image image_fields image_swap image_hold image_pressure image_index image_uniform image_layout image_mips image_cross
do
    python3 "agx/scripts/$script.py" run || break
done
python3 agx/scripts/program_pairs.py
python3 agx/scripts/image_view.py agx/artifacts/image/3ft4-w-0123-0123-xyz-1.bin
```

For the high-selector extension, using the same runner and the 32-class Gather and original Resolve libraries. The numbered prototypes retain the unsuccessful scheduling attempts. Use `audit` to review saved runs, with `image_winmac.py` only reading existing libraries and saving its static CSV scan.

```sh
for script in image_many image_heap image_balance image_reverse image_select image_bits image_more
do
    python3 "agx/scripts/$script.py" run || break
done
python3 agx/scripts/image_winmac.py
```

## Gather loop metadata

Use the retained [full programs](#gather-volume-stores) and [family runs](#family-wide-gather-screen). Run from `research/`, with the earlier Metal PATH setup for builds. Audit uses existing data and preserves the binaries.

```sh
for task in volume volume_panels volume_family volume_depth volume_native
do
    python3 "air/scripts/$task.py" audit
done
```

For new results start from the prior fixtures in a separate output tree. Run `python3 air/scripts/volume.py host build run`. Use `build` then `run` on each of `volume_panels.py`, `volume_family.py` and `volume_depth.py`. Finally run `python3 air/scripts/volume_native.py run`. Runs reuse saved commands if present. New AIR files are under `rt/artifacts/flow/*-vol*` and study copies under `air/artifacts/volume`, with [per-command data and diagnostics](air/raw/volume/). [Interpretation](VOLUME-LOOP.md).

## DXIL loop controls

[Findings and interpretation](DXIL-LOOPS.md). Run `sh msc/scripts/loop_audit.sh` with the retained files. This checks all ten stages without GPU dispatch. The prior [Gather metadata](#gather-loop-metadata), [private SSA emitter](SSA-MASK.md), [threadgroup study](#threadgroup-addresses), [shape files](#matrix-dimensions-and-heap-controls), scoped PR71 replay and original converter must exist. Use original input paths for manifests. For regeneration, use a fresh study output location after preparing those prerequisites. The scripts preserve completed runs by name.

```sh
export DXC_LIB="$HOME/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libdxcompiler.dylib"
python3 msc/scripts/loop_dxil.py build
python3 msc/scripts/loop_dxil.py emit
python3 msc/scripts/loop_check.py dump
python3 msc/scripts/loop_check.py convert
xcrun clang++ -std=c++17 -I "$HOME/WinMac/reports/compiler-next" -arch x86_64 -O2 msc/src/loop_validate.cpp -o msc/artifacts/loop/check
msc/artifacts/loop/check msc/artifacts/loop/*.dxil > msc/raw/loop/validator.csv 2> msc/raw/loop/validator.log
python3 msc/scripts/loop_validator.py run
python3 msc/scripts/loop_device.py run
python3 msc/scripts/loop_tile.py build
python3 msc/scripts/loop_tile.py run
msc/artifacts/loop/check msc/artifacts/loop-matrix/h*.dxil > msc/raw/loop-matrix/validator.csv 2> msc/raw/loop-matrix/validator.log
msc/artifacts/dump msc/artifacts/loop-matrix/h0-*.dxil
python3 msc/scripts/loop_matrix.py convert
python3 msc/scripts/loop_matrix.py build
python3 msc/scripts/loop_census.py run
python3 msc/scripts/loop_modules.py run
python3 msc/scripts/loop_replay.py run
python3 msc/scripts/loop_shapes.py run
sh msc/scripts/loop_audit.sh
```

The matrix build needs the earlier Metal toolchain PATH. The negative validator control is isolated under `msc/artifacts/loop/negative`. Never pass that control to Metal. [Gather data](msc/raw/loop/) · [Matrix data](msc/raw/loop-matrix/) · [Per-fixture reports](replay/raw/loop-matrix/).

## Offline native cohort and strict hits

Run from `research/`. The retained outputs need only `sh agx/scripts/nt_audit.sh` for checks. See [scope and results](OFFLINE-ARCHIVES.md). A clean rebuild requires the native corpus and cross-target tests, the 131 RT libraries and archive extractions, direct RT set, RTCV controls, deep 9a6e fixtures and timer, plus the original study extractor. These scripts keep existing results. Use a fresh local output tree for new trials.

```bash
for bin in /var/run/com.apple.security.cryptexd/mnt/com.apple.MobileAsset.MetalToolchain-*/Metal.xctoolchain/usr/bin; do
    if test -x "$bin/metal-nt"; then export PATH="$bin:$PATH"; break; fi
done
j=agx/scripts
python3 "$j/cohort.py"
for p in nt_align nt_direct nt_exceptions nt_flags nt_platform; do
    python3 "$j/$p.py" run
done
# Only if missing, prepare the earlier device control without the shape requirement.
if ! test -f agx/artifacts/9a6e-unfixed.metallib.archive; then
    cp rt/artifacts/9a6e????????????.metallib agx/artifacts/9a6e-unfixed.metallib
    NO_SHAPE=1 rt/artifacts/archive agx/artifacts/9a6e-unfixed.metallib
    agx/scripts/extract agx/artifacts/9a6e-unfixed.metallib.archive
fi
for p in tt_prepare tt_device tt_identity tt_cache tt_lifetime tt_shapes tt_size; do
    python3 "$j/$p.py" build
    python3 "$j/$p.py" run
done
python3 "$j/tt_isolate.py" run
python3 "$j/tt_size.py" build xy
python3 "$j/tt_size.py" run xy
sh "$j/nt_audit.sh"
```

`tt_prepare.py` uses `metal-tt` for packaging, `metal-source` for exporting, `metal-nt` for thin files, and `agx/src/tt_hit.mm` to test strict lookup. Only the `run` steps in the TT group need Metal execution. The native body substitutions are exclusively synthetic. Keep the paired Resolve measurements separate from the fresh-process checks. Local files include absolute paths to the original libraries.

## Private storage and load order

[Pressure results](PRESSURE.md) · [Audit log](agx/raw/meta/audit.log). Existing data can be checked without new compilation or GPU work with `sh agx/scripts/meta_audit.sh`. Fresh runs need the AGX feasibility copy, corpus, operands, both RT cohorts, earlier local replay variants, and installed Apple compiler directory on PATH. All native substitutions here are on synthetic controls. Run from `research/` on the same compiler and device. The frozen patterns, prediction digests and failure checks deliberately stop on drift.

```bash
j=agx/scripts
python3 "$j/meta.py" build
for group in arrays-small pressure-small arrays pressure; do python3 "$j/meta_trials.py" run "$group"; done
python3 "$j/meta_validation.py" predict
python3 "$j/meta_validation.py" run
for group in sample powers; do python3 "$j/private.py" run "$group"; done
python3 "$j/private_fields.py" predict
python3 "$j/private.py" run test
python3 "$j/private_swap.py" run
for group in pilot round; do python3 "$j/spills.py" run "$group"; done
python3 "$j/reuse.py" run pilot
for group in pilot more; do python3 "$j/keep.py" run "$group"; done
for group in controls originals retained; do python3 "$j/spill_view.py" "$group" run; done

# First timing design kept for its overlapping-encoder counterexample.
python3 "$j/meta_clock.py" build
python3 "$j/meta_clock.py" compile normal
python3 "$j/meta_clock.py" run normal 512
python3 "$j/meta_ordered.py" build
for group in normal pure free narrow; do
    python3 "$j/meta_pure.py" compile "$group"
    python3 "$j/meta_pure.py" run "$group" 512
done
python3 "$j/meta_pure.py" profile run
python3 "$j/meta_check.py" run
sh "$j/meta_audit.sh"
```

`meta.py` derives an isolated probe from the feasibility host. The timing scripts reuse `rt/src/whole_time.inc`. The first retained scan pins the artifact list in `agx/raw/meta/cohort.txt`. Add new comparisons in separate manifests. Read `fields(path)` on paired `.obj` and `.bin` files. The order is `f0 f1 f3 f14 f28 f31 f41 side2`. Use `spill_view.scan(body)` for conservative candidate tuples of offset, direction, slot, tested context and last-use flag. No runtime patches.

## Resolve coefficients

[Interpretation and caveats](SELECTORS.md). Reuse the [isolated loop](SLICE.md), its host executable, the retained 131-program corpus and the replay sidecars. Run from `research/` in Bash. The audit regenerates compiler outputs in memory, rebuilds only the instrumented CPU helper, and compares retained files.

```bash
bins=(/var/run/com.apple.security.cryptexd/mnt/com.apple.MobileAsset.MetalToolchain-*/Metal.xctoolchain/usr/bin)
export PATH="${bins[0]}:$PATH"
python3 msc/scripts/memory_ir.py audit
python3 msc/scripts/live_ir.py audit pilot
python3 msc/scripts/live_ir.py audit all
bash air/scripts/rows_audit.sh
```

In a new local run first use `run` in place of `audit` on the three MSC commands in order. Then use the following commands. The GPU harness refuses existing label directories. Prior results have these names. Preserve them and use a separate research copy with fresh `air/raw/rows` and `air/artifacts/rows` for regeneration.

```bash
python3 air/scripts/rows_model.py run
python3 air/scripts/rows_build.py run
python3 air/scripts/rows_run.py probe 16
python3 air/scripts/rows_run.py sweep 4 16 64
python3 air/scripts/rows_check.py run
python3 air/scripts/rows_tail.py build run
python3 air/scripts/rows_tail.py gpu edge single all8 r9 r64
python3 air/scripts/rows_hist.py run
python3 air/scripts/rows_windows.py build run
python3 air/scripts/rows_windows.py gpu single all8 r9 r64
python3 air/scripts/rows_hold.py gpu
bash air/scripts/rows_audit.sh
```

The raw subdirectories have input tables, masks, CPU and GPU outputs, per-trial times, hashes and archive objects. Files ending in `-counts.csv` include the bypassed zero-count decisions. Earlier `-hist.csv` files count at the second branch and can be ignored. The probe includes intentionally wrong libraries. Keep every generated input, library and native artifact local.

## Intact coefficient loops

[Results](COEFFICIENTS.md) · [Audit](rt/scripts/coeff_audit.sh). Reuse the 131-program corpus, [typed Resolve setup](#typed-resolve-and-heterogeneous-masks), [nested selection study](#nested-first-lane-reads) and Apple PATH above. Audit the retained state with `bash rt/scripts/coeff_audit.sh`. The old checkers refresh derived CSV files. CPU executables are pinned by digest. No game access or GPU needed for the audit.

In a fresh copy with empty `rt/{artifacts,raw}/coeff` directories, after the earlier studies, use these commands. The CPU runs with alternate ownership are part of device admission. For the one-group equality experiment the negative `long` host case is logged and deliberately omitted downstream.

```bash
s=rt/scripts
python3 "$s/coeff_scan.py" run
python3 "$s/coeff_screen.py" run
python3 "$s/coeff_screen.py" run eq
python3 "$s/coeff_tests.py" run
python3 "$s/coeff_cases.py" run
for n in 1 256; do python3 "$s/coeff_fixture.py" run "$n"; done
python3 "$s/coeff_compile.py" run
python3 "$s/coeff_device.py" gpu eight mixed
python3 "$s/coeff_time.py" build
python3 "$s/coeff_time.py" gpu
python3 "$s/coeff_join.py" build run
python3 "$s/coeff_join.py" check gpu
python3 "$s/coeff_join.py" gpu
python3 "$s/coeff_results.py" run
python3 "$s/coeff_early.py" run 1
for n in 1 256; do python3 "$s/coeff_both.py" run "$n"; done
python3 "$s/coeff_two_sites.py" build run
for n in 1 256; do python3 "$s/coeff_two_sites.py" gpu "$n"; done
python3 "$s/coeff_rollup.py" run
bash "$s/coeff_audit.sh"
```

The archive-reload checks require the pilots first. For additional experiments use fresh labels. `paired.csv` is ordered by measurement group and direction. `vs_parent` for a local schedule is its marginal percentage against local ownership alone. For the simultaneous study `early/combined.csv` has a `vs_owner` column with the corresponding comparison. All original snapshots, manifests, raw ticks and hashes remain in the run directories.

## WinMac coefficient specialization

[Report](PREFIX.md). Run from `research/` after the nested compiler and the complete coefficient study above, including its dual-site host snapshots. Use the Metal toolchain on PATH. The `msc` commands, archive capture and `gpu` operations need normal Metal access. Audit requires only the saved files and refreshes derived results tables. Generated compiler copy, IR, archives and raw data are private in `msc/{artifacts,raw}/coeff`. Keep prior timing directories together. The device scripts intentionally reuse completed results. To repeat timing with a new label, use a separate private run directory for the whole corresponding panel starting at the one-group pilot.

```sh
j=msc/scripts
python3 "$j/prefix_build.py" build checks
python3 "$j/prefix_build.py" run off scan checks eq uge all
python3 "$j/prefix_proof.py"
air/scripts/py "$j/prefix_routes.py" direct
python3 "$j/prefix_routes.py" msc
python3 "$j/prefix_host.py" build
for n in 1 256; do python3 "$j/prefix_host.py" run "$n"; done
for n in 1 256; do python3 "$j/prefix_gpu.py" gpu "$n"; done
python3 "$j/prefix_results.py" run
python3 "$j/prefix_panel.py" run prove
air/scripts/py "$j/prefix_panel.py" direct
python3 "$j/prefix_panel.py" msc archive
python3 "$j/prefix_delta.py" run
python3 "$j/prefix_controls.py" run checks
python3 "$j/prefix_controls.py" run profile
air/scripts/py "$j/prefix_controls.py" run direct
python3 "$j/prefix_controls.py" run msc
for n in 1 256; do python3 "$j/prefix_controls.py" run host "$n"; done
for n in 1 256; do python3 "$j/prefix_placement.py" gpu "$n"; done
python3 "$j/prefix_placement.py" run results
python3 "$j/prefix_adjacent.py" gpu
bash "$j/prefix_audit.sh"
```

The optional `build first` installs an earlier read-only diagnostic in place of the real pass. Rebuild with `build checks` before following the sequence. The Python drivers enable the stable and disjoint resource mode only for the study. Treat any new resource layout as unverified. Evaluate host-side accesses, results and resource compatibility before device work.

## Coefficient transfer

[Additional programs](PREFIX-PANEL.md). First complete the WinMac specialization and earlier sibling and nested host setup. From `research/`, these commands use the private outputs in `msc/{artifacts,raw}/coeff/transfer`. One-group probes that exit early are expected in the first command. Preserve them. The next command splits instrumentation per mask site and checks every prior success.

```bash
j=msc/scripts
probe=(lit-uneven early-uneven late-uneven)
timed=("${probe[@]}" lit-off lit-two lit-eight)
small=("${timed[@]}" lit-uniform lit-once lit-nine lit-other)
python3 "$j/prefix_transfer.py" run build "${probe[@]}"
python3 "$j/prefix_observe.py" run build "${probe[@]}"
python3 "$j/prefix_admit.py" run 1 "${small[@]}"
python3 "$j/prefix_admit.py" run 256 "${timed[@]}"
python3 "$j/prefix_device.py" run check "${small[@]}"
python3 "$j/prefix_device.py" run time "${timed[@]}"
python3 "$j/prefix_effects.py" run "${timed[@]}"
python3 "$j/prefix_adjust.py" run
python3 "$j/prefix_phi.py" run build measure
bash "$j/prefix_transfer_audit.sh"
```

The two commands using `prefix_device.py` need normal device access. The audit checks all saved host manifests and visits, archived pipeline digests, individual sample rows and final arrays. It refreshes the earlier replay checker’s derived tables. The first instrumented trace of the output phi incorrectly matched an unregistered edge at value ID zero. See `transfer/outgoing.log` for that failure and `transfer/outgoing-edges.log` for the corrected batch.

## Internal Resolve values

[Study](EXIT-VALUES.md) after the coefficient transfer. From `research/`, the last command alone checks saved files and refreshes derived CSVs. Use the matching Metal toolchain on PATH. Device, MSC and archive commands require device access. The `probes` command constructs both versions of the address tracer, records the empty texture result and checks the three expected host failures. It never submits those failures.

```bash
j=msc/scripts
python3 "$j/prefix_middle.py" run census positive
python3 "$j/prefix_checks.py" run probes
python3 "$j/prefix_domain.py" run special-0 index-0 match-0 special-7 index-7 match-7 scale-0 scale-7
python3 "$j/prefix_paths.py" run host
python3 "$j/prefix_paths.py" run gpu
python3 "$j/prefix_checks.py" run words
python3 "$j/prefix_watch.py" run
for p in word fold; do
    python3 "$j/prefix_wemit.py" run emit "$p"
    python3 "$j/prefix_wcpu.py" run "$p"
    air/scripts/py "$j/prefix_wemit.py" run direct "$p"
    python3 "$j/prefix_wemit.py" run msc "$p"
    python3 "$j/prefix_wemit.py" run archive "$p"
    python3 "$j/prefix_wdevice.py" run "$p"
    python3 "$j/prefix_wverify.py" run "$p"
done
python3 "$j/prefix_sequence.py" run build
python3 "$j/prefix_sequence.py" run emit
python3 "$j/prefix_ordinals.py" run
air/scripts/py "$j/prefix_sequence.py" run direct
python3 "$j/prefix_sequence.py" run msc
python3 "$j/prefix_sequence.py" run archive
python3 "$j/prefix_odevice.py" run
bash "$j/prefix_exit_audit.sh"
```

The generated compilers live under `msc/artifacts/coeff/transfer`. Keep `msc/raw/coeff/transfer` with them. Per-program files record the exact arguments, slot tables, resources and library hashes. A new workload needs its own validated store and proof that group replication preserves the event history.

## Narrow private storage

[Results](SUBWORD.md) · [Audit](agx/raw/meta/subword/audit.log). Start after [private storage](#private-storage-and-load-order). Run `bash agx/scripts/subword_audit.sh` from `research/` with Apple Metal tools on PATH for local verification. Point the same script at `run` as its single argument for a fresh series on the original compiler and hardware. The script lists every command in dependency order. It intentionally protects earlier forecast files from replacement. Use a separate copy for new forecasts. It reuses the existing host for all 64-lane checks. The calibration and reserved indices are in [subword.py](agx/scripts/subword.py), reserved lengths and source variants in [subword_hold.py](agx/scripts/subword_hold.py).

Per-kernel `.metal`, `.bin`, `.archive`, `.obj` and AIR are in `agx/artifacts/meta/`. The corresponding `.log`, `.out` and manifests are in `agx/raw/meta/`. Forecasts, donor positions, failures, summary tables and logs are in `agx/raw/meta/subword/`. Only controlled synthetic shader bodies receive substitutions. Scans of the retained set read existing local data.

## Upper-half AIR

[Report](UPPER.md) · [Synthetic audit](air/raw/upper/audit.log) · [Intact audit](air/raw/upper/intact-audit.log). From `research/` use the Apple compiler PATH. Run the last two commands for verification of the saved study. A new series starts after the [narrow controls](#narrow-private-storage), original replay tool, RT series, coefficient transfer and earlier whole Gather fixtures. It uses the existing `archive-panel`, ordered timing sources and six/eight-sampler typed replay hosts. The library driver reads parent runtime archives through the original AGX scripts. Asset paths stay inside ignored `air/{artifacts,raw}/upper` and the synthetic `agx/{artifacts,raw}/meta`.

```bash
j=air/scripts
sizes=(32 64 96 124 128 144 192 224 248 256 320 416 512)
python3 "$j/upper_parents.py" run
python3 "$j/upper_air.py" run "${sizes[@]}"
python3 "$j/upper_device.py" run "${sizes[@]}"
python3 "$j/upper_time.py" run 512 320
python3 "$j/upper_large.py" run 2048 vol,plain,free 320
python3 "$j/upper_large.py" run 2048 vol,plain,free 32 512 64 416 96 256 124 248 128 224 144 192
python3 "$j/upper_large.py" run 1536 free,plain 248 96 128 192 416 64 320 224 144 124 512 256 32
python3 "$j/upper_results.py" run
python3 "$j/upper_census.py" run
python3 "$j/upper_transfer.py" run
python3 "$j/upper_native.py" run
python3 "$j/upper_hair.py" run sole-0 sole-1 all-0 all-1
python3 "$j/upper_resolve.py" run all
python3 "$j/upper_gather.py" run 3 2 4 5
python3 "$j/upper_reached.py" run
python3 "$j/upper_pair.py" run all
python3 "$j/upper_rollup.py" run
bash "$j/upper_audit.sh"
bash "$j/upper_intact_audit.sh"
```

For focused checks, pass `pilot` and `rest` in sequence in place of `all` in the Resolve and duplicate scripts. The per-run arguments and binary digests live beside the raw measurements. Preserve both the original one-section writer failure in `build.log` and the rejected direct control in `intact-build.log`. They explain why the commands invoke different writers.

## Loop reduction panel

Run from `research/` with the saved [prefix families](PREFIX-PANEL.md), [typed controls](ATTRIBUTES.md) and sibling replay hosts. `bash air/scripts/loop_study.sh audit` checks existing results, including the row observer and CPU walks. The same command with `run` on a fresh loop output tree builds and executes in dependency order. It needs Xcode Metal tools, the local converter, offline Cargo sources and an available GPU. Keep the existing saved panel for auditing. Pass `run` only in a separate empty copy of the loop output directories with upstream artifacts in place. The script gives individual commands for restarts. See [loop reduction](LOOP-PANEL.md), `air/artifacts/loop/` and `air/raw/loop/audit.log`.

After the loop panel, `bash air/scripts/row_study.sh audit` reassembles and verifies the [count-placement experiments](LOOP-PANEL.md#does-moving-the-count-help) without issuing GPU work. Use `run` only on fresh `row` subdirectories of the loop outputs. The script runs the probes and intact timings sequentially. Records include `air/raw/loop/row/{plans-native,anchors,forward,diffs}.csv` and individual logs under `intact-compare`.

## Descriptor and root placement

Run `bash air/scripts/place_audit.sh` to verify [the intact and two-pass trials](PLACEMENT.md#reproduce).

## Read-only placement

Follow the uniform buffer experiment below, then run `bash agx/scripts/bank_audit.sh` to audit the [timings and layouts](BANK.md#reproduce).

## Uniform buffer reads

From `research/`, run `bash agx/scripts/mem_audit.sh audit` for the saved [uniform program and binding study](UNIFORM.md). On a fresh pair of `agx/artifacts/memory` and `agx/raw/memory` directories, `bash agx/scripts/mem_audit.sh run` builds and executes the probes then verifies all substitutions in order. It reuses the study extractor, `agx/artifacts/probe.m` and the retained original and cross-target RT artifacts. See `agx/raw/memory/audit.log` and the script for individual steps. Inspect symbols with `nm -nm agx/artifacts/memory/ds1-0-397.obj`. The initial GPU results can be audited without the network.

## Indexed device reads

Run `bash agx/scripts/lane_audit.sh` from `research/` for the saved [selector and grouping tests](DEVICE-READS.md). The script needs the retained feasibility host, the pinned G17g decoder under `agx/artifacts/tools/m5-agx-decoder`, and the uniform panel above. On fresh outputs use `bash agx/scripts/lane_audit.sh run`. The plan step requires that its held-out shaders have never been generated there. For partial recovery use the individual script commands in order with `audit` on completed steps. The `lane_depend` host requires its two bounded permutation data files. Use only the provided harness for those kernels.

Inspect a two-read case with `python3 agx/scripts/device_window.py agx/artifacts/memory/pack-0-vxyz-y.bin`. Compare [the public field outputs](agx/raw/memory/grid-g17g.csv) and [saved audit](agx/raw/memory/grid-audit.log).

## Resolve read localization

After the [row placement experiments](LOOP-PANEL.md), run `bash air/scripts/mark_audit.sh` to check the retained [read localization](ROW-MAP.md). Append `run` only for fresh output directories in `air/{raw,artifacts}/loop/mark`. Build the markers in order and keep the manifests with their matching libraries. The marker PSOs deliberately change addresses and outputs and are confined to offline tests. Only the hint panel uses the original semantics. The [ordered audit log](air/raw/loop/mark/audit.log) includes both the discarded reference check and corrected results.

After that audit and the completed 20-program loop panel, run `bash air/scripts/expand_audit.sh` to check the [family comparison](ROW-MAP.md#transfer-to-20-resolve-programs). Append `run` to create fresh outputs under `air/{raw,artifacts}/loop/expand`. The two retained stock 8c99 controls are reused. The [device runner](air/scripts/expand_device.py) reads the CPU reference from the earlier panel before each replay.
### Sparse buffers and immutable table loads

From `research/` after the memory, bank and expansion studies, use `bash agx/scripts/base_audit.sh` and `bash air/scripts/table_audit.sh` in sequence. Append `run` to each command on a fresh tree with device access. The first command records predictions before emitting the held-out libraries. [Resource layout](RESOURCE-BASE.md) · [Table timings](INVARIANT.md).

## Full compute census and unannotated EarlyCSE

`bash air/scripts/corpus_audit.sh` checks the complete [matched study](CORPUS.md), including 770 input manifests, 197 strict comparisons, controls and 720 Resolve results. See [prerequisites](CORPUS.md#reproduce) before using `run`. The small saved-evidence joins are `python3 air/scripts/corpus_review.py audit` and `python3 air/scripts/corpus_transfer.py audit`.

## Library selection, sampler relocations and linked values

From `research/`, run `bash agx/scripts/library_audit.sh audit`. This checks the [retained evidence](agx/raw/library/full-audit.log) without replay or a new capture. For partial checks append group names in the order below. The `samples` group also verifies the selection tables. On a clean local tree with device access use `run` after the [feasibility controls and TT suite](#offline-native-cohort-and-strict-hits) and the [770-library reconstruction](CORPUS.md#reproduce). Requires the same pinned AGX decoder, `agx/artifacts/probe`, `msc/artifacts/archive-panel` and Metal toolchain. Keep `MTL_CAPTURE_ENABLED` confined to the trace script.

```bash
bash agx/scripts/library_audit.sh audit selection samples
bash agx/scripts/library_audit.sh audit census atomic literal relocation
bash agx/scripts/library_audit.sh audit identifiers traces
```

[Driver](agx/scripts/library_audit.sh) · [Selection](LIBRARY.md) · [Samplers](SAMPLERS.md) · [Linked values](POSTLINK.md) · [Raw](agx/raw/library/) · [Local objects](agx/artifacts/library/). The commands record per-process arguments, output digests, source and archive hashes. The census includes compile-only game-derived controls and never dispatches those inputs. Keep the entire output tree local.

## Lighting sampler bindings

From `research/` use `bash air/scripts/slot_audit.sh`. See [inputs and methods](SLOTS.md#reproduce) before using `run` on a clean device tree. This reuses the original PR71 runner and previous lighting auditor in a private copy.

## Direct texture and sampler selectors

From `research/` use `bash agx/scripts/selector_audit.sh`. [Methods and prerequisites](SELECTOR.md#reproduce) · [Driver](agx/scripts/selector_audit.sh) · [Last audit](agx/raw/selector/audit.log). Append `run` only for a fresh build or to resume after a checkpoint.

From the same tree run `bash direct/scripts/light_slots_audit.sh` for the [graph-derived controls](LIGHT-AIR.md#direct-sampler-arguments). The nine binding permutations are compile-only.
