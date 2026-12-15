#!/bin/bash
# From research. Existing local outputs only. check7 refreshes derived results.csv.
set -eu
cd rt/scripts
python3 coeff_cases.py audit
python3 coeff_fixture.py audit 1
python3 coeff_fixture.py audit 256
python3 coeff_scan.py audit
python3 coeff_screen.py audit
python3 coeff_screen.py audit eq
python3 coeff_tests.py audit
python3 coeff_compile.py audit
python3 coeff_device.py audit eight mixed
python3 coeff_join.py build audit
python3 coeff_join.py check audit
python3 coeff_time.py audit
python3 coeff_join.py audit
python3 coeff_results.py audit
python3 coeff_early.py audit 1
python3 coeff_both.py audit 1
python3 coeff_both.py audit 256
python3 coeff_two_sites.py build audit
python3 coeff_two_sites.py audit 1
python3 coeff_two_sites.py audit 256
python3 coeff_rollup.py audit
