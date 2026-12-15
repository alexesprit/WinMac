#!/bin/bash
# Use run on empty output only, after generating mem_bind's multi-buffer host.
set -euo pipefail
operation=${1:-audit}
[[ "$operation" == audit || "$operation" == run ]]
unset BANK_UNORDERED
bank_check() {
    local module="$1"
    shift
    python3 "agx/scripts/bank_$module.py" "$operation" "$@"
}
bank_check case first
bank_check split
bank_check time build
bank_check time common 1024
bank_check time common 4096
bank_check air host create
bank_check lib
bank_check ablate build
bank_check ablate 4096
bank_check hold msl prepare native time
bank_check isolate build 4096
bank_check shape
bank_check heap host pilot extra
bank_check nested build control 4096
echo 'Verified the scalar, packed, imported and indirect input experiments.'
