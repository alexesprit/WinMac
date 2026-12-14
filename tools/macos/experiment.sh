#!/bin/bash
# Run a prepared performance experiment from this worktree.
set -euo pipefail

root=$(cd "$(dirname "$0")/../.." && pwd -P)
baseline=ec55787e73f737746e6f53eeb37b22e6a87d858c
mode=${1:-}
case "$mode" in
    BASELINE|CPU|GPU|ALL) shift ;;
    *) echo "Usage: $0 {BASELINE|CPU|GPU|ALL} [--check | /absolute/path/game.exe [arguments]]" >&2; exit 2 ;;
esac
fail() { echo "WinMac experiment: $*" >&2; exit 1; }
default() { [[ ${!1+x} ]] || export "$1=$2"; }
winpath() { printf 'Z:%s' "$(printf '%s' "$1" | tr '/' '\\\\')"; }

install=${WINMAC_INSTALL_DIR:-"$HOME/WinMac"}
installed_title() {
    local title
    [[ -r $install/launch-repo ]] || return 1
    # Read the assignment as data. launch-repo itself starts the game.
    title=$(sed -n 's/^default_exe="\([^"]*\)"$/\1/p' "$install/launch-repo")
    case "$title" in
        '$HOME/'*) title="$HOME/${title#*/}" ;;
    esac
    [[ $title == /* && -f $title ]] || return 1
    printf '%s\n' "$title"
}

build_root=$root
if [[ $mode == BASELINE ]]; then
    build_root=$root/target/experiment/baseline
    [[ -f $build_root/.experiment-sha && $(cat "$build_root/.experiment-sha") == "$baseline" ]] ||
        fail "The prepared baseline must be at $build_root ($baseline)."
fi
export CARGO_TARGET_DIR="$build_root/target"
export PATH="/opt/homebrew/opt/rustup/bin:/opt/homebrew/bin:$PATH"
default WINE "$install/runtime/wine-cx/bin/wine"
default WINEPREFIX "$install/prefixes/play"
default WINMAC_CONFIG "$(winpath "$install/config.toml")"
default WINMAC_DATA_DIR "$(winpath "$install/data")"
default WINMAC_CACHE_DIR "$(winpath "$install/cache/winmac")"
default WINMAC_METAL_CACHE "$root/target/experiment/metal-cache/$mode"
framework="$(dirname "$WINE")/../lib/external/D3DMetal.framework/Versions/A/Resources"
default WINMAC_MSC_LIB "$framework/libmetalirconverter.dylib"
default DXC_LIB "$framework/libdxcompiler.dylib"
default WINMAC_HELPER_DXC "$install/runtime/dxc-d3dmetal"

# Identical rendering and content defaults for all four modes. The same
# settings.ini, save and prefix are used for manual comparisons.
default RAYS 0
default WINMAC_UPSCALER_MODE quality
default WINMAC_CROWD_DENSITY 1
default WINMAC_TRAFFIC_DENSITY 1
default WINMAC_DRAW_SCALE 1
default WINMAC_METALFX_FG 0
default WINMAC_KEYS ""
export WINMAC_DIAGNOSTICS=0
export WINMAC_GPU=metal BRIDGE_DIR=metal
unset WINMAC_SET

cpu=(WINMAC_METAL_RESERVE_WORKER WINMAC_METAL_RESIDENCY_SKIP_CLEAN
     WINMAC_METAL_ADAPTIVE_SWEEP WINMAC_METAL_REUSE_PINS WINMAC_METAL_DETACH_MERGE
     WINMAC_TRIM_DEFER WINMAC_UPLOAD_ASSIST WINMAC_PACKET_REUSE WINMAC_METAL_HEAP_ASSIST)
gpu=(WINMAC_METAL_AMBIENT_SIMD_GATHER WINMAC_MATMUL_25 WINMAC_MASK_27 WINMAC_LIGHTLIST_30
     WINMAC_METAL_AMBIENT_CACHED_GROUPS WINMAC_SHADOW_26 WINMAC_EXCHANGE_28)
presentation=(WINMAC_METALFX_FG_FALLBACK WINMAC_METALFX_FG_ADAPTIVE)

# Retain individual overrides in the profiles that enable each group.
# Explicit zeros keep the other groups comparable, including baseline switches
# that were already present upstream.
for option in "${cpu[@]}"; do
    case "$mode" in CPU|ALL) default "$option" 1 ;; *) export "$option=0" ;; esac
done
for option in "${gpu[@]}"; do
    case "$mode" in GPU|ALL) default "$option" 1 ;; *) export "$option=0" ;; esac
done
for option in "${presentation[@]}"; do
    case "$mode" in ALL) default "$option" 1 ;; *) default "$option" 0 ;; esac
done

variants=${WINMAC_EXPERIMENT_VARIANTS:-"$install/tmp/baby-integration"}
if [[ $WINMAC_LIGHTLIST_30 == 1 ]]; then
    default WINMAC_LIGHTLIST_DXIL "$variants/lighting.dxil"
    [[ $WINMAC_LIGHTLIST_DXIL == /* && -s $WINMAC_LIGHTLIST_DXIL ]] ||
        fail "Set WINMAC_LIGHTLIST_DXIL to the prepared absolute shader path, or explicitly disable WINMAC_LIGHTLIST_30."
fi
if [[ $WINMAC_EXCHANGE_28 == 1 ]]; then
    default WINMAC_EXCHANGE_DXIL "$variants/uniform.dxil"
    [[ $WINMAC_EXCHANGE_DXIL == /* && -s $WINMAC_EXCHANGE_DXIL ]] ||
        fail "Set WINMAC_EXCHANGE_DXIL to the prepared absolute shader path, or explicitly disable WINMAC_EXCHANGE_28."
fi

[[ -x $WINE && -r $WINMAC_MSC_LIB && -x $WINMAC_HELPER_DXC ]] ||
    fail "Expected installed CrossOver Wine, the Metal converter and the DXC wrapper under $install."
[[ -d $WINEPREFIX ]] || fail "Wine prefix not found at $WINEPREFIX."
[[ -s $CARGO_TARGET_DIR/x86_64-pc-windows-gnullvm/release/winmac.exe &&
   -s $build_root/target/metal/x86_64-unix/winmac_metal.so &&
   -s $build_root/target/metal/x86_64-windows/winmac_metal.dll ]] || fail "Missing runtime or bridge under $build_root/target."

if [[ ${1:-} == --check ]]; then
    printf '%s runtime: %s\n' "$mode" "$build_root"
    if title=$(installed_title); then
        printf 'Default title: %s\n' "$title"
    else
        printf 'Default title unavailable in %s/launch-repo\n' "$install"
    fi
    for option in "${cpu[@]}" "${gpu[@]}" "${presentation[@]}" WINMAC_METALFX_FG; do
        printf '%s=%s\n' "$option" "${!option}"
    done
    exit 0
fi
if [[ $# == 0 ]]; then
    title=$(installed_title) || fail "No default title found in $install/launch-repo. Supply the absolute path to your game executable."
    set -- "$title"
fi
[[ ${1:-} == /* && -f $1 ]] || fail "Supply the absolute path to your game executable."
default WINMAC_GAME_DIR "$(winpath "$(dirname "$1")")"
[[ $WINMAC_METAL_CACHE != /* ]] || mkdir -p "$WINMAC_METAL_CACHE"
exec "$build_root/tools/macos/repro-native.sh" "$@"
