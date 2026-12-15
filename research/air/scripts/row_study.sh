#!/bin/bash
# Use an empty loop/row tree for a new execution. Default reads and verifies existing records.
set -euo pipefail
mode=${1:-audit}
[[ "$mode" == audit || "$mode" == run ]]
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
j=air/scripts
for script in row_case row_plan; do
    python3 "$j/$script.py" "$mode" build
    python3 "$j/$script.py" "$mode" native
done
python3 "$j/loop_admit.py" "$mode" first lit.fade.1 early.fade.4 late.fade.4 lit.tag.4 lit.fade.6
python3 "$j/row_test.py" "$mode" probe
python3 "$j/row_test.py" "$mode" intact
python3 "$j/row_singles.py" "$mode" build native compare
python3 "$j/row_dom.py" "$mode" build native check
python3 "$j/row_verify.py" "$mode"
echo "Verified row placement, reduction controls, traces and GPU results."
