#!/bin/bash
# Run after matrix_vectors.sh. Does not replay the GPU in audit mode.
set -euo pipefail
task=${1:-audit}
if [[ "$task" != audit && "$task" != run ]]; then exit 2; fi
for d in /var/run/com.apple.security.cryptexd/mnt/com.apple.MobileAsset.MetalToolchain-*/Metal.xctoolchain/usr/bin
do
    if "$d/metal-opt" --version | grep -q '32023.922.4'
    then export PATH="$d:$PATH" && break
    fi
done
metal-opt --version | grep '32023.922.4'
function vector_study() {
    local entry="$1"
    shift
    python3 "replay/scripts/matrix_${entry}.py" "$task" "$@"
}
for spec in 'pilot 1' 'sweep Sweep' 'edges Edges' 'timing Time'
do
    read -r label part <<< "$spec"
    vector_study vector_call vmetal2 "vone$part" "$label"
    vector_study vector_diag vdiag2 "diag$part" "$label"
done
vector_study vector_abi vdiag2 vstrictSweep sweep
vector_study vector_abi vdiag2 vstrictEdges edges
vector_study vector_abi vdiag2 vstrictSparse sparse
vector_study vector_abi vdiag2 vstrictViews views
vector_study vector_guard vg2 vgpilot pilot
vector_study vector_guard vg2 vgSparse sparse
vector_study vector_guard vg2 vgViews views
vector_study vector_guard vg2 vgTime timing
vector_study vector_short vg2 vsPilot pilot
vector_study vector_short vg2 vsCheck check
vector_study vector_short vg2 vsTime time
for length in 32 128 256
do
    vector_study vector_schedule "vsBatch$length" "$length" 0 0 -1 2
done
vector_study vector_schedule vsBatchRev 128 0 1 -1 2
vector_study vector_schedule vsBatchSync 128 1 0 -1 2
vector_study vector_model vm1
vector_study vector_stress vg2 vse1
vector_study vector_signed vsign1 signStress stress
vector_study vector_signed vsign1 signSparse sparse
vector_study vector_signed vsign1 signViews views
vector_study vector_signed vsign1 signBatch batch
vector_study vector_model vm2 signBatch
vector_study vector_later laterPlain 0
vector_study vector_later laterNegative 18
