# Direct AIR full census runtime admission

The stock full census uses a separate bridge build, manifest and runtime cache.
It leaves the 133-entry A/B/C/D experiment and the 159-entry expanded seed in
place. It uses the exact original shader container and captured rooted DXIL
identities, including specialization and compiler options. The runtime retains
MSC fallback and uses the existing binding and dispatch path.

The bridge accepts two explicit compute reflection layouts. `0b111` declares
the resource heap at buffer 0, sampler heap at buffer 1 and root arguments at
buffer 2. `0b101` declares buffers 0 and 2, with no reflected sampler heap.
Strict admission requires the exact declared buffer set, including inactive
declarations. Unexpected resource types, duplicate or extra bindings, stale
identities, missing or mismatched libraries and incompatible pipeline metadata
all fall back to MSC. Every entry in this manifest supplies a mask. Historical
manifests can still omit it.

## Coverage and execution evidence

The 471 entries account for 42.28% of the capture's 1,114 unique compute
identities, 133,138 direct dispatch calls, 3,543,386 indirect slots and
69,151.2 ms (42.56%) of attributed compute GPU time. The 312 added entries
contribute 15,326.8 ms in that capture. These weights come from the prior MSC
capture and do not measure performance of the expanded Direct AIR run.

| Evidence | Pipelines |
|---|---:|
| Strict `{0, 1, 2}` PSO admission | 459 |
| Strict `{0, 2}` PSO admission | 12 |
| Earlier in-game completed work | 133 |
| Earlier synthetic GPU differential tests | 32 |
| Offline admission with neither form of execution evidence | 337 |

The earlier in-game and differential sets overlap on 31 entries. The 12
two-buffer entries include two previously admitted Lighting shaders and the
ten that needed the new strict path. The manifest records prior in-game
completion and synthetic differential evidence independently. Every one of
the 312 newly admitted pipelines still needs execution validation. PSO
creation, matching binding indices and matching metadata establish
compatibility with the substitution gate. Semantic equivalence requires
execution tests. The other 643 captured compute identities and graphics
stages continue through MSC.

Offline probes also checked wrong masks in both directions, malformed masks,
wrong identities or pipeline metadata, missing and corrupt libraries,
shader and family filters, validated-only selection, disabled Direct AIR
and legacy manifests with both bridge builds. These checks did not dispatch
GPU work. Gameplay and performance tests were left to the manual run.

## Run manually

Use the retained artifacts and installed WinMac configuration and Wine prefix.
This command uses the stock lowering options and hardware RT from the capture.

```sh
cd /Users/alexey/orca/workspaces/WinMac/direct-air-poc
work=/private/tmp/winmac-air-471.aAJtLQ
game="$HOME/Downloads/GTA.6.Recomp-InsaneRamZes/Game/game_scarlett_master.exe"
env -u WINMAC_DIRECT_AIR_ALLOW -u WINMAC_DIRECT_AIR_DENY \
  RAYS=1 BRIDGE_DIR=metal-direct-air-471 \
  CARGO_TARGET_DIR="$PWD/target/direct-air-optimized" \
  WINMAC_DIRECT_AIR_DIR="$work/admission/seed" \
  tools/macos/compiler-profile.sh baseline \
  tools/metal/direct-air/play.sh experimental "$work/runtime" "$game"
```

To exclude a shader and a family from that launch, replace the first `env`
line with `env -u WINMAC_DIRECT_AIR_ALLOW WINMAC_DIRECT_AIR_DENY=10efcf59eb60cca7,MatMul \`.
Both filters accept comma-separated 16-character shader IDs or family names.
The deny list takes precedence. For a differential-tested subset, change
`experimental` to `validated`. For an MSC-only control using the same bridge
and options, change it to `baseline` and use `"$work/msc-runtime"`.

The launcher prints the log path. `direct-air selected` identifies pipelines,
`direct-air fallback` records refusals, and `direct-air completed` reports
work on successfully completed command buffers. Indirect slots can include
empty work. The first run uses a separate shader cache.

## Offline reproduction

`admit_all.py` reuses the retained census and earlier GPU evidence. It checks
the captured DXIL and library digests, verifies the previous admission
matches the same library before carrying differential status forward, and
requires the live bridge to select each Direct AIR library with reflected
bindings and matching MSC pipeline metadata. It publishes the seed after
all candidates pass. Probe runs create pipelines without dispatching shaders.

```sh
cd /Users/alexey/orca/workspaces/WinMac/direct-air-poc
expanded=/private/tmp/winmac-air-coverage.n7vVL1/validation
work=$(mktemp -d /private/tmp/winmac-air-471-repeat.XXXXXX)
sh tools/macos/metal-bridge.sh target/metal-direct-air-471 "$(command -v x86_64-w64-mingw32-gcc)"
bash tools/metal/direct-air/smoke.sh "$work/probe"
PYTHONPATH="$PWD/target/direct-air-offline/py" /usr/bin/python3 -B tools/metal/direct-air/admit_all.py \
  "$expanded/results.json" "$expanded/seed" "$work/probe/smoke" \
  target/metal-direct-air-471/x86_64-unix/winmac_metal.so \
  "$HOME/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib" \
  "$work/admission"
```

The retained report is `/private/tmp/winmac-air-471.aAJtLQ/admission/results.json`.
Its `checks` directory contains the per-identity pipeline and fallback logs.
The sibling `fallback` directory contains the targeted probe logs and test ledger.
