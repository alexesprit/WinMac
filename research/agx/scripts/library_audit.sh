#!/bin/bash
set -eu
cd "$(dirname "$0")"/../..
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
mode=${1:-audit}
case "$mode" in audit|run) ;; *) exit 2 ;; esac
if [ "$#" -gt 0 ]; then shift; fi
if [ "$#" -eq 0 ]; then set -- selection samples census atomic literal relocation identifiers traces; fi
function run_step {
    local script=$1
    shift
    python3 "agx/scripts/$script.py" "$mode" "$@"
}
for group in "$@"; do
    case "$group" in
        selection)
            run_step library_path build first
            run_step library_priority controls pairs
            run_step library_reopen ;;
        samples)
            run_step sampler_probe build one two
            run_step sampler_loader loader stats
            run_step sampler_class test
            run_step sampler_versions host build test
            run_step sampler_mix host pilot
            run_step sampler_pair
            run_step sampler_reloc
            run_step sampler_single
            python3 agx/scripts/sampler_verify.py ;;
        census)
            run_step sampler_census plan dims
            run_step sampler_readback second reuse
            run_step sampler_census native
            run_step sampler_readback new ;;
        atomic)
            run_step sampler_atomic build test
            run_step sampler_buffer build test ;;
        literal)
            run_step literal_probe
            run_step literal_basis
            run_step literal_codec predict held verify ;;
        relocation)
            run_step sampler_active
            run_step sampler_link
            run_step sampler_score ;;
        identifiers)
            run_step sampler_values
            run_step sampler_output
            run_step sampler_ids build test
            run_step sampler_phases build test
            run_step sampler_cross_ids
            run_step literal_model
            run_step literal_component ;;
        traces)
            run_step sampler_trace strict build 0 126
            run_step sampler_trace swap 0 126
            run_step sampler_trace_scan ;;
        *) exit 2 ;;
    esac
done
