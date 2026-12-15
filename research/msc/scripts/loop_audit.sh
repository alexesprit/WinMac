#!/bin/sh
# Existing output required. Uses the original paths in the replay manifests.
set -eu
cd "$(dirname "$0")/../.."
for step in dxil check validator device tile census modules matrix replay shapes
do
    python3 "msc/scripts/loop_$step.py" audit
done
