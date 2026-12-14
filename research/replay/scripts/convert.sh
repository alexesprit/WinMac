#!/bin/bash
set -eu
cd "$(dirname "$0")/../../.."
root=$PWD
work=$PWD/research/replay/artifacts
# Reuse PR58 converter compilation only. Validate rooted DXIL independently.
sed -n '/^{$/,/ -o "\$work\/convert"$/p' tools/macos/matmul-convert.sh | sed "s/data.length!=66612/data.length!=90564 \&\& data.length!=66612/" > "$work/compile.inc"
grep -q "data.length!=90564 &&" "$work/compile.inc"
source "$work/compile.inc"
export WINMAC_MSC_LIB="$HOME/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib"
"$work/convert" "$work/current.metallib" < "$work/current.dxil"
