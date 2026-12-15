#!/bin/bash
set -eu
xcrun clang -O2 -fobjc-arc -framework Foundation -framework Metal air/src/texels.m -o air/artifacts/texels
for policy in fast safe; do
    name=air/artifacts/texels-$policy
    metal -mmacosx-version-min=15.0 -fmetal-math-mode="$policy" -c air/src/texels.metal -o "$name.air"
    metal-opt -S "$name.air" -o "$name.ll"
    metallib "$name.air" -o "$name.metallib"
    air/artifacts/texels "$name.metallib" "air/raw/texels-$policy.bin"
done
python3 air/scripts/texels.py
