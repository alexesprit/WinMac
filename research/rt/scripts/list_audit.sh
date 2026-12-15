#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
for study in list_order list_targets
do
    python3 "rt/scripts/$study.py" audit 776d-0-0-msc 87df-1-1-direct 84ea-0-1-msc
done
