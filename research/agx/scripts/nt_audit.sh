#!/bin/sh
# No compiler or GPU is needed to check retained results.
set -eu
cd "$(dirname "$0")/../.."
for probe in nt_align nt_direct nt_exceptions nt_flags nt_platform tt_prepare tt_device tt_isolate tt_identity tt_cache tt_lifetime tt_shapes tt_size
do
    echo "Auditing $probe"
    python3 "agx/scripts/$probe.py" audit
done
python3 agx/scripts/tt_size.py audit xy
