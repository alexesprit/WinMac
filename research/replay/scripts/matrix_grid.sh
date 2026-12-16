#!/bin/bash
# Run after matrix_reversed.sh. Requires the MPP 26.2 coordinate study.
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
grid_study() {
    local study="$1"
    shift
    python3 "replay/scripts/matrix_${study}.py" "$task" "$@"
}
for field in build pilotGrid timingGrid stressGrid splitGrid
do grid_study grid g1 "$field"
done
grid_study grid g1 dockGrid 0 2 32 0
for field in build pilotEq timingEq stressEq splitEq
do grid_study equal eq2 "$field"
done
grid_study equal eq2 dockEq 0 2 36 0
grid_study equal eq2 revEq 1 2 36 1
for field in build pilotTT stressTT
do grid_study typed tt1 "$field"
done
grid_study typed tt1 dockTT 0 2 24 0
for field in build timingTC stressTC splitTC
do grid_study tensor_cases tt2 "$field"
done
grid_study grid_audit
