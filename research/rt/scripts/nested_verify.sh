#!/bin/sh
# No GPU. Inspect saved products, all snapshots and stage timestamps.
set -eu
cd "$(dirname "$0")/../.."
s=rt/scripts
python3 "$s/nested_emit.py" verify
python3 "$s/nested_series.py" calls native
for n in 1 256
do
    python3 "$s/nested_admit.py" audit "$n"
    python3 "$s/nested_panel.py" audit "$n"
done
python3 "$s/nested_audit.py" audit
python3 "$s/nested_results.py" audit
echo "Nested broadcast checks passed."

