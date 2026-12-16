#!/bin/bash
# Run after matrix_components.sh. Includes CPU oracles and saved GPU readback.
set -euo pipefail
task=${1:-audit}
case "$task" in audit|run) ;; *) exit 2 ;; esac
python3 replay/scripts/matrix_normals.py "$task" n2 normal I 0
python3 replay/scripts/matrix_normals.py "$task" n2 normal F 1
python3 replay/scripts/matrix_normals.py "$task" n2 special I 1
python3 replay/scripts/matrix_normals.py "$task" n2 special S 1
python3 replay/scripts/matrix_divergence.py "$task" n2
