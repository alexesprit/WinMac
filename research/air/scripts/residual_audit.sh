#!/bin/bash
# From research/. Select the archived generation of the Apple writer first.
set -eu
python3 msc/scripts/residual_trace.py audit
python3 air/scripts/residual_pair.py audit build
python3 air/scripts/residual_pair.py audit 4
python3 air/scripts/residual_pair.py audit 1024 add sub mul
python3 air/scripts/residual_matrix.py audit build
for k in smoke edge forward back
do python3 air/scripts/residual_run.py audit $k
done
python3 air/scripts/residual_score.py audit
for k in build diag forward back
do python3 air/scripts/residual_shapes.py audit "$k"
done
python3 air/scripts/residual_weights.py audit forward
python3 air/scripts/residual_weights.py audit forward back
for k in one oneback
do python3 air/scripts/residual_shapes.py audit "$k"
done
python3 air/scripts/residual_weights.py audit one
python3 air/scripts/residual_weights.py audit one oneback
python3 air/scripts/residual_check.py
