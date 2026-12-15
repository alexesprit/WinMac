#!/bin/bash
set -eu
cd "$(dirname "$0")"/../..
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
mode=${1:-audit}
case "$mode" in run|audit) ;; *) exit 2 ;; esac
air/scripts/py direct/scripts/light_slots.py "$mode"
python3 air/scripts/slot_native.py "$mode" direct
python3 air/scripts/slot_more.py "$mode" bound direct 96
air/scripts/py direct/scripts/light_slot_swap.py "$mode"
python3 air/scripts/slot_native.py "$mode" permutes
python3 direct/scripts/light_slot_check.py "$mode"
echo 'PASS direct sampler audit'
