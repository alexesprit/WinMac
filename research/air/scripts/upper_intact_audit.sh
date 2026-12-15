#!/bin/bash
# After the archive and synthetic-check audit. No device access required.
set -eu
cd "$(dirname "$0")/../.."
j=air/scripts
python3 "$j/upper_hair.py" audit sole-0 sole-1 all-0 all-1
python3 "$j/upper_resolve.py" audit all
python3 "$j/upper_gather.py" audit 2 3 4 5
python3 "$j/upper_reached.py" audit
python3 "$j/upper_pair.py" audit all
python3 "$j/upper_rollup.py" audit
