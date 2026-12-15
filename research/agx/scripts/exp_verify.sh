#!/bin/sh
# Audit existing evidence without native compilation or dispatch.
set -eu
cd "$(dirname "$0")/../.."
s=agx/scripts
python3 "$s/exp_fit.py"
python3 "$s/exp_score.py" offline audit
python3 "$s/exp_score.py" runtime audit
python3 "$s/exp_metrics.py"
python3 "$s/exp_one.py" audit 1c4b fd46 ff6f 17af 5567 0452 cbf9 73ac 87bf 9f01
python3 "$s/exp_cfg.py"
python3 "$s/exp_group.py" audit fd46
python3 "$s/exp_fanin.py" audit
python3 "$s/exp_chunks.py" audit
python3 "$s/exp_sign.py" audit
python3 "$s/sign_controls.py" audit pilot other mix
python3 "$s/sign_test.py" audit pilot other mix
echo "Unary selector and signed execution checks passed."

