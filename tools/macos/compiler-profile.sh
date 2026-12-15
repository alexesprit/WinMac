#!/bin/sh
# Run an existing benchmark or launcher with one isolated compiler configuration.
set -eu

usage() {
    echo "usage: $0 {baseline|direct-air|rne|fp16|lds|scratch|ballots|waterfall|width|local-mask|nested-first|all|wave64|all-no-waterfall} command [args ...]" >&2
    exit 2
}

[ "$#" -ge 2 ] || usage
profile=$1
shift

export WINMAC_NATIVE_F16_RNE=0
export WINMAC_F16_NAN_REPAIR_ELISION=0
export WINMAC_LDS_BOUNDS_ELISION=0
export WINMAC_WAVE64_SCRATCH_COLORING=0
export WINMAC_WAVE64_BALLOT_REUSE=0
export WINMAC_GUARDED_TEXTURE_WATERFALL=0
export WINMAC_TEXTURE_WIDTH_WATERFALL=0
export WINMAC_LOCAL_MASK_TRAVERSAL=0
export WINMAC_NESTED_FIRST_LANE_TRAVERSAL=0

case "$profile" in
    baseline) ;;
    direct-air)
        export WINMAC_TEXTURE_WIDTH_WATERFALL=1 WINMAC_GUARDED_TEXTURE_WATERFALL=1
        export WINMAC_F16_NAN_REPAIR_ELISION=1 WINMAC_LDS_BOUNDS_ELISION=1
        export WINMAC_WAVE64_SCRATCH_COLORING=1 WINMAC_WAVE64_BALLOT_REUSE=1
        ;;
    rne) export WINMAC_NATIVE_F16_RNE=1 ;;
    fp16) export WINMAC_F16_NAN_REPAIR_ELISION=1 ;;
    lds) export WINMAC_LDS_BOUNDS_ELISION=1 ;;
    scratch) export WINMAC_WAVE64_SCRATCH_COLORING=1 ;;
    ballots) export WINMAC_WAVE64_BALLOT_REUSE=1 ;;
    waterfall) export WINMAC_GUARDED_TEXTURE_WATERFALL=1 ;;
    width) export WINMAC_TEXTURE_WIDTH_WATERFALL=1 ;;
    local-mask) export WINMAC_LOCAL_MASK_TRAVERSAL=1 ;;
    nested-first) export WINMAC_NESTED_FIRST_LANE_TRAVERSAL=1 ;;
    wave64)
        export WINMAC_WAVE64_SCRATCH_COLORING=1
        export WINMAC_WAVE64_BALLOT_REUSE=1
        ;;
    all|all-no-waterfall)
        export WINMAC_TEXTURE_WIDTH_WATERFALL=1
        export WINMAC_LOCAL_MASK_TRAVERSAL=1
        export WINMAC_NESTED_FIRST_LANE_TRAVERSAL=1
        export WINMAC_F16_NAN_REPAIR_ELISION=1
        export WINMAC_LDS_BOUNDS_ELISION=1
        export WINMAC_WAVE64_SCRATCH_COLORING=1
        export WINMAC_WAVE64_BALLOT_REUSE=1
        if [ "$profile" = all ]; then
            export WINMAC_GUARDED_TEXTURE_WATERFALL=1
        fi
        ;;
    *) usage ;;
esac

exec "$@"
