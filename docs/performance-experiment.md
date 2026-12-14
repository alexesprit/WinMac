# Combined babyjiang7 performance experiment

Upstream baseline is `ec55787e73f737746e6f53eeb37b22e6a87d858c`. The existing
`baby-integration` branch was fast-forwarded to that revision before any
cherry-picks. The pristine baseline source, release executable and both bridge
libraries are in `target/experiment/baseline/`. The integrated release
executable and bridge are in `target/`. Both Windows executables were built
with the same installed D3DMetal DXC and the existing upstream shader compiler
settings. GitHub listed 23 open PRs by babyjiang7, all drafts, at fetch time.

## Open PRs integrated

| PR | Exact upstream head | Role |
| --- | --- | --- |
| [#57](https://github.com/sahib453/WinMac/pull/57) | `20b92a9e2be21f7354f8e35becedcd37fe4c14f8` | GPU · SIMD ambient gather |
| [#59](https://github.com/sahib453/WinMac/pull/59) | `f9731796d9cdf8d02bb80c00ef73f8a316c163bb` | GPU · mixed-precision MatMul |
| [#61](https://github.com/sahib453/WinMac/pull/61) | `01abc7d7fbb25306a11c39e24862f98a395c3512` | GPU · adaptive mask bounds |
| [#68](https://github.com/sahib453/WinMac/pull/68) | `13609fbaaf5d97344059d3bd3d47716421ea6071` | Replay · shadow mask lighting |
| [#69](https://github.com/sahib453/WinMac/pull/69) | `e8bf0802db94d156e2dee545c8b9616349b11e2c` | GPU · HairOnly light lists and ballot reuse |
| [#71](https://github.com/sahib453/WinMac/pull/71) | `5164453f7e05b396d816902a2ab4a7f2917532d5` | Replay · two lights and sampler reuse |
| [#72](https://github.com/sahib453/WinMac/pull/72) | `54084d3798bbc49a230464150bfbabbcc3fae8de` | Tools · scheduled two-frame capture |
| [#73](https://github.com/sahib453/WinMac/pull/73) | `ac9bc086481ed413b918d2616acb3d10e6fd774d` | Tools · frame pacing diagnostics |
| [#74](https://github.com/sahib453/WinMac/pull/74) | `c48bee063d6c50e6ac62917e8be07a7905c6a99d` | Tools · MetalFX motion/depth capture |
| [#76](https://github.com/sahib453/WinMac/pull/76) | `dd96328115d09e6e9b424f2092bdcfbe337fb5a2` | Tools · pipeline waits |
| [#78](https://github.com/sahib453/WinMac/pull/78) | `c6d2f1ad2afedb8b2db167fc98c65fa0180e47f6` | CPU · foreground pipeline worker |
| [#79](https://github.com/sahib453/WinMac/pull/79) | `7dd9e30e51b157078e02621934bf32a3d5b83499` | CPU · skip clean residency locks |
| [#81](https://github.com/sahib453/WinMac/pull/81) | `01baa4c521d2ecb14f09215d756380b6007f637f` | CPU · adaptive texture sweep |
| [#82](https://github.com/sahib453/WinMac/pull/82) | `afa71e8eb4db4aa618d1618a0fd8ae32636a86c7` | CPU · reuse larger pin sets |
| [#83](https://github.com/sahib453/WinMac/pull/83) | `eb8dca2d1e28b7810092146db229f609f6dfc6c8` | CPU · detached submission merge |
| [#84](https://github.com/sahib453/WinMac/pull/84) | `2d2ace4d34d9f31c6e02ce122e647333efbaaa9c` | Presentation · preserve rendered drawable |
| [#85](https://github.com/sahib453/WinMac/pull/85) | `014c3c0a47f7dfc71a9073dc3abb7d5999539a43` | Tools · queue and sweep diagnostics |
| [#86](https://github.com/sahib453/WinMac/pull/86) | `f28b917b46be3ffb46a2786312ceeddbd3065c5f` | Presentation · adaptive cadence |
| [#89](https://github.com/sahib453/WinMac/pull/89) | `bcd490d5dd89e0f7fc9a26546a7fa9e8a2bca3cb` | Tools · bridge latency verifier |
| [#90](https://github.com/sahib453/WinMac/pull/90) | `077aa8adbf4d72741f121bda2f46e6aeddef8184` | Tools · completion windows |
| [#92](https://github.com/sahib453/WinMac/pull/92) | `aacc17a34813f9f5348ef05e6e45df43eba6461b` | Tools · residency trace |
| [#93](https://github.com/sahib453/WinMac/pull/93) | `fa770bdc7b2b78483a382fca36e2746b7c5f598e` | Tests · texture replacement and residency |
| [#95](https://github.com/sahib453/WinMac/pull/95) | `4b5246fede3607a14998f30863a4351f1de31743` | Tests · sustained lighting replay |

### Already on the baseline

- Merged setup and opt-in runtime changes #30 (temporal scaler prewarm), #33
  (busy mip-cache deferral), #36 (upload preparation assist), #43 (packet reuse),
  #44 (descriptor heap assist) and #55 (cached ambient threadgroup size) are
  present upstream. The presets exercise the applicable opt-in switches without
  reapplying their commits.
- Merged replay and capture changes #56, #58, #63–#67 are present upstream.
  #63–#67 supply blur, mask, exchange, ballot and presentation replay.
- The closed #48 and #53 are already ported and enabled by the upstream native
  launcher (`WINMAC_PACKET_WINDOW` and `WINMAC_BIND_REUSE`). The closed #54
  is the upstream estimated-lighting depth cache. Upstream commits
  `313d6f9` and `4c2f38d` supersede closed #60 and #62 with paired-blur
  extent handling and deferred HairOnly conversion. The GPU profiles use the
  ports. The closed #47 is a visual highlight workaround already in upstream.
  Its opt-in switch remains off for this experiment.
- All open head commits are represented. #71's two-light/sampler rewrite
  remains replay-only. There is no production shader selector or broad title
  coverage for it. #72–#76 and #85–#95 supply opt-in instrumentation or offline
  tooling where indicated in the table.

## Integration and eligibility

- #68 → #71 supplies the shared HairOnly generator, including both `lighting`
  and `multi`. #69 reuses that generator. The runtime selector checks the
  original fingerprint, candidate digest, threadgroup shape and SIMD width.
  It prefers the light-list candidate, which already includes the lane-local
  exchange and ballot reuse. Uniform exchange is the next eligible fallback
  and the original is the final fallback. An early cache miss defers selection
  until first use. These candidates are mutually exclusive for one dispatch.
- #59 and #61 share the bridge's pipeline registration and dispatch cases.
  They coexist through separate shader fingerprints and dispatch eligibility.
  The shadow mask bounds scan uses the selected HairOnly pipeline, including
  #69 when eligible, and preserves group coordinates. The scan backs off after
  three wide results. MatMul checks its pipeline, buffer-backed views and grid;
  the original DXIL is available through CPU-side and GPU-side fallback paths.
  Upstream density blur has separate shader/extent checks and its own backoff.
- #57's original branch would lose to the default depth-writing gather. The
  integrated SIMD gather writes the same cache from lane zero when active.
  #55's 16×48 cached shading configuration can then consume the depths under
  the existing texture/constant checks. The scalar loop retains upstream
  unrolling and all modes retain the upstream compiler options.
- #78 is independent of #76 and reserves one worker after frame 1200 when at
  least three regular workers started. #82 and #83 coexist with upstream
  windowing and packet reuse. Selection preserves consecutive jobs, upload
  prefixes and barriers. Merging outside the lock still calls the pin union,
  which unpins each duplicate once. The integrated queue trace counts only
  merged jobs and measures lock release before the private merge.
- #81 keeps the memory governor's eager path when enabled. Otherwise it counts
  bytes first and collects candidates when pressure justifies it. Retained
  alias textures still receive final release checks. #79 requires queued and
  detached residency, both native launcher defaults. #92's timing shares the
  same flush, and #79 only publishes the revision captured under the pending
  lock. Changes arriving during commit remain pending. MetalFX removal and
  immediate residency use the same revision accounting.
- Diagnostics were applied once along their stacked chain
  #73 → #85 → #89 → #90, followed by #92 → #93 and the #95 fork. #76 shares
  #73. #74 and #72 build on the upstream #67 capture infrastructure.
  The profiles leave captures, pacing/queue tracing, timing windows and
  benchmarking instrumentation off by default.

### Presentation and frame generation

`WINMAC_METALFX_FG_FALLBACK=1` (#84) reuses the first drawable for the
rendered frame if only the second request fails. `WINMAC_METALFX_FG_ADAPTIVE=1`
(#86) adjusts the requested interval for valid pairs and resets on an unpaired
presentation or history reset. Each feature has its own switch. The fallback
takes the single-frame path, so it resets adaptive cadence for that frame.
The existing MetalFX temporal scaler prewarm is upstream behavior for all
profiles. Frame generation is off in the comparison preset and must be enabled
in the shared settings for a separate presentation comparison.

## Launch profiles

From the experiment branch, each profile uses the default title path from
`~/WinMac/launch-repo`. To override it, pass the absolute path to your own game
executable after the profile name.

```sh
tools/macos/experiment.sh BASELINE
tools/macos/experiment.sh CPU
tools/macos/experiment.sh GPU
tools/macos/experiment.sh ALL
```

| Profile | Switches enabled by the preset |
| --- | --- |
| BASELINE | Pristine upstream binaries with matched display and workload settings |
| CPU | `WINMAC_METAL_RESERVE_WORKER`, `WINMAC_METAL_RESIDENCY_SKIP_CLEAN`, `WINMAC_METAL_ADAPTIVE_SWEEP`, `WINMAC_METAL_REUSE_PINS`, `WINMAC_METAL_DETACH_MERGE`, `WINMAC_TRIM_DEFER`, `WINMAC_UPLOAD_ASSIST`, `WINMAC_PACKET_REUSE`, `WINMAC_METAL_HEAP_ASSIST` |
| GPU | `WINMAC_METAL_AMBIENT_SIMD_GATHER`, `WINMAC_MATMUL_25`, `WINMAC_MASK_27`, `WINMAC_LIGHTLIST_30`, `WINMAC_METAL_AMBIENT_CACHED_GROUPS`, `WINMAC_SHADOW_26`, `WINMAC_EXCHANGE_28` |
| ALL | CPU + GPU, plus the two presentation switches when frame generation is active |

Use `--check` after the profile name to verify it and print the default title
path without starting Wine.
To isolate a switch, set it to `0` before launching its profile or ALL.
The launch wrapper clears `WINMAC_SET` so a named switch set cannot alter the
comparison. It uses the existing Wine, settings, save and shader cache under
`~/WinMac` and separate Metal cache directories per mode. `WINMAC_INSTALL_DIR`
can point to another analogous installation. GPU and ALL use locally generated
`lighting.dxil` and `uniform.dxil` in `~/WinMac/tmp/baby-integration`.
These files were prepared from the verified local VSH2 and kept outside the
checkout. If they are moved, set `WINMAC_EXPERIMENT_VARIANTS` or the individual
`WINMAC_LIGHTLIST_DXIL` and `WINMAC_EXCHANGE_DXIL` absolute paths. To regenerate,
use the two commands in [the HairOnly replay docs](frame-replay.md#haironly-simd-exchange)
and [the light-list switch docs](tuning.md#haironly-light-lists).

## Verification

The offline checks ran on Apple M5 Pro with macOS 26.6.2. Build and test logs
are under `target/experiment/`.

- Built both release Windows executables and both x86_64 Metal bridge pairs.
  Wine 11.0 ran both executables with `--version` in a scratch prefix. CrossOver
  emitted a SysWOW64 `rundll32.exe` warning on scratch-prefix initialization.
  Both WinMac executables exited successfully. Profile preflight passed for all
  four modes.
- Host Rust suites passed with 487 GPU tests and 391 shader tests
  (15 ignored total). Asset policy passed.
- Metal API validation passed for synthetic replay, HairOnly pipeline selection
  and fallback, cached and uncached SIMD ambient gather, bounds and paired
  shadow comparisons, temporal prewarm, drawable fallback, adaptive cadence,
  residency revision races, pressure and GPU readback, bridge latency windows
  and six-cycle sustained synthetic lighting replay (9,216 verified submissions).
- The CPU harnesses passed for texture sweep, pin and detached packet merge
  combinations, including pin reuse enabled and disabled. MatMul dispatch
  boundary and synthetic compute checks passed. The optional MatMul reference
  comparison against the exact known DXIL cache entry could not run because
  the matching VSH2 digest was absent locally. The bridge retains the original
  runtime fingerprint and fallbacks.
- No game was launched. Live shader eligibility by scene, real memory pressure,
  frame-generation/display behavior and any performance improvement remain
  unverified. Ambient SIMD changes the floating-point summation order.
  Mixed precision may change rounding and the offline replay's two-light
  comparisons cover only the fixtures provided by the PRs.

## Minimal manual A/B on the M5 Pro

1. Use the same Series S profile, output resolution, upscaler, lighting mode,
   save and repeatable route in all runs. The script defaults to the title's
   quality render size, full population and draw scale, and estimated lighting.
   Check the shared F10 settings for frame generation and leave it off for the
   first experiment. Keep captures and instrumentation off.
2. Warm BASELINE and ALL through the same route. A cold run may show a black
   screen for about a minute, then 1–15 FPS for ten minutes or longer. Water,
   effects and some objects can be missing until shaders compile. When the HUD
   shows `Shaders 0 left`, quit and relaunch. Exclude shader warmup from the
   comparison.
3. Reload the same save and run the same route for about a minute on BASELINE,
   then ALL. Note the HUD's rendered FPS, visible hitching and rendering
   differences. If there is a clear change, run CPU and GPU once each to see
   which side accounts for it.
4. To cover ray-traced lighting, repeat BASELINE/ALL with the same `RAYS=compute`
   setting and warmed caches. Estimated ambient SIMD is eligible only in
   estimated lighting mode. To try #84/#86, set frame generation to On in
   the shared F10 settings for both runs, and keep motion cleanup and display
   settings identical. Repeat the same route and look for pacing changes.
