#!/bin/bash
# Saved inputs only. The existing replay check refreshes derived results.csv.
set -eu
cd "$(dirname "$0")/../.."
j=msc/scripts
python3 "$j/prefix_middle.py" audit census
python3 "$j/prefix_checks.py" audit probes
python3 "$j/prefix_domain.py" audit special-0 index-0 match-0 special-7 index-7 match-7 scale-0 scale-7
python3 "$j/prefix_paths.py" audit host
python3 "$j/prefix_paths.py" audit gpu
python3 "$j/prefix_checks.py" audit words
python3 "$j/prefix_watch.py" audit
for p in word fold; do
    python3 "$j/prefix_wemit.py" audit emit "$p"
    python3 "$j/prefix_wdevice.py" audit "$p"
    python3 "$j/prefix_wverify.py" audit "$p"
done
python3 "$j/prefix_sequence.py" audit build
python3 "$j/prefix_sequence.py" audit emit
python3 "$j/prefix_odevice.py" audit
