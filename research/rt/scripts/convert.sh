#!/bin/bash
set -eu
cd "$(dirname "$0")/../../.."
root=$PWD
work=$PWD/research/rt/artifacts
export WINMAC_MSC_LIB="$HOME/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib"
export DXC_LIB="${WINMAC_MSC_LIB%/*}/libdxcompiler.dylib"
sed -n '/^{$/,/ -o "\$work\/convert"$/p' tools/macos/matmul-convert.sh | sed 's/data.length!=66612/data.length!=71864 \&\& data.length!=71856 \&\& data.length!=108024 \&\& data.length!=519228 \&\& data.length!=66612/' > "$work/compile.inc"
source "$work/compile.inc"
xcrun clang++ -arch x86_64 -std=c++17 -O2 "$HOME/WinMac/reports/compiler-next/dump.cpp" -o "$work/dump"
cd research
rt/artifacts/dump rt/artifacts/*.dxil replay/artifacts/{current,A-hair}.dxil air/artifacts/uint-base.dxil
for f in rt/artifacts/*.dxil; do
  if [[ ! -e ${f%.dxil}.metallib ]]; then rt/artifacts/convert "${f%.dxil}.metallib" < "$f"; fi
  air/scripts/py air/scripts/transform.py "${f%.dxil}.metallib" "${f%.dxil}-typed" typed
done
