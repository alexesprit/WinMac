# Dockside compiler and backend benchmarks

The runner uses the traffic-free noon scenario from
`reproducable-benchmark` (`a8d695c`). WinMac sets moving and parked traffic
density to zero. BenchDrive pauses the world clock at 12:00 and checks it,
driver identity, nearby vehicles, collisions and route progress during the
drive. The Stanier receives one built-in AI drive task. The passive road
points define the corridor. Scoring starts at the road gate about 146 m
after departure, once the car is underway.

Use the installed title and Wine with a pinned WinMac Windows release binary
and matching Metal bridge. The runner also requires the prior dockside run
with `manifest.json` and a dockside save `seed`. Pass the directory
containing the hash-matched `bin/xinput1_4.dll` and `mods/ViceHook.dll`
from the prior seating test. The patched ViceHook can be built with
`build-seat-probe.sh` from the benchmark branch (`337eb1d`), using
ViceHook `cf3a3b08790937e9c1ebb50a180121cbe4e4e945` and MinHook `v1.3.3`.
The native XInput proxy comes from the ViceHook release package. The runner
launches the installed title in place and stages versioned benchmark save
files with hard links on the same filesystem. Any new saves and the Wine
prefix go under the private output directory.

Build the driver with the same ViceHook SDK. Set the artifact paths in the
examples and run with Python 3.11 or newer.

```bash
driver_dir=$(mktemp -d /private/tmp/winmac-bench-drive.XXXXXX)
driver="$driver_dir/BenchDrive.asi"
sh tools/macos/ai-drive/build.sh "$vicehook_sdk_inc" "$driver"

out=$(mktemp -d /private/tmp/winmac-direct-air-adda.XXXXXX)
python3 -B tools/macos/ai-drive/bench-adda.py \
  --out "$out" --prior "$dockside_run" --mods "$seating_test" --driver "$driver" \
  --winmac "$runtime_exe" --bridge "$metal_bridge" --game "$game_exe" \
  --stock-cache "$stock_cache" --opt-cache "$optimized_cache" \
  --optimized-manifest "$optimized_air_seed"
```

A uses stock MSC. D uses the six optimizations from the `direct-air`
compiler profile and permits the full optimized experimental manifest.
The default sequence runs one warm-up per variant, then A1, D1, D2, A2.
For the stock backend comparison, B uses the same compiler profile and
stock cache as A and selects from the 133-entry stock Direct AIR manifest.
Pass the stock manifest directory and select the ABBA sequence.

```bash
out=$(mktemp -d /private/tmp/winmac-direct-air-abba.XXXXXX)
python3 -B tools/macos/ai-drive/bench-adda.py \
  --out "$out" --prior "$dockside_run" --mods "$seating_test" --driver "$driver" \
  --winmac "$runtime_exe" --bridge "$metal_bridge" --game "$game_exe" \
  --stock-cache "$stock_cache" --stock-manifest "$stock_air_seed" \
  --runs warm-A warm-B A1 B1 B2 A2
```

All configurations use the same hardware ray tracing,
1920×1080 drawable, balanced MetalFX temporal upscaling, and 60 Hz game
clock. Frame generation and display synchronization are disabled. The
runner waits 30 seconds after each exit before starting the next run.

The runner keeps `game.log`, `events.txt`, `settings.json`, and
`result.json` under each run. `sequence.json` records the completed sequence
so far. FPS is calculated from presented frame deltas over complete Metal
summary intervals within the route. GPU time per frame is weighted by the
number of frames in each interval. Direct AIR completion counters are
attributed to their reporting windows. Indirect slots can include slots
that the GPU did not execute. A successful B or D run must observe completed
Direct AIR work. A successful A run must report no Direct AIR completions.
GPU errors, lost drivers, and failed route checks invalidate the run.
Skipped pipeline work invalidates scored runs. Warm-up runs can populate
the caches before scoring.

Use `--legacy-route` in place of `--driver` to reproduce the historical
console-driven ADDA and ABBA workload. That mode uses `Seat.asi`, the
original route and the prior `A1` and `B1` reference traces. It writes
`route.jsonl` and scores from departure.
