#!/bin/bash
# From research/, audit saved execution evidence without a GPU. Run only on fresh output.
set -euo pipefail
mode=${1:-audit}
[[ "$mode" == run || "$mode" == audit ]]
memory_check() {
    local script="$1"
    shift
    python3 "agx/scripts/mem_$script.py" "$mode" "$@"
}
memory_check case build panel
memory_check constant
memory_check hold
memory_check fields
memory_check swap metadata prefix
memory_check far compile predict test
memory_check uniform
memory_check move_test predict test
memory_check bind build compile analyze
memory_check slot
memory_check rt
echo "Verified device and constant inputs, metadata donors, and RT archive records."
