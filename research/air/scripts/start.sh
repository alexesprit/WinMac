#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
if ! test -d air/artifacts/py; then
  /usr/bin/python3 -m pip download --only-binary=:all: --no-deps llvmlite==0.43.0 -d air/artifacts
  /usr/bin/python3 -m zipfile -e air/artifacts/llvmlite-*.whl air/artifacts/py
fi
cp /tmp/winmac-apple10-experiments/probes/uint-base.dxil{,.metallib} air/artifacts/
for mode in scale typed; do air/scripts/py air/scripts/transform.py air/artifacts/uint-base.dxil.metallib air/artifacts/$mode $mode; done
xcrun clang -O2 -fobjc-arc -framework Foundation -framework Metal msc/src/run.m -o msc/artifacts/run
msc/artifacts/run air/artifacts/{uint-base.dxil,typed,scale}.metallib
agx/scripts/extract air/artifacts/{uint-base.dxil,typed,scale}.metallib.archive
