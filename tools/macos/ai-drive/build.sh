#!/bin/sh
# Build against ViceHook's sdk/inc (commit in the research report).
set -eu
sdk=${1:?pass the SDK include directory}
out=${2:?pass a new output .asi path}
[ ! -e "$out" ] || { echo "output exists" >&2; exit 1; }
work=$(mktemp -d)
trap 'rm -f "$work/ViceHook.def" "$work/libViceHook.a"; rmdir "$work"' EXIT
cat > "$work/ViceHook.def" <<'DLL_DEF'
LIBRARY ViceHook.dll
EXPORTS
scriptRegister
scriptUnregister
scriptWait
getGameVersion
nativeInit
nativePush64
nativeCall
nativeExists
spawnVehicle
DLL_DEF
x86_64-w64-mingw32-dlltool -d "$work/ViceHook.def" -l "$work/libViceHook.a"
x86_64-w64-mingw32-g++ -std=c++17 -O2 -shared -static -I"$sdk" \
    "$(dirname "$0")/drive.cpp" -L"$work" -lViceHook -o "$out"
