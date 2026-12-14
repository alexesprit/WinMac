#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
python3 replay/scripts/edges.py
for mode in guard select unsafe; do
  python3 replay/scripts/run.py "edge-$mode" current "current-$mode" 4 layout-edge-{initial,multiply,add,random,zero} > "replay/raw/edge-$mode.log"
  grep -E 'exit|candidate vs_dxil' "replay/raw/edge-$mode.log"
done
