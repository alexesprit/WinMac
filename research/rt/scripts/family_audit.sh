#!/bin/sh
# Re-read recorded outputs without compiling or requesting a GPU.
set -eu
cd "$(dirname "$0")/../.."
for stage in screen check air reflect trial model controls device exp more typed
do
    echo "Checking $stage"
    python3 "rt/scripts/family_$stage.py" audit
done
