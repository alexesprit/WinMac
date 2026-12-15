#!/bin/sh
# No device submission. Strict archive hashes, snapshots, fixture checks and models.
set -eu
cd "$(dirname "$0")/../.."
s=rt/scripts
python3 "$s/word_check.py" audit 1 all
python3 "$s/word_check.py" audit 256 focus
for order in check a b
do
    python3 "$s/word_replay.py" audit "$order"
done
python3 "$s/word_replay.py" summary
f="$s/word_forecast.py"
python3 "$f" plan
python3 "$f" cpu audit 1
python3 "$f" cpu audit 256
for order in check a b
do
    python3 "$f" audit "$order"
done
python3 "$f" summary
python3 "$s/word_repeat.py" audit
python3 "$s/word_clock.py"
echo "Word profiles verified."

