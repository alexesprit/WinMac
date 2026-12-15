#!/bin/bash
# Reuse retained Gather hosts, CPU walks and signed-view compiler.
set -euo pipefail
mode=${1:-audit}
case $mode in audit|run) ;; *) exit 2 ;; esac
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
python3 msc/scripts/sign_build.py audit install join
for step in emit msc direct check native device summary; do
    python3 msc/scripts/sign_gather.py "$mode" "$step"
done
for step in build emit msc direct native device summary; do
    python3 msc/scripts/sign_choose.py "$mode" "$step"
done
python3 msc/scripts/sign_metadata.py "$mode"
echo 'Checked two sets of complete Gather comparisons and the corresponding AIR pointer and metadata records.'
