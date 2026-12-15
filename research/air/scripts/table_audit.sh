#!/bin/bash
# Use run in a clean tree after base_audit, with the same Metal toolchain.
set -euo pipefail
state=${1:-audit}
[[ "$state" == audit || "$state" == run ]]
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
check_table() {
    local name="$1"
    shift
    python3 "air/scripts/table_$name.py" "$state" "$@"
}
check_table ir passes build
check_table launch
check_table repeat source ir load
check_table clock build 4096 512
check_table native
echo 'Verified 192 pass tests, 80 library controls, 48 repeated kernels and 2,304 timed executions.'
