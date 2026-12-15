#!/bin/bash
# Private study only. Run after the existing view and prefix panels are available.
set -euo pipefail
mode=${1:-audit}
case "$mode" in audit|run) ;; *) exit 2 ;; esac
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
j=msc/scripts
ledger=msc/raw/view
for target in main test; do
    if [[ $target == main ]]; then
        unit=sign_build.py
        action=install
        label=join
        stamp="$ledger/compiler-join.csv"
    else
        unit=sign_tests.py
        action=build
        label=initial
        stamp="$ledger/negative-compiler-initial.csv"
    fi
    use=$mode
    if [[ -f $stamp ]]; then use=audit; fi
    python3 "$j/$unit" "$use" "$action" "$label"
done
python3 "$j/sign_matrix.py" "$mode" variants panel off all
python3 "$j/sign_matrix.py" "$mode" negative pilot
python3 "$j/sign_keys.py" "$mode"
python3 "$j/sign_tests.py" "$mode" test panel
python3 "$j/sign_screen.py" "$mode"
for phase in msc direct verify native; do
    python3 "$j/sign_routes.py" "$mode" "$phase" panel both off all
done
for phase in delta build native; do
    python3 "$j/sign_cleanup.py" "$mode" "$phase"
done
for series in factor location; do
    labels=(lit-uneven)
    if [[ $series == factor ]]; then labels+=(late-uneven); fi
    python3 "$j/sign_device.py" "$mode" device "$series" panel "${labels[@]}"
    if [[ $series == factor ]]; then
        python3 "$j/sign_device.py" "$mode" summary "$series" pilot "${labels[@]}"
    fi
    python3 "$j/sign_device.py" "$mode" summary "$series" panel "${labels[@]}"
done
