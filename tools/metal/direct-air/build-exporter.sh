#!/bin/sh
# Build the live graph exporter in a disposable compiler copy.
set -eu
cd "$(dirname "$0")/../../.."
repo=$PWD
out=${1:-"$repo/target/direct-air-offline/compiler"}
study=${2:-}
case "$study" in ""|--prefix-study|--shared-study) ;; *) echo "expected --prefix-study, --shared-study, or no second argument" >&2; exit 2 ;; esac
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
if [ "$study" = --prefix-study ]; then
    cp tools/metal/direct-air/prefix/* "$out/crates/winmac-shader/src/emit/bitcode/opt/"
fi
mkdir -p "$out/crates/winmac-shader/examples"
cp tools/metal/direct-air/export.rs "$out/crates/winmac-shader/examples/direct_air_export.rs"
cp crates/winmac-gpu/src/pipeline/layout.rs "$out/crates/winmac-shader/examples/study_layout.rs"
sed -i '' '/^\[dependencies\]/a\
blake3.workspace = true
' "$out/crates/winmac-shader/Cargo.toml"
python3 - "$out" "$study" <<'PY'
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
if sys.argv[2] == "--prefix-study":
    opt = emit / "bitcode/opt.rs"
    opt.write_text(opt.read_text() + "\nmod study_prefix;\n")
    insert("shader.rs", "        let bitcode = self.m.write_with_uses(uses);", """        if self.threads.is_some() && self.mesh.is_none() && self.gs.is_none() && !self.pixel {
            self.m.study_prefix();
        }
""")
insert("shader.rs", "        let bitcode = self.m.write_with_uses(uses);", """        let study = std::env::var_os("STUDY_SSA").and_then(|path| {
            let threads = self.threads.filter(|_| self.mesh.is_none() && self.gs.is_none() && !self.pixel)?;
            let graph = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                self.m.study_export(threads, self.lds_dwords, ud_size)
            })).ok()?;
            Some((std::path::PathBuf::from(path), graph))
        });
""")
file = emit / "shader.rs"
source = file.read_text()
anchor = "        container::build(&parts)\n"
assert source.count(anchor) == 1
file.write_text(source.replace(anchor, """        let result = container::build(&parts);
        if let Some((path, graph)) = study {
            let keyed = path.with_extension(format!("{}.ssa", blake3::hash(&result).to_hex()));
            std::fs::write(keyed, graph).expect("write offline graph");
        }
        result
"""))
PY
if [ "$study" = --shared-study ]; then
    python3 -B "$repo/tools/metal/direct-air/shared-study/install.py" "$out/crates/winmac-shader/src/emit"
fi
export PATH="/opt/homebrew/opt/rustup/bin:$PATH"
cargo build --offline --release --manifest-path "$out/Cargo.toml" -p winmac-shader --example direct_air_export
