#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
j=agx/scripts
for group in arrays-small pressure-small arrays pressure; do python3 "$j/meta_trials.py" audit "$group"; done
python3 "$j/meta_validation.py" audit
for group in sample powers test; do python3 "$j/private.py" audit "$group"; done
python3 "$j/private_fields.py" audit
python3 "$j/private_swap.py" audit
for group in pilot round; do python3 "$j/spills.py" audit "$group"; done
python3 "$j/reuse.py" audit pilot
for group in pilot more; do python3 "$j/keep.py" audit "$group"; done
for group in controls originals retained; do python3 "$j/spill_view.py" "$group" audit; done
python3 "$j/meta_clock.py" audit normal 512
for group in normal pure free narrow; do python3 "$j/meta_pure.py" audit "$group" 512; done
python3 "$j/meta_pure.py" profile audit
python3 "$j/meta_check.py" audit
