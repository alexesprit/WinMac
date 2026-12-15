# Dockside ADDA benchmark

The runner uses the route from `reproducable-benchmark` (`93601e7`)
and the ViceHook console driver from `baby-integration` (`8a195f0`).
The game drives one destination in a Stanier using the built-in
`TASK_VEHICLE_DRIVE_TO_COORD` task. The route has two endpoints, and the AI
chooses its speed and path around traffic. A drive must arrive within 10 m
and stay within 35 m of one of the two recorded road trajectories.

Use the installed title and Wine with a pinned WinMac Windows release binary
and matching Metal bridge. The runner also requires the prior dockside run
with `manifest.json`, a dockside save `seed`, and successful `A1` and `B1`
traces. Pass the directory containing the hash-matched
`bin/xinput1_4.dll`, `mods/ViceHook.dll`, and `mods/Seat.asi` from the prior
seating test. The patched ViceHook and seating plugin can be built with
`build-seat-probe.sh` from the benchmark branch (`337eb1d`), using
ViceHook `cf3a3b08790937e9c1ebb50a180121cbe4e4e945` and MinHook `v1.3.3`.
The native XInput proxy comes from the ViceHook release package. The runner
launches the installed title in place and stages versioned benchmark save
files with hard links on the same filesystem. Any new saves and the Wine
prefix go under the private output directory.

From this checkout, with paths to existing artifacts set in the variables
below, run with Python 3.11 or newer.

```bash
out=$(mktemp -d /private/tmp/winmac-direct-air-adda.XXXXXX)
python3 -B tools/macos/ai-drive/bench-adda.py \
  --out "$out" --prior "$dockside_run" --mods "$seating_test" \
  --winmac "$runtime_exe" --bridge "$metal_bridge" --game "$game_exe" \
  --stock-cache "$stock_cache" --opt-cache "$optimized_cache" \
  --optimized-manifest "$optimized_air_seed"
```

A uses stock MSC. D uses the six optimizations from the `direct-air`
compiler profile and permits the full optimized experimental manifest.
Each uses its own shader cache and the same hardware ray tracing,
1920×1080 drawable, balanced MetalFX temporal upscaling, and 60 Hz game
clock. Frame generation and display synchronization are disabled. The
default sequence runs one warm-up per variant, then A1, D1, D2, A2 with a
30-second cooldown after each exit.

The runner keeps `game.log`, `route.jsonl`, `settings.json`, and
`result.json` under each run. `sequence.json` records the completed sequence
so far. FPS is calculated from presented frame deltas over complete Metal
summary intervals within the route. GPU time per frame is weighted by the
number of frames in each interval. Direct AIR completion counters are
attributed to their reporting windows. Indirect slots can include slots
that the GPU did not execute. A successful D run must observe completed
Direct AIR work. A successful A run must report no Direct AIR completions.
GPU errors, lost drivers, and failed route checks invalidate the run.
