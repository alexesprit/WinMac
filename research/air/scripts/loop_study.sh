#!/bin/bash
# From research/. Use audit on a populated tree. Run is for a new scratch output set.
set -euo pipefail
mode=${1:-audit}
[[ "$mode" == audit || "$mode" == run ]]
root=air/scripts
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
loop_step() {
    local name="$1"
    shift
    echo "$name $mode $*"
    python3 "$root/loop_$name.py" "$mode" "$@"
}
loop_step panel
loop_step archive
loop_step device both lit-uneven late-uneven
loop_step slice stock
python3 "$root/loop_cuts.py" build "$mode"
python3 "$root/loop_cuts.py" native "$mode"
loop_step causal lit-uneven early-uneven late-uneven
loop_step reach
loop_step admit old
loop_step admit first lit.fade.4
loop_step admit all lit.fade.4
loop_step live both lit.fade.4
loop_step live cuts lit.fade.4
loop_step observer
loop_step oemit emit
loop_step oemit convert
loop_step reads build
loop_step reads cpu
loop_step odevice build native gpu
loop_step traffic
echo "Verified loop panel and observers."
