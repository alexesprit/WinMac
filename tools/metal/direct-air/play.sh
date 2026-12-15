#!/bin/bash
# Manual launcher using the installed WinMac configuration and play prefix.
set -euo pipefail
umask 077
repo=$(cd "$(dirname "$0")/../../.." && pwd)
mode=${1:?capture, baseline, validated or experimental}
work=${2:?supply the private experiment folder used by seed.py}
exe=${3:?supply the absolute path to your game executable}
case "$work" in /*) ;; *) echo "Use an absolute path for the experiment folder" >&2; exit 2;; esac
case "$exe" in /*) ;; *) echo "Use the executable's absolute macOS path" >&2; exit 2;; esac
[ -f "$exe" ] || { echo "Game executable not found" >&2; exit 2; }
mkdir -p "$work"
work=$(cd "$work" && pwd)
if [[ "$work/" == "$repo/"* ]]; then
    echo "The experiment folder holds game-derived data and belongs outside this checkout" >&2
    exit 2
fi

case "$mode" in
    baseline|capture) export WINMAC_DIRECT_AIR=0 ;;
    validated|experimental)
        export WINMAC_DIRECT_AIR="$mode" WINMAC_DIRECT_AIR_DIR="${WINMAC_DIRECT_AIR_DIR:-$work/seed}"
        test -s "$WINMAC_DIRECT_AIR_DIR/manifest-v1.json"
        ;;
    *) echo "Expected capture, baseline, validated or experimental" >&2; exit 2 ;;
esac
export BRIDGE_DIR="${BRIDGE_DIR:-metal}"
bridge="$repo/target/$BRIDGE_DIR"
test -x "$bridge/x86_64-unix/winmac_metal.so"
test -s "$bridge/x86_64-windows/winmac_metal.dll"
runtime="${WINMAC_EXPERIMENT_INSTALL:-$HOME/WinMac}"
if [[ "${WINMAC_USE_DEFAULTS:-1}" != 0 && -f "$runtime/defaults.sh" ]]; then
    source "$runtime/defaults.sh"
fi
export WINE="$runtime/runtime/wine-cx/bin/wine"
export WINEPREFIX="$runtime/prefixes/play"
test -x "$WINE"
test -f "$runtime/config.toml" || { echo "Installed WinMac configuration missing: $runtime/config.toml" >&2; exit 1; }
test -f "$WINEPREFIX/system.reg" || { echo "Installed Wine play prefix missing: $WINEPREFIX" >&2; exit 1; }
test -d "$runtime/data" || { echo "Installed WinMac data directory missing: $runtime/data" >&2; exit 1; }
mkdir -p "$work/cache" "$work/metal-cache" "$work/tmp"

winpath() { printf 'Z:'; printf '%s' "$1" | tr / '\\'; }
run=$(mktemp -d "$work/$mode.XXXXXX")
export TMPDIR="$work/tmp"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$repo/target}" CARGO_NET_OFFLINE=true
export WINMAC_CONFIG="$(winpath "$runtime/config.toml")"
export WINMAC_GAME_DIR="$(winpath "$(dirname "$exe")")"
export WINMAC_CACHE_DIR="$(winpath "$work/cache")"
export WINMAC_METAL_CACHE="$work/metal-cache"
export WINMAC_DATA_DIR="$(winpath "$runtime/data")"
export WINMAC_MSC_LIB="$runtime/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib"
export WINMAC_PREWARM=0 WINMAC_LOG="${WINMAC_LOG:-info}" WINMAC_GPU=metal WINMAC_METAL=0
export WINMAC_METAL_DLL="$(winpath "$bridge/x86_64-windows/winmac_metal.dll")"
export WINMAC_HELPER_DXC="$runtime/runtime/dxc-d3dmetal"
export DXC_LIB="$(dirname "$WINMAC_MSC_LIB")/libdxcompiler.dylib"
export WINMAC_WORKLOAD_STATS=1
if [[ "$mode" == capture ]]; then
    export WINMAC_LOG=info
    export WINMAC_SHADER_WORKLOAD="$(winpath "$run")"
    export WINMAC_METAL_GPU_TIMES=2 WINMAC_METAL_GPU_TIMES_ROWS=2048
    export WINMAC_PROGRAM_NAMES=1
fi
export RAYS=${RAYS:-1}
printf 'Log %s/game.log\n' "$run"
cd "$repo"
exec tools/macos/repro-native.sh "$exe" > "$run/game.log" 2>&1
