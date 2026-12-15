#!/bin/sh
# Local recheck. No active GPU or original shader source needed.
set -eu
cd "$(dirname "$0")/../.."
s=rt/scripts
python3 "$s/sibling_case.py" review
python3 "$s/sibling_early.py" audit
python3 "$s/sibling_sense.py" audit
python3 "$s/sibling_series.py" check
for kind in u32 early-u32 shared32
do
    for n in 1 256
    do
        python3 "$s/sibling_admit.py" audit all "$kind" "$n"
    done
done
python3 "$s/sibling_device.py" audit 8c99,6a20,2302,896c u32 1 probe
python3 "$s/sibling_summary.py" audit
echo "Sibling audit passed."
