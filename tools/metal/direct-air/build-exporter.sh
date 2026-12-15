#!/bin/sh
# Build the live graph exporter in a disposable compiler copy.
set -eu
cd "$(dirname "$0")/../../.."
repo=$PWD
out=${1:-"$repo/target/direct-air-offline/compiler"}
mkdir -p "$out/crates"
out=$(cd "$out" && pwd)
cp Cargo.toml Cargo.lock "$out/"
for crate in crates/*; do
    mkdir -p "$out/$crate"
    cp -R "$crate/." "$out/$crate/"
done
for dir in apps xtask; do
    mkdir -p "$out/$dir"
    cp -R "$dir/." "$out/$dir/"
done
cp tools/metal/direct-air/study_export.rs "$out/crates/winmac-shader/src/emit/bitcode/"
mkdir -p "$out/crates/winmac-shader/examples"
cp tools/metal/direct-air/export.rs "$out/crates/winmac-shader/examples/direct_air_export.rs"
cp crates/winmac-gpu/src/pipeline/layout.rs "$out/crates/winmac-shader/examples/study_layout.rs"
sed -i '' '/^\[dependencies\]/a\
blake3.workspace = true
' "$out/crates/winmac-shader/Cargo.toml"
python3 - "$out" <<'PY'
from pathlib import Path
import re
import sys

emit = Path(sys.argv[1]) / "crates/winmac-shader/src/emit"

opts = (emit / "mod.rs").read_text().split("pub struct Options {")[1].split("\n}")[0]
fields = re.findall(r"^    pub (\w+): (.+),$", opts, re.M)
assert fields
example = emit.parent.parent / "examples/direct_air_export.rs"
source = example.read_text()
lines = []
for field, kind in fields:
    value = 'option_u32(value)?' if kind == 'Option<u32>' else 'value.parse().ok()?'
    lines.append(f'            "{field}" => options.{field} = {value},')
example.write_text(source.replace("            // OPTION_FIELDS", "\n".join(lines)))

def insert(path, anchor, code):
    path = emit / path
    text = path.read_text()
    assert text.count(anchor) == 1, path
    path.write_text(text.replace(anchor, code + anchor))

insert("bitcode.rs", "use std::collections::HashMap;", "mod study_export;\n")
insert("shader.rs", "        // The flags of what lowering made", """        if let Some(path) = std::env::var_os("STUDY_SSA") {
            assert!(self.mesh.is_none() && self.gs.is_none() && !self.pixel);
            let graph = self.m.study_export(self.threads.unwrap(), self.lds_dwords, ud_size);
            std::fs::write(path, graph).expect("write offline graph");
        }
""")
PY
export PATH="/opt/homebrew/opt/rustup/bin:$PATH"
cargo build --offline --release --manifest-path "$out/Cargo.toml" -p winmac-shader --example direct_air_export
