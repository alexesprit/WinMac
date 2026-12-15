"""Install the pinned shared proofs in a disposable exporter source tree."""
from pathlib import Path
import shutil
import sys

src = Path(__file__).parent
emit = Path(sys.argv[1])
shutil.copyfile(src / "study_scope.rs", emit / "lower/study_scope.rs")
shutil.copyfile(src / "study_tile.rs", emit / "bitcode/study_tile.rs")


def replace(path, anchor, replacement):
    file = emit / path
    text = file.read_text()
    if text.count(anchor) != 1:
        raise ValueError(f"{path} no longer has the expected study insertion point: {anchor}")
    file.write_text(text.replace(anchor, replacement))


replace("lower.rs", "mod barriers;", "mod barriers;\nmod study_scope;")
replace("lower.rs", "    device_sync: bool,", """    device_sync: bool,
    study_local: Set<Site>,
    study_readers: Set<Site>,""")
replace("lower.rs", "            writes_uavs,\n            device_sync,", """            writes_uavs,
            device_sync,
            study_local: study_scope::select(x, writes_uavs, device_sync, lockstep.is_some(), !split_barriers.is_empty()),
            study_readers: study_scope::readers(x, device_sync),""")
replace("lower.rs", '''            Fields::Sopp { .. } if name == "s_barrier" => {
                self.group_barrier();''', '''            Fields::Sopp { .. } if name == "s_barrier" => {
                if self.study_local.contains(&(b, i)) {
                    self.tgsm_barrier(self.cur);
                } else {
                    self.group_barrier();
                }''')
replace("lower/buffer.rs", "        let uav = store || atomic.is_some() || used.is_some_and(|u| u.kind == ResourceType::Uav);", """        let proven_reader = !self.pops && !self.device_sync && typed && self.study_readers.contains(&site);
        let uav = store || atomic.is_some() || (!proven_reader && used.is_some_and(|u| u.kind == ResourceType::Uav));""")
replace("bitcode.rs", "pub(crate) struct Module {", "pub(crate) struct Module {\n    pub(crate) study_tile: bool,")
replace("bitcode.rs", "const METADATA_BLOCK: u64 = 15;", "mod study_tile;\nconst METADATA_BLOCK: u64 = 15;")
anchor = "        let study = std::env::var_os"
replace("shader.rs", anchor, "        self.m.study_tile = self.threads.is_some() && self.mesh.is_none() && self.gs.is_none() && !self.pixel;\n" + anchor)
anchor = "        for (name, nodes) in &self.named {"
replace("bitcode.rs", anchor, """        let hint = study_tile::select(self, &plan);
        let id = self.mds.len() as u64;
        if let Some((_, v, _)) = hint {
            w.record(1, &chars("llvm.loop.unroll.count"));
            w.record(2, &[u64::from(self.type_of(v).0), u64::from(abs(v))]);
            w.record(3, &[id + 1, id + 2]);
            w.record(5, &[id + 4, id + 3]);
        }
""" + anchor)
anchor = "        w.exit();\n\n        w.enter(VALUE_SYMTAB_BLOCK, 4);"
replace("bitcode.rs", anchor, """        if hint.is_some() {
            let mut kind = vec![14];
            kind.extend(chars("llvm.loop"));
            w.record(6, &kind);
        }
""" + anchor)
anchor = "        w.exit();\n        w.exit();\n        w.finish()"
replace("bitcode.rs", anchor, """        if let Some((attach, _, _)) = hint {
            w.enter(16, 3);
            w.record(11, &[attach, 14, id + 3]);
            w.exit();
        }
""" + anchor)
anchor = "        out.flush().unwrap();"
replace("bitcode/study_export.rs", anchor, """        if let Some((_, _, block)) = study_tile::select(self, &plan) {
            writeln!(out, "loop-unroll b{} 2", plan.pos[block]).unwrap();
        }
""" + anchor)
