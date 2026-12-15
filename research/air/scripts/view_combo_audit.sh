#!/bin/bash
# Use after view_audit.sh. Retains every ordered observation.
set -euo pipefail
mode=${1:-audit}
case "$mode" in audit|run) ;; *) exit 2 ;; esac
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
j=air/scripts
labels=(lit-uneven late-uneven)
for action in proof build native; do
    python3 "$j/view_combo.py" "$mode" "$action" panel
done
for series in factor unmodified; do
    python3 "$j/view_combo.py" "$mode" "$series" panel "${labels[@]}"
    if [[ $series == factor ]]; then
        python3 "$j/view_interaction.py" "$mode" "$series" pilot "${labels[@]}"
    fi
    python3 "$j/view_interaction.py" "$mode" "$series" panel "${labels[@]}"
done
