#!/bin/bash
# Run after matrix_recognition.sh. Does not replay the GPU in audit mode.
set -euo pipefail
task=${1:-audit}
if [[ "$task" != audit && "$task" != run ]]; then exit 2; fi
for d in /var/run/com.apple.security.cryptexd/mnt/com.apple.MobileAsset.MetalToolchain-*/Metal.xctoolchain/usr/bin
do
    if "$d/metal-opt" --version | grep -q '32023.922.4'
    then export PATH="$d:$PATH" && break
    fi
done
metal-opt --version | grep '32023.922.4'
python3 replay/scripts/matrix_sharing.py "$task"
python3 replay/scripts/matrix_gram.py "$task"
python3 replay/scripts/matrix_fixtures.py "$task" cases1 libraries
python3 replay/scripts/matrix_gram_air.py "$task"
python3 replay/scripts/matrix_fp32.py "$task" gram2
python3 replay/scripts/matrix_gram_cost.py "$task" cost1 measure
