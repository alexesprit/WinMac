#!/bin/bash
# Read-only verification of the recorded specialization study from research/.
set -euo pipefail
tools=(/var/run/com.apple.security.cryptexd/mnt/com.apple.MobileAsset.MetalToolchain-v27.2.*/Metal.xctoolchain/usr/bin)
export PATH="${tools[0]}:$PATH"
metal-opt --version | grep -F 'Apple LLVM version 32023.922.4'
cd "$(dirname "$0")/../.."
ids=(87df 8a7b)
a=air/scripts
python3 "$a/fc_archive.py" audit "${ids[@]}"
python3 "$a/fc_reuse.py" audit "${ids[@]}"
python3 "$a/fc_saved.py" "${ids[@]}"
python3 "$a/fc_metal4.py" audit binary init
for phase in binary load script offline deploy; do
    python3 "$a/fc_metal4.py" audit "$phase" "${ids[@]}"
done
for phase in trace plain; do
    python3 "$a/fc_launch.py" audit "$phase" "${ids[@]}"
done
python3 "$a/fc_summary.py" audit "${ids[@]}"
for phase in prepare device;do
    python3 "$a/fc_cold.py" audit "$phase" 30144 "${ids[@]}"
done
python3 "$a/fc_versions.py" audit prepare "${ids[@]}"
python3 "$a/fc_compat.py" audit "${ids[@]}"
python3 "$a/fc_versions.py" audit capture "${ids[@]}"
python3 "$a/fc_stats.py" audit "${ids[@]}"
echo 'Specialization panel checks passed'
