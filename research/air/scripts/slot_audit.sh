#!/bin/bash
set -eu
cd "$(dirname "$0")"/../..
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
mode=${1:-audit}
case "$mode" in run|audit) ;; *) exit 2 ;; esac
function check_step {
    local script=$1
    shift
    python3 "air/scripts/slot_$script.py" "$mode" "$@"
}
check_step lighting
check_step native lighting
check_step host
check_step run pilot first second
check_step static
check_step native static
check_step more static msc 88
check_step order build native check
check_step more list slots 16
check_step evidence
