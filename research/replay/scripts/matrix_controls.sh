#!/bin/bash
# Run after matrix_hardware.sh. Does not replay the GPU in audit mode.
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
study_controls() {
    python3 replay/scripts/matrix_controls.py "$task" c1 "$@"
}
for label in build pilotControl allControl splitControl stressControl timingControl
do study_controls "$label"
done
study_controls dockControl 0 2 30 0
study_controls revControl 0 2 30 1
study_controls floatControl 1 2 30 1
study_controls freeControl 0 0 30 0
study_controls strictControl 0 1 30 1
