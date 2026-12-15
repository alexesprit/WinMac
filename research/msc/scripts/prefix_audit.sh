#!/bin/bash
# Saved outputs only. The existing check7 refreshes its derived results.csv files.
set -eu
cd "$(dirname "$0")/../.."
j=msc/scripts
python3 "$j/prefix_build.py" audit off scan checks eq uge all
python3 "$j/prefix_proof.py"
python3 "$j/prefix_panel.py" audit verify
python3 "$j/prefix_delta.py" audit
python3 "$j/prefix_controls.py" audit checks
python3 "$j/prefix_controls.py" audit profile
for n in 1 256; do
    python3 "$j/prefix_host.py" audit "$n"
    python3 "$j/prefix_gpu.py" audit "$n"
    python3 "$j/prefix_controls.py" audit host "$n"
    python3 "$j/prefix_placement.py" audit "$n"
done
python3 "$j/prefix_results.py" audit
python3 "$j/prefix_placement.py" audit results
python3 "$j/prefix_adjacent.py" audit
