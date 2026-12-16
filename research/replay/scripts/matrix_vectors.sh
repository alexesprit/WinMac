#!/bin/bash
# Run after matrix_secondary.sh. Does not replay the GPU in audit mode.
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
python3 replay/scripts/matrix_vector_grid.py "$task"
python3 replay/scripts/matrix_vectors.py "$task" vec1 pilot
python3 replay/scripts/matrix_vectors.py "$task" vec2 views
python3 replay/scripts/matrix_vector_order.py "$task" vecorder1 vec1 vec2
python3 replay/scripts/matrix_vector_trunc.py "$task" trim1 vec1 vec2
python3 replay/scripts/matrix_wave_tree.py "$task" vectorTree1
python3 replay/scripts/matrix_vector_capture.py "$task" vcap1 vec3
python3 replay/scripts/matrix_vector_rdna.py "$task" vsource1 vec3
