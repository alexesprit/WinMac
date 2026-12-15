#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
python3 rt/scripts/sparse_grid.py audit 776d-0-0 87df-1-1 84ea-0-1
python3 rt/scripts/sparse_tiles.py audit
python3 rt/scripts/sparse_dispatch.py audit 776d-0-0-msc 87df-1-1-direct 84ea-0-1-msc
