#!/bin/bash
# Run inside research/. Inputs come from matrix_reuse.sh and matrix_vector_device.sh.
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
matrix_capture() {
    local name="$1"
    shift
    python3 "agx/scripts/matrix_${name}.py" "$task" "$@"
}
matrix_capture native bodies1
matrix_capture probe ladder2 pilot
matrix_capture probe ladder2 full
matrix_capture exchange flip1
matrix_capture round round1
matrix_capture pair pair1
for kind in sg mp
do
    matrix_capture mixed "mix${kind}1" "$kind" run
    matrix_capture mixed "mix${kind}1" "$kind" swap
done
matrix_capture subtile tile1
matrix_capture regions regions1
