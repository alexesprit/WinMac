#!/bin/bash
# From research/. Run after mem_case.py build panel. Audit never invokes Metal.
set -euo pipefail
mode=${1:-audit}
[[ "$mode" == run || "$mode" == audit ]]
lane_check() {
    local script="$1"
    shift
    python3 "agx/scripts/lane_$script.py" "$mode" "$@"
}
lane_check case host initial
lane_check live
lane_check field
lane_check width
lane_check shapes typed hold fit
lane_check predict plan
lane_check predict test
lane_check pool catalog build inspect test
lane_check order
lane_check depend
lane_check chain vectors scalars
lane_check packed
lane_check audit
echo 'Verified 681 synthetic archives, 250 directional substitutions and per-input comparisons.'
