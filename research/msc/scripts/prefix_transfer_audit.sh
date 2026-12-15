#!/bin/bash
# Host manifests and raw samples only. check7 refreshes derived results.csv.
set -eu
cd "$(dirname "$0")/../.."
j=msc/scripts
probes=(lit-uneven early-uneven late-uneven)
timed=("${probes[@]}" lit-off lit-two lit-eight)
pilot=("${timed[@]}" lit-uniform lit-once lit-nine lit-other)
python3 "$j/prefix_transfer.py" audit build "${probes[@]}"
python3 "$j/prefix_observe.py" audit build "${probes[@]}"
# Each sample checks the exact stored host row against a fresh
# interpretation of saved visits, inputs, handles and all buffer files.
python3 "$j/prefix_device.py" audit check "${pilot[@]}"
python3 "$j/prefix_device.py" audit time "${timed[@]}"
python3 "$j/prefix_effects.py" audit "${timed[@]}"
python3 "$j/prefix_adjust.py" audit
python3 "$j/prefix_phi.py" audit build measure
