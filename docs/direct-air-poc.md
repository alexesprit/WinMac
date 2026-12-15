# Direct AIR in-game proof of concept

See [the A/B/C/D compiler experiment](direct-air-compiler-experiment.md) for the stock and optimized launcher commands.

The experimental build is in the `direct-air-poc` worktree. Its runnable Windows executable and Wine Metal bridge are under `target/`. Experiment artifacts, caches, and logs are under `/private/tmp/winmac-direct-air.ilAAv8` and `/private/tmp/winmac-air-refresh.qv0kK8`. The launcher uses the installed WinMac configuration, play prefix, and data directory in place. The refreshed build is ready for a manual Direct AIR gameplay test.

## Manual runs

Run these commands from the worktree. Set `WINMAC_GAME_EXE` to the absolute macOS path to your executable.

```sh
work=/private/tmp/winmac-direct-air.ilAAv8

# Capture a fresh MSC workload
tools/metal/direct-air/play.sh capture "$work" "$WINMAC_GAME_EXE"

# MSC baseline with workload and backend statistics
tools/metal/direct-air/play.sh baseline "$work" "$WINMAC_GAME_EXE"

# Astra's GPU-differential-tested shaders
tools/metal/direct-air/play.sh validated "$work" "$WINMAC_GAME_EXE"

# Include Astra's compile- and pipeline-creation-only candidates
tools/metal/direct-air/play.sh experimental "$work" "$WINMAC_GAME_EXE"

# Exclude a family or specific shader hash without rebuilding
WINMAC_DIRECT_AIR_DENY=Gather,0a5ecfee6b79e13b \
  tools/metal/direct-air/play.sh validated "$work" "$WINMAC_GAME_EXE"

# Restrict admission to one family
WINMAC_DIRECT_AIR_ALLOW=Lighting \
  tools/metal/direct-air/play.sh validated "$work" "$WINMAC_GAME_EXE"
```

The launcher defaults to `RAYS=1` to match the retained hardware-RT profile. Use the same game settings and ray mode when comparing runs. The launcher prints the path to each run's log. By default it reads `~/WinMac/config.toml`, uses `~/WinMac/prefixes/play`, and uses `~/WinMac/data` for title settings and saves. Normal gameplay can update your existing saves. Translation cache misses can still cause a black screen for about a minute and 1–15 fps for ten minutes or more. Water, effects and objects can be missing until translation finishes. If the shader counter shows pending work, quit and restart after it reaches zero before measuring gameplay.

For the capture, play for about five minutes after reaching the scene of interest and quit normally. Start time is relative to the first completed native submission. Use the printed run directory to turn the log into a manifest. Give `--skip` the number of seconds spent loading and in menus when you want a gameplay-only slice.

```sh
python3 tools/metal/direct-air/workload.py "$work/capture.RUN_ID" --skip 60 --seconds 300
rg 'direct-air (selected|fallback|completed)' "$work/validated.RUN_ID/game.log"
python3 tools/metal/direct-air/workload.py "$work/validated.RUN_ID"
```

### Refreshed Gather build

The updated bridge and seed use separate paths so they can be prepared during an existing capture. Once hardware testing is authorized, use the refreshed bridge for both sides of the comparison and keep the same compiler options, ray mode, and scene.

```sh
work=/private/tmp/winmac-direct-air.ilAAv8
refresh=/private/tmp/winmac-air-refresh.qv0kK8
BRIDGE_DIR=metal-direct-air-refresh \
  tools/metal/direct-air/play.sh baseline "$work" "$WINMAC_GAME_EXE"
BRIDGE_DIR=metal-direct-air-refresh WINMAC_DIRECT_AIR_DIR="$refresh/seed" \
  tools/metal/direct-air/play.sh validated "$work" "$WINMAC_GAME_EXE"
```

After a capture finishes, generate its workload manifest with the command above, then join the captured pipelines to the refreshed seed. Add `--screen-top 10` to compile up to ten unlisted variants on the CPU using the capture's effective options. An offline build stays outside the seed until its binding contract and pipeline have been verified.

```sh
export PYTHONPATH="$PWD/target/direct-air-offline/py"
exporter="$PWD/target/direct-air-offline/compiler/target/release/examples/direct_air_export"
/usr/bin/python3 -B tools/metal/direct-air/prepare_workload.py \
  "$work/capture.RUN_ID/workload.json" "$refresh/seed" "$exporter" "$refresh/eligibility"
```

Original containers go in `containers/`. Stage sidecars contain rooted DXIL and host binding metadata. Compute handle lines identify the exact variant and threadgroup size. Translation options are logged before the cache lookup, including per-program overrides. Render counts are joined to the graphics pipeline's stages. Graphics stage sidecars include the root and binding layout; a generated geometry stage and the separate opt-in glass variant lack dedicated sidecars. Source containers include every title shader seen, and the manifest uses completed submissions to identify active pipelines.

Counts are completed Metal work at the encoded-call granularity. Indirect counts are the encoded record slots and can include records the GPU clamps to zero. The final reporting interval can be lost on quit. Handles reused for different pipeline identities and internal helpers are reported in the manifest's unresolved operation counts. GPU timing uses pure compute encoder rows. Mixed render and compute timing stays unattributed. Timing mode splits compute encoders and introduces overhead, so it is useful for attribution only.

Success on a manual validation run is reaching gameplay with a rendered scene and a `direct-air completed direct=N` line with positive `N`. The `selected` line alone reports pipeline construction. An opt-in run can use MSC for the entire scene if the title settings produce a different rooted container.

## Historical coverage

The denominator is the retained hardware-RT gameplay profile in `bench-logs/rt-profile-stock-20261214-125816` in the main worktree. Its six timing windows represent about 531 frames. It attributes 1,215,654 encoded dispatch slots and 18,921.8 GPU ms to 635 unique compute shaders. Counts in this section use that profile's slot and timing boundaries.

| Stage | Unique shaders | Historical dispatch slots | Historical attributed GPU ms |
|---|---:|---:|---:|
| Symbolic graph exported | 571 / 635 | 986,749 (81.2%) | 16,901.4 (89.3%) |
| AIR generated and LLVM verified | 164 / 635 | 240,111 (19.8%) | 9,771.0 (51.6%) |
| Metallib created | 164 / 635 | 240,111 (19.8%) | 9,771.0 (51.6%) |
| Metal compute pipeline created | 164 / 635 | 240,111 (19.8%) | 9,771.0 (51.6%) |
| Admitted by the retained binding contract and historical pipeline fingerprint | 133 / 635 | 218,984 (18.0%) | 8,910.3 (47.1%) |
| Admitted with prior full-kernel synthetic GPU differential evidence | 31 / 635 | 43,414 (3.6%) | 4,441.8 (23.5%) |

The seed contains seven Gather, 124 Resolve and two Lighting shaders. The refreshed validated tier has all seven Gather, 22 Resolve and two Lighting shaders. The seed checks the stock Gather and Resolve libraries against Astra's completed device panels. Those fixtures cover selected paths and synthetic bindings. The two Lighting variants use Astra's matched stock programs. The 133 historical matches use the live profile's DXIL length and FNV fingerprints as retrospective evidence. Runtime matching uses the full source BLAKE3 and exact rooted DXIL SHA-256.

The second screen took the 502 remaining historically active shaders with retained containers and exported 438 graphs using Astra's mode-0 options on the WinMac base. Thirty-one more built and created Metal pipelines in a standalone Rosetta probe. Those use 24 RT, four Lighting and three Matrix selector emissions. They lack a verified binding or specialization match to the historical live programs and remain outside the runtime manifest.

Of the 502 inputs, 64 failed before usable graph export. Those include 62 live atomic read-modify-write forms, one compare-exchange and one translation refusal. Another 275 were classified under unhandled geometry, wave, root extent or specialization, including 244 outside the initial selector contracts. Seventy failed on operation or address forms and 48 on resource types or access forms. Fourteen failed the expected root layout. The per-shader reasons are in `screen/pso-screen.json`. The categories describe the first refusal and can overlap in the underlying programs.

## What the bridge selects

The normal WinMac translation supplies the root layout, descriptor bindings, resource usage and residency decisions. The bridge opens the stock MSC function and uses its reflected threadgroup dimensions. It then looks up the full title-container identity plus rooted DXIL digest in `manifest-v1.json`. A manifest entry pins the library hash, threadgroup dimensions, SIMD width and static threadgroup memory. The bridge checks the artifact digest, opens `main` and verifies pipeline metadata before selecting it. A missing entry, filter match, library error or pipeline error falls through to MSC. The Direct AIR PSOs are kept out of the MSC binary archive. Existing title marks, dispatch encoding and synchronization stay on the original paths.

ABI 33 identifies the experimental bridge pair. Use the experimental executable and bridge together. The experiment remains opt-in through `WINMAC_DIRECT_AIR=validated` or `experimental`. The game launch script passes baseline mode explicitly when collecting a new capture.

For refreshed Gather entries the bridge requests Metal binding reflection and requires exactly buffers 0, 1 and 2. A missing or different layout falls back to MSC. This applies to both Direct AIR modes for those entries. The root, heap and sampler table stay on WinMac's existing binding path. Using the same rooted DXIL for the fallback and for candidate lookup keeps shader-lowering choices fixed across backend comparisons.

## Gather milestone review

Reviewed the `878f0632d656996e4d432a016ab340e01a2c3754` snapshot through `INDEX.md`, `FAMILY.md`, `SPARSE.md`, `FINDINGS.md`, and the implementation and validation scripts. The stock emitter sources have no changes between the earlier snapshot and this one. The complete-family milestone `5f8150398631a8327cef93f6ecfb38359244625b` expands evidence for the existing single-dispatch lowering. It exercises static comparison samplers at indices 6 and 7, dynamic typed reads under a one-bit mask, indirect buffer reads, wave OR, and entry-only first-lane behavior. The refresh retains those stock implementations. It adds no operation or launch geometry beyond the copied selectors.

`gather_evidence.py` verifies the pinned ledgers, exact stock Direct AIR and MSC library identities, archive main hashes, three-buffer reflection, and the recorded surface bytes from both stock routes. All 100 stock surface pairs agreed across ten synthetic fixtures. The stock emitter reproduced the seven validated metallibs byte for byte, and the current exporter reproduced all seven rooted MSC inputs byte for byte. The locally rebuilt CPU model matched 32-group prefixes across all ten cases and rejected the high-mask control with the recorded texture and buffer bounds errors. CPU numeric agreement is approximate. The byte equality result comes from Astra's saved MSC and Direct AIR outputs.

The fourth buffer, deferred volume stores, split Gather, sparse ordering, adaptive traversal, and the typed-read instrumentation were reviewed and remain outside the runtime experiment. The diagnostic builds support coverage claims only for the exercised fixture paths. The refreshed bridge passed the offline Metal checks after the capture ended. Live execution with the captured bindings and visual correctness remain open.

## Fresh workload

Analyzed the final 59 complete reporting intervals of `capture.JgNTWB`, covering 295.438 seconds. The parser strips terminal color codes before matching the pipeline identities and compilation options. It attributed 5,532,336 direct dispatch calls and 5,640,700 indirect dispatch slots to 1,114 unique compute shaders. The capture also identified 1,691 active graphics pipelines. GPU time below is the sum of attributed pure compute encoder samples. These are capture-time weights, with instrumentation overhead.

| Fresh workload coverage | Compute shaders | Dispatch slots and calls | Attributed compute GPU time |
|---|---:|---:|---:|
| Validated tier | 31 / 1,114 | 275,233 (2.46%) | 20,131.4 ms (12.39%) |
| Experimental mode, including validated | 133 / 1,114 | 1,688,303 (15.11%) | 53,184.4 ms (32.73%) |

All seven Gather variants matched exactly and accounted for 13,911.2 ms, about 8.6% of attributed compute GPU time. The validated set also includes 22 Resolve and two Lighting shaders. The other 102 exact matches are Resolve shaders in the experimental tier.

Screened the 12 unlisted shaders with the most attributed time under their captured options. Four hit live atomic read-modify-write operations the symbolic graph exporter cannot serialize. The other eight reproduced the rooted DXIL exactly, then failed selector checks for layout, geometry, group-shared memory, or typed stores. The highest-time gaps were IrradianceCache Shade at 5,429.2 ms, Primary Shade at 2,848.4 ms, and Primary GatherVBuffer at 2,123.9 ms. ComputeImposterTransform led the unlisted dispatch count at 654,447 calls and slots with 105.7 ms attributed. These priorities answer different coverage questions.

The source workload manifest is `capture.JgNTWB/workload.json`. Exact joins, per-variant screen results, and offline bridge logs are under `/private/tmp/winmac-air-refresh.qv0kK8/fresh-eligibility`.

### Offline Metal validation after capture

Using the captured rooted DXIL and full original-container hashes, the refreshed bridge selected and created all 133 Direct AIR compute PSOs offline, including all seven Gather shaders through the new binding reflection check. The game-derived libraries were loaded for pipeline creation only. The standalone synthetic fixture matched all 256 CPU reference words through both MSC and Direct AIR, recorded a completed Direct AIR dispatch, and passed 14 selection and fallback cases. The negative cases include an invalid manifest buffer mask and a reflected binding mismatch.

## Provenance and reproduction

Astra's actual source was `../research/research` in the adjacent `research` worktree. `../research-testing` contained a separate compiler-testing branch. Both were kept read-only. The vendored Python emitter files come from `bdfc562e553ac59f588d46e4199d21cb6750babb`. Only their imports for private experiment paths were changed. The RT artifact milestone is `c3b1d88e7bb3663869faacf8a33d615104e95ac4`. The Lighting milestone is `d8e1a3ee01dfc051173c6035770749ca8865a14f`. The later Resolve panel is documented at `../research/research/RESOLVE-PANEL.md`. The graph adapter was copied from the RT milestone's ignored compiler output, based on Astra's tracked `direct/src/module.rs` and constant-array patch. The adapter's half-type case was removed for WinMac base `781f76d`, which has no such type. The offline build injects that adapter into a disposable copy and emits both a graph and rooted baseline DXIL. It makes no changes to the runtime compiler.

```sh
work=$(mktemp -d /private/tmp/winmac-direct-air.XXXXXX)
research="$PWD/../research/research"
profile="$HOME/Development/other/WinMac/bench-logs/rt-profile-stock-20261214-125816"
containers="$HOME/WinMac/reports/compiler-next/containers"
exporter="$PWD/target/direct-air-offline/compiler/target/release/examples/direct_air_export"
converter="$HOME/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib"

sh tools/metal/direct-air/build-exporter.sh
python3 tools/metal/direct-air/seed.py "$research" "$profile" "$work/seed" "$exporter" "$containers"
python3 -B tools/metal/direct-air/gather_evidence.py "$research" --cpu-out "$work/cpu"

# Python 3 with llvmlite 0.43.0 and its LLVM 14 typed-pointer bindings
export PYTHONPATH="$PWD/target/direct-air-offline/py"
ditto "$research/air/artifacts/py" "$PYTHONPATH"
/usr/bin/python3 -B tools/metal/direct-air/census.py \
  "$work/seed/census.json" "$containers" "$exporter" "$work/screen"

export PATH="/opt/homebrew/opt/rustup/bin:$PATH"
export WINMAC_HELPER_DXC="$HOME/WinMac/runtime/dxc-d3dmetal"
export DXC_LIB="$(dirname "$converter")/libdxcompiler.dylib"
cargo build --offline --release -p winmac --target x86_64-pc-windows-gnullvm
sh tools/macos/metal-bridge.sh target/metal-direct-air-refresh /opt/homebrew/bin/x86_64-w64-mingw32-gcc
sh tools/metal/direct-air/smoke.sh "$work"
# Metal execution and pipeline checks. Run after hardware testing is authorized.
/usr/bin/python3 -B tools/metal/direct-air/check.py "$work" "$research" \
  "$PWD/target/metal-direct-air-refresh/x86_64-unix/winmac_metal.so" "$converter" --psos --all-gather
```

The offline census is `$work/seed/census.json`, with source graph, original DXIL and library identifiers and historical joins. The screen writes `screen.json` and `screen.csv`; the device probe adds `pso-screen.json`. Refer to `build-exporter.sh` and `census.py --help` for rescanning a captured shader. Supply its captured `Options { … }` text as `--options` and its hash as `--shader`. The generated artifacts remain outside Git.

## Milestones and remaining checks

- Recovered both historical corpora and the completed Astra implementation. The 635-program hardware-RT sample drove the census because it contains dispatch counts and attributed timing for the seeded RT families.
- Built the experimental Windows executable and native bridge. The executable reported version 0.1.6 under CrossOver in the copied prefix. The standalone x86_64 probe needed access to the local Metal device.
- The synthetic uint fixture matched all 256 CPU words through normal WinMac submission in both MSC and Direct AIR modes. The bridge reported successful Direct AIR completion and exercised default-off, opt-in, filters, wrong identity, missing artifact, mismatched geometry and pipeline metadata, and validated-tier fallback.
- The current graph exporter reproduced the leading Gather shader’s archived rooted DXIL byte for byte. The bridge admitted and created one retained pipeline each for Gather, Resolve and Lighting without dispatching them.
- Pending manual checks are a fresh gameplay capture, first live selection and completion, and visual correctness. Synthetic evidence does not cover the full range of game resource states, wave participation or specialization. No performance comparison is claimed.
