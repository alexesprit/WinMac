#!/bin/bash
# From research/ after the row-panel tests. Read-only verification by default.
set -euo pipefail
mode=${1:-audit}
[[ "$mode" == run || "$mode" == audit ]]
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
mark() {
    local stage="$1"
    shift
    python3 "air/scripts/mark_$stage.py" "$mode" "$@"
}
for arm in intact probe; do
    mark row "$arm" build
    mark row "$arm" native
done
mark cpu
mark trace
mark device marks
mark shapes build intact probe
mark shapes cpu
mark shapes native intact probe
mark shapes gpu
mark hint probe intact
mark layout
echo 'Verified row intervention traces, hint controls, strict archives and device output.'

