#!/bin/bash
# Use run in a clean tree after mem_audit, bank_audit and expand_audit.
set -euo pipefail
state=${1:-audit}
[[ "$state" == audit || "$state" == run ]]
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
check_base() {
    local name="$1"
    shift
    python3 "agx/scripts/base_$name.py" "$state" "$@"
}
check_base case
check_base parse
check_base hold plan compile review
check_base verify
check_base indirect
check_base bar build inspect test
check_base alias
check_base rt
echo 'Verified sparse slot controls, direct and indirect substitutions, barrier controls and Resolve records.'
