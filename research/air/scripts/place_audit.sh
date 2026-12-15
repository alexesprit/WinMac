#!/bin/bash
# Run from research/ after the retained RT, FAMILY, EXP and prefix-panel experiments.
set -euo pipefail
task=${1:-audit}
[[ "$task" == run || "$task" == audit ]]
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
place_check() {
    local module="$1"
    shift
    python3 "air/scripts/place_$module.py" "$task" "$@"
}
air/scripts/py air/scripts/place_reject.py "$task"
place_check panel pilot build native
place_check panel family build native
place_check device gather 5 2 3 4
place_check device 8c99 lit-uneven lit-off early-uneven
place_check grid build
place_check grid 1
place_check grid 8
place_check duplicate msc heap 8
place_check duplicate msc heap 1
place_check split build
place_check split reflect
place_check split 1
for group in primary other; do
    place_check depth cpu "$group"
    place_check depth gpu "$group"
done
place_check bind build
place_check bind 1
place_check bind 8
place_check report
echo 'Verified outer AIR binding changes, native matches, complete Gather and Resolve comparisons and interval replay.'
