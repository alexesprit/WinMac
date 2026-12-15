#!/bin/bash
# Recompute the controls and recheck retained libraries, strict archive fingerprints,
# dispatch metadata, host reference hashes, raw buffers and summaries, without a GPU.
set -eu
cd "$(dirname "$0")/../.."
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
j=direct/scripts
for name in case native prologue fold order pointer views oldloop; do
    air/scripts/py "$j/attr_$name.py" audit
done
air/scripts/py "$j/attr_groups.py" audit groups
for variant in symbols split; do
    air/scripts/py "$j/attr_symbols.py" audit "$variant"
done
for panel in control loop fold groups block symbols split pointer map oldloop; do
    python3 "$j/attr_capture.py" audit "$panel"
done
for panel in replay transfer rt view_rt summary; do
    python3 "$j/attr_$panel.py" audit
done
echo "Completed all saved AIR attribute comparisons"
