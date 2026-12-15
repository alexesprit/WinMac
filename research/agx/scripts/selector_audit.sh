#!/bin/bash
set -eu
cd "$(dirname "$0")"/../..
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
mode=${1:-audit}
case "$mode" in audit|run) ;; *) exit 2 ;; esac
function selector_step {
    local tool=$1
    shift
    python3 "agx/scripts/select_$tool.py" "$mode" "$@"
}
selector_step sample build
selector_step correct build cases
selector_step index
selector_step predict plan test
selector_step apply mask loader bits
selector_step modes
selector_step layout
selector_step context
selector_step follow
selector_step texture
selector_step joint plan test
selector_step texrun score loader rank
selector_step wide
selector_step high plan test bits
selector_step psos
selector_step icb
selector_step cross
selector_step position
selector_step posrun
selector_step check
selector_step screen synthetic msc
selector_step roles
echo 'PASS selector audit'
