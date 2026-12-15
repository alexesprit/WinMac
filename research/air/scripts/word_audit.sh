#!/bin/bash
# After view_audit.sh. A fresh run needs the local Resolve input set and GPU access.
set -euo pipefail
mode=${1:-audit}
subset=${2:-panel}
case "$mode" in audit|run) ;; *) exit 2 ;; esac
case "$subset" in pilot|panel) ;; *) exit 2 ;; esac
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
j=air/scripts
labels=(lit-uneven late-uneven)
python3 "$j/word_probe.py" "$mode" build
python3 "$j/word_probe.py" "$mode" device
python3 "$j/word_ir.py" "$mode" "$subset"
python3 "$j/word_controls.py" "$mode"
for action in build native; do
    python3 "$j/word_build.py" "$mode" "$action" "$subset"
done
for action in device summary; do
    python3 "$j/word_device.py" "$mode" "$action" pilot "${labels[@]}" lit.fade.4
done
if [[ $subset == panel ]]; then
    python3 "$j/word_device.py" "$mode" device rest "${labels[@]}"
    python3 "$j/word_device.py" "$mode" summary panel "${labels[@]}"
fi
if [[ $subset == panel ]]; then python3 "$j/word_analysis.py" "$mode"; fi
