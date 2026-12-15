#!/bin/bash
# Requires the inventory and source fixtures from matrix_hardware.sh,
# matrix_controls.sh and matrix_reuse.sh. Run in research/.
set -euo pipefail
task=${1:-audit}
if [[ "$task" != audit && "$task" != run ]]; then exit 2; fi
matrix_probe() {
    local name="$1"
    shift
    python3 "replay/scripts/matrix_${name}.py" "$task" "$@"
}
matrix_probe pattern
matrix_probe mutations
matrix_probe scan
matrix_probe missing extra1 run
matrix_probe geometry
matrix_probe stages graphics1 full
matrix_probe route route2 pilot
matrix_probe route route2 all
matrix_probe route_checks badRoute
matrix_probe padding padA
