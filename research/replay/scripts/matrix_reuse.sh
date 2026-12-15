#!/bin/bash
# Requires matrix_hardware.sh and matrix_controls.sh. Omit run for read-only checks.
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
reuse_study() {
    local name="$1"
    shift
    python3 "replay/scripts/matrix_${name}.py" "$task" "$@"
}
reuse_study reuse b2 build
reuse_study reuse b2 pilotReuse
reuse_study version b3 26.2
for label in pilotReuseB allReuse splitReuse stressReuse timingReuse
do reuse_study reuse b3 "$label"
done
reuse_study reuse b3 dockReuse 0 2 30 0
reuse_study reuse b3 revReuse 0 2 30 1
reuse_study coordinates probe
