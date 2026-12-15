#!/bin/bash
# Run in research/. Read-only verification is the default.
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
matrix_study() {
    local name="$1"
    shift
    python3 "replay/scripts/matrix_${name}.py" "$task" "$@"
}
matrix_study survey
matrix_study reach
matrix_study context context
matrix_study context graphs
matrix_study build lane laneB
matrix_study build gpu v2
matrix_study device build fixture
matrix_study device build midpoint
for k in pilot all stressDense split timing
do matrix_study device v2 "$k"
done
matrix_study rates timing
matrix_study sequence build
matrix_study sequence dock v2 0 2 30 0
matrix_study sequence reverse v2 0 2 30 1
matrix_study sequence floats v2 1 2 30 0
