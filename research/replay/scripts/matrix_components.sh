#!/bin/bash
# Precondition is the grid pack with the historical scale and ablation records.
set -euo pipefail
task=${1:-audit}
case "$task" in audit|run) ;; *) exit 2 ;; esac
for d in /var/run/com.apple.security.cryptexd/mnt/com.apple.MobileAsset.MetalToolchain-*/Metal.xctoolchain/usr/bin
do
    if "$d/metal-opt" --version | grep -q '32023.922.4'
    then export PATH="$d:$PATH" && break
    fi
done
metal-opt --version | grep '32023.922.4'
python3 replay/scripts/matrix_components.py "$task" co1 build
python3 replay/scripts/matrix_components.py "$task" co1 pilotCo
python3 replay/scripts/matrix_components.py "$task" co1 dockCo 0 2 32 0
python3 replay/scripts/matrix_components.py "$task" co1 timingCo
python3 replay/scripts/matrix_components.py "$task" co1 stressCo
python3 replay/scripts/matrix_windows.py "$task"
