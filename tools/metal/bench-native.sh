#!/bin/bash
# Run authored shader benchmarks without launching the title.
set -euo pipefail

root=$(cd "$(dirname "$0")/../.." && pwd)
src="$root/tools/metal/native-bench"
output=""
quick=0
batch_short=0
fixed_warmup=0
warmup_timeout=""
usage() {
    echo "Usage: $0 [--quick] [--batch-short] [--output PATH] [--warmup-timeout SECONDS | --fixed-warmup]"
    echo "Full runs default to a 0.35 second warm-up timeout per case. Quick runs use fixed warm-up."
    echo "--batch-short also measures eight dispatches per command buffer for baselines at or below 50 µs."
    echo "Default output: bench-logs/metal-native-<chip>-<UTC timestamp>.json"
    echo "Set MSC_LIB to override Apple Metal Shader Converter discovery."
}
fail() { echo "$*" >&2; exit 1; }
while (( $# )); do
    case "$1" in
        --quick) quick=1; shift ;;
        --batch-short) batch_short=1; shift ;;
        --fixed-warmup) fixed_warmup=1; shift ;;
        --warmup-timeout)
            (( $# >= 2 )) && [[ "$2" =~ ^[0-9]+([.][0-9]+)?$ && "$2" =~ [1-9] ]] ||
                fail "--warmup-timeout needs a positive number of seconds"
            warmup_timeout=$2
            shift 2
            ;;
        --output)
            (( $# >= 2 )) && [[ -n "$2" && "$2" != --* ]] || fail "--output needs a path"
            output=$2
            shift 2
            ;;
        --help|-h) usage; exit 0 ;;
        *) usage >&2; fail "Unknown argument: $1" ;;
    esac
done
if (( fixed_warmup )) && [[ -n "$warmup_timeout" ]]; then
    fail "Choose either --fixed-warmup or --warmup-timeout."
fi
if [[ -z "$warmup_timeout" ]]; then
    if (( quick || fixed_warmup )); then warmup_timeout=0; else warmup_timeout=0.35; fi
fi
[[ $(uname -s) == Darwin ]] &&
    [[ $(uname -m) == arm64 || $(sysctl -n hw.optional.arm64 2>/dev/null || true) == 1 ]] ||
    fail "This benchmark requires an Apple Silicon Mac."
converter_help() {
    echo "Install the macOS Metal Shader Converter from https://developer.apple.com/metal/shader-converter/" >&2
    echo "Then rerun. For a custom install, set MSC_LIB=/path/to/libmetalirconverter.dylib." >&2
    exit 1
}
if [[ -z ${MSC_LIB:-} ]]; then
    resource="D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib"
    for candidate in "$root/target/wine-cx/lib/external/$resource" \
                     "$HOME/WinMac/runtime/wine-cx/lib/external/$resource" \
                     /usr/local/lib/libmetalirconverter.dylib; do
        if [[ -r "$candidate" ]]; then
            MSC_LIB=$candidate
            break
        fi
    done
fi
if [[ ! -f ${MSC_LIB:-} || ! -r "$MSC_LIB" ]]; then
    echo "Metal Shader Converter library not found${MSC_LIB:+ at $MSC_LIB}." >&2
    converter_help
fi
MSC_LIB="$(cd "$(dirname "$MSC_LIB")" && pwd)/$(basename "$MSC_LIB")"
export MSC_LIB
command -v cargo >/dev/null || fail "Rust and Cargo are required. Install rustup from https://rustup.rs/."
xcrun --find clang >/dev/null 2>&1 || fail "Xcode command-line tools are required. Run xcode-select --install."
arch_name=arm64
if ! lipo -verify_arch arm64 "$MSC_LIB"; then
    lipo -verify_arch x86_64 "$MSC_LIB" ||
        fail "MSC_LIB does not contain an arm64 or x86_64 Mach-O slice."
    arch -x86_64 /usr/bin/true 2>/dev/null ||
        fail "This converter needs Rosetta. Run softwareupdate --install-rosetta or use an arm64 converter."
    arch_name=x86_64
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
xcrun clang -arch "$arch_name" -fobjc-arc -O2 -fno-fast-math -ffp-contract=off \
    -framework Foundation -framework Metal "$src/bench.m" -o "$work/bench"
preflight=0
metal_device=$(arch "-$arch_name" "$work/bench" --preflight) || preflight=$?
if (( preflight == 1 )); then converter_help; fi
if (( preflight != 0 )); then exit "$preflight"; fi

BENCH_CPU_MODEL=$(sysctl -n machdep.cpu.brand_string 2>/dev/null || true)
if [[ -z "$output" ]]; then
    platform=$(printf '%s' "${BENCH_CPU_MODEL:-$metal_device}" |
        LC_ALL=C tr '[:upper:]' '[:lower:]' |
        LC_ALL=C sed -E 's/^apple[[:space:]]+//; s/[^a-z0-9]+/-/g; s/^-+//; s/-+$//')
    output="$root/bench-logs/metal-native-${platform:-apple-silicon}-$(date -u +%Y%m%dT%H%M%SZ).json"
fi

BENCH_CONVERTER_SHA256=$(shasum -a 256 "$MSC_LIB" | awk '{print $1}')
BENCH_CONVERTER_VERSION=""
# Report a CLI version only for the paired standalone install.
if [[ "$MSC_LIB" == /usr/local/lib/libmetalirconverter.dylib && -x /usr/local/bin/metal-shaderconverter ]]; then
    BENCH_CONVERTER_VERSION=$(/usr/local/bin/metal-shaderconverter --version 2>/dev/null | sed -n '1p' || true)
fi
BENCH_REVISION=$(git -C "$root" rev-parse HEAD)
BENCH_DIRTY=$(git -C "$root" status --porcelain)
BENCH_OS_VERSION=$(sw_vers -productVersion)
BENCH_OS_BUILD=$(sw_vers -buildVersion)
BENCH_ARCH="$arch_name"
BENCH_MPP_SKIP=""
export BENCH_CONVERTER_SHA256 BENCH_CONVERTER_VERSION BENCH_REVISION BENCH_DIRTY
export BENCH_CPU_MODEL BENCH_OS_VERSION BENCH_OS_BUILD BENCH_ARCH BENCH_MPP_SKIP
if ! (xcrun metal -std=metal4.0 -fno-fast-math -mmacosx-version-min=26.0 \
          -c "$src/matrix-mpp.metal" -o "$work/mpp.air" &&
      xcrun metallib "$work/mpp.air" -o "$work/mpp.metallib") >"$work/mpp.log" 2>&1; then
    BENCH_MPP_SKIP=$(cat "$work/mpp.log")
fi
(cd "$root" && WINMAC_F16_HOST=0 WINMAC_NATIVE_BENCH_DXIL="$work" \
    cargo test --locked -p winmac-shader --lib export_native_bench_fp16)
mkdir -p "$(dirname "$output")"
cat "$src/kernels.metal" "$src/representative.metal" >"$work/kernels.metal"
arch "-$arch_name" "$work/bench" "$work/kernels.metal" "$work" "$output" \
    "$quick" "$warmup_timeout" "$batch_short"
