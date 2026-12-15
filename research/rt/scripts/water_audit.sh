#!/bin/sh
# Read the saved CPU and device files. Regenerates summary tables only.
set -eu
cd "$(dirname "$0")/../.."
s=rt/scripts
python3 "$s/water_survey.py" check
python3 "$s/water_series.py" verify
python3 "$s/water_rerun.py" audit
python3 "$s/water_archive.py" ir audit
python3 "$s/water_cases.py" audit 1
python3 "$s/water_cases.py" audit 256
python3 "$s/water_runs.py" control audit
python3 "$s/water_runs.py" audit
python3 "$s/water_final.py" audit
python3 "$s/water_final.py" report
python3 "$s/water_paths.py" check audit review
python3 "$s/water_edges.py"
echo "Width audit passed."
