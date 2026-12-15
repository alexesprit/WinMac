#!/bin/bash
# Audit only. No new GPU work. Include the result manifests for timing and ABI.
set -eu
cd "$(dirname "$0")/../.."
j=air/scripts
sizes=(32 64 96 124 128 144 192 224 248 256 320 416 512)
python3 "$j/upper_parents.py" audit
python3 "$j/upper_air.py" audit "${sizes[@]}"
python3 "$j/upper_device.py" audit "${sizes[@]}"
python3 "$j/upper_time.py" audit 512 320
python3 "$j/upper_large.py" audit 2048 vol,plain,free "${sizes[@]}"
python3 "$j/upper_large.py" audit 1536 free,plain "${sizes[@]}"
python3 "$j/upper_results.py" audit
python3 "$j/upper_census.py" audit
python3 "$j/upper_transfer.py" audit
python3 "$j/upper_native.py" audit
