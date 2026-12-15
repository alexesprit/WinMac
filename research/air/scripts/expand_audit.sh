#!/bin/bash
# Run after loop_study, row_study and mark_audit. Uses saved evidence by default.
set -euo pipefail
state=${1:-audit}
[[ "$state" == audit || "$state" == run ]]
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
expand_case() {
    local name="$1"
    shift
    python3 "air/scripts/expand_$name.py" "$state" "$@"
}
expand_case build plan once quad
expand_case native native once quad
expand_case native compare
expand_case summary native
expand_case device quad lit.fade.4
expand_case device once lit.fade.4 lit-uneven late-uneven
expand_case summary effects
echo 'Verified 40 program pairs, localized expansion controls, exact replay and paired timings.'
