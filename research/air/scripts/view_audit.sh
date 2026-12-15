#!/bin/bash
# From research/. "audit" rechecks the retained results and never submits to Metal.
set -euo pipefail
mode=${1:-audit}
case "$mode" in audit|run) ;; *) exit 2 ;; esac
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
dir=air/scripts
labels=(lit-uneven late-uneven lit.fade.4)
python3 "$dir/view_inputs.py" "$mode" panel
python3 "$dir/view_negative.py" "$mode"
python3 "$dir/view_build.py" "$mode" panel clean all
python3 "$dir/view_build.py" "$mode" pilot read write
python3 "$dir/view_native.py" "$mode" panel clean all
python3 "$dir/view_native.py" "$mode" pilot read write
for from in clean orig; do
    python3 "$dir/view_device.py" "$mode" panel "$from" all "${labels[@]}"
done
python3 "$dir/view_split.py" "$mode" pilot "${labels[@]}"
python3 "$dir/view_summary.py" "$mode"
