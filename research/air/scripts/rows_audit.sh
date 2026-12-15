#!/bin/bash
# Run from research with the Metal toolchain on PATH. No GPU work.
set -eu
python3 air/scripts/rows_model.py audit
python3 air/scripts/rows_build.py audit
python3 air/scripts/rows_tail.py build audit
python3 air/scripts/rows_windows.py build audit
python3 air/scripts/rows_check.py audit
python3 air/scripts/rows_tail.py audit edge single all8 r9 r64
python3 air/scripts/rows_hist.py recheck
python3 air/scripts/rows_windows.py audit single all8 r9 r64
python3 air/scripts/rows_hold.py audit
python3 air/scripts/rows_hist.py recheck hold-{inactive,tiny,mid,past,rare,uneven}-fwd
