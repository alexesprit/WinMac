#!/bin/bash
# Run after the retained classification and placement matrices from research/.
set -euo pipefail
task=${1:-audit}
[[ "$task" == audit || "$task" == run ]]
run_matrix() {
    local module="$1"
    shift
    python3 "rt/scripts/indirect_$module.py" "$task" "$@"
}
for group in full part; do
    run_matrix place "$group" prepare
done
for arm in msc direct; do
    for rev in 0 1; do
        run_matrix place full "$arm" "$rev"
        run_matrix place part "$arm" "$rev"
        run_matrix fixed full "$arm" "$rev"
    done
    run_matrix many "$arm"
    run_matrix banks "$arm"
done
run_matrix summary panels queues
echo 'Verified indirect PSOs, active class streams, frozen permutations, expected images and queued comparisons.'
