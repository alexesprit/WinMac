#!/bin/bash
# Verify saved data without compiling or dispatching. Some derived summaries are regenerated.
set -eu
cd "$(dirname "$0")/../.."
j=direct/scripts
python3 "$j/writer_fixture.py" audit
python3 "$j/writer_results.py" audit
python3 "$j/writer_source.py" audit
air/scripts/py "$j/writer_raw.py" audit
python3 "$j/writer_final.py" audit
python3 "$j/writer_suite.py" build audit 131
python3 "$j/writer_suite.py" build audit 131 abi
python3 "$j/writer_suite.py" native audit 131
python3 "$j/writer_device.py" audit fresh join
python3 "$j/writer_pr.py" audit earlier mat hair
python3 "$j/writer_barriers.py" audit mat hair
python3 "$j/writer_shapes.py" audit pilot full reverse
for mode in formal from-ssa; do
    for group in gather resolve; do
        python3 "$j/writer_rt.py" audit "$mode" "$group"
    done
done
python3 "$j/writer_rt.py" audit from-ssa sibling
echo 'completed retained LLVM writer checks'
