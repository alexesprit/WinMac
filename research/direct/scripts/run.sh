#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
(cd direct && cargo run --bin air-slice --offline --target-dir artifacts/cargo >artifacts/body.ll 2>raw/rust.log)
air/scripts/py direct/scripts/emit.py direct/artifacts/body.ll direct/artifacts/c
air/scripts/py air/scripts/transform.py air/artifacts/uint-base.dxil.metallib air/artifacts/b fold
cp msc/src/ref.metal msc/artifacts/
msc/artifacts/run air/artifacts/{uint-base.dxil,b}.metallib direct/artifacts/c.metallib msc/artifacts/ref.metal > msc/raw/four.csv
agx/scripts/extract air/artifacts/{uint-base.dxil,b}.metallib.archive direct/artifacts/c.metallib.archive msc/artifacts/ref.metal.archive
python3 msc/scripts/summary.py msc/raw/four.csv
