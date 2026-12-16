#!/bin/bash
# Precondition is the components and admission packs and local Rust compiler.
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
python3 replay/scripts/matrix_descriptors.py "$task" de1 metadata
python3 replay/scripts/matrix_descriptors.py "$task" de1 build
python3 replay/scripts/matrix_descriptors.py "$task" de1 taggedI 0 2 32 0
python3 replay/scripts/matrix_descriptors.py "$task" de1 taggedF 1 2 32 1
python3 replay/scripts/matrix_rebind.py "$task" de1 build
python3 replay/scripts/matrix_rebind.py "$task" de1 rebind
python3 replay/scripts/matrix_acceptance.py "$task" de1 build
python3 replay/scripts/matrix_acceptance.py "$task" de1 acceptI 0 2 32 0
python3 replay/scripts/matrix_acceptance.py "$task" de1 acceptF 1 2 32 1
