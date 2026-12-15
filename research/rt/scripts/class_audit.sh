#!/bin/sh
# Check retained shader graphs, standalone proofs, output blobs and paired timing data.
set -eu
cd "$(dirname "$0")/../.."
for study in class_graph class_atomic compute_census compute_more store_candidates class_compile class_holdout class_relation class_witness class_model class_device class_link class_indirect
do
    echo "Checking $study"
    python3 "rt/scripts/$study.py" audit
done
python3 rt/scripts/class_dispatch.py audit
