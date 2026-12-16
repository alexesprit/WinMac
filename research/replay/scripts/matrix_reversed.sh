#!/bin/bash
# Prerequisites are the hardware, controls and reuse packs.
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
python3 replay/scripts/matrix_fused.py "$task" fused1 stressReuse all allReuse splitReuse
for trial in build pilotOrder stressOrder allOrder splitOrder timingOrder
do python3 replay/scripts/matrix_reversed.py "$task" order1 "$trial"
done
python3 replay/scripts/matrix_reversed.py "$task" order1 dockOrder 0 2 24 0
python3 replay/scripts/matrix_reversed.py "$task" order1 complementOrder 1 2 24 1
python3 replay/scripts/matrix_weight.py "$task" timingOrder
