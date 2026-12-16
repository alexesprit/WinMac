#!/bin/bash
# Compare actual translated DXIL on the Apple GPU. Set MSC_LIB or WINE.
set -eu
case "${1:-}" in
    --help|-h) echo "Usage: $0 [--bench]"; exit 0 ;;
    --bench) test "$#" -eq 1 || { echo "Usage: $0 [--bench]" >&2; exit 2; } ;;
    *) test "$#" -eq 0 || { echo "Usage: $0 [--bench]" >&2; exit 2; } ;;
esac
cd "$(dirname "$0")/../../.."
res="$(dirname "${WINE:-/nonexistent/bin/wine}")/../lib/external/D3DMetal.framework/Versions/A/Resources"
MSC_LIB="${MSC_LIB:-$res/libmetalirconverter.dylib}"
test -r "$MSC_LIB" || { echo "Set MSC_LIB to libmetalirconverter.dylib" >&2; exit 1; }
export MSC_LIB="$(cd "$(dirname "$MSC_LIB")" && pwd)/$(basename "$MSC_LIB")"
if [ "$#" -ne 0 ]; then
    printf 'macOS %s (%s)\n' "$(sw_vers -productVersion)" "$(sw_vers -buildVersion)"
    converter_hash=$(shasum -a 256 < "$MSC_LIB")
    printf 'Metal Shader Converter SHA-256 %s\n' "${converter_hash%% *}"
fi
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
WINMAC_F16_HOST=0 WINMAC_F16_TEST_DIR="$out" cargo test --locked -p winmac-shader --lib native_rne_flags_hashes_and_modes
xcrun clang -arch x86_64 -fobjc-arc -O2 -framework Metal -framework Foundation \
    tools/metal/msc-probes/f16_rne.m -o "$out/probe"
cd "$out"
./probe rne rne-integer.dxil rne-native.dxil "$@"
./probe arithmetic arithmetic-integer.dxil arithmetic-native.dxil "$@"
