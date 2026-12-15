#!/bin/sh
# Build only the offline inventory in an isolated Cargo package.
set -eu
repo=$(cd "$(dirname "$0")/../../.." && pwd)
out=${1:?supply an isolated build directory}
mkdir -p "$out/src"
cp "$repo/Cargo.lock" "$out/Cargo.lock"
cp "$repo/tools/metal/direct-air/pack_inventory.rs" "$out/src/main.rs"
cat > "$out/Cargo.toml" <<EOF
[package]
name = "pack_inventory"
version = "0.1.0"
edition = "2024"

[dependencies]
blake3 = "1"
memchr = "2"
winmac-game = { path = "$repo/crates/winmac-game" }
winmac-shader = { path = "$repo/crates/winmac-shader" }
EOF
export PATH="/opt/homebrew/opt/rustup/bin:$PATH"
cargo build --offline --release --manifest-path "$out/Cargo.toml"
