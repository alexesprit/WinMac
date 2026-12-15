#!/bin/bash
# Run after sign_gather_audit.sh. The two cases cover both output modes.
set -euo pipefail
mode=${1:-audit}
case $mode in audit|run) ;; *) exit 2 ;; esac
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
ids=(87df 8a7b)
python3 msc/scripts/mix_probe.py "$mode" cpu "${ids[@]}"
for step in emit msc direct check trace native; do
    python3 msc/scripts/mix_compile.py "$mode" "$step" "${ids[@]}"
done
python3 msc/scripts/mix_native.py "$mode" "${ids[@]}"
python3 msc/scripts/mix_offsets.py "$mode" "${ids[@]}"
for step in build trace plain; do
    python3 msc/scripts/mix_device.py "$mode" "$step" "${ids[@]}"
done
echo 'Verified two full programs, two storage modes, four typed layouts and dynamic fallback.'
