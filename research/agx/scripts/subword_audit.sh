#!/bin/bash
# Run under bash with Apple Metal tools on PATH. Default rechecks saved files.
set -eu
cd "$(dirname "$0")/../.."
j=agx/scripts
mode=${1:-audit}
case "$mode" in
    run|audit) ;;
    *) exit 2 ;;
esac
probe() {
    local name="$1"
    shift
    python3 "$j/subword$name.py" "$mode" "$@"
}
probe "" half byte
if [ "$mode" = run ]; then python3 "$j/subword_fields.py" freeze; fi
probe "" held
python3 "$j/subword_fields.py" audit
probe _swap
probe _live
probe _pairs pilot
probe _check prior fresh
probe _template
if [ "$mode" = run ]; then python3 "$j/subword_hold.py" freeze; fi
probe _hold low high short
probe _cross pilot
if [ "$mode" = run ]; then python3 "$j/subword_span.py" plan; fi
probe _span
probe _ir
probe _upper pilot
probe _upper rest
probe _scan check controls originals retained
python3 "$j/subword_report.py"
