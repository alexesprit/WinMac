"""Reuse the WinMac test encoder in a private copy of the signed-NaN tree."""
from pathlib import Path
import shutil,subprocess as sp,os
root=Path(__file__).resolve().parents[2]
a=root/'direct/artifacts/full'
a.mkdir(exist_ok=True)
target=a/'compiler'
src=root/'msc/artifacts/compiler'
assert 'let signed_nan' in (src/'crates/winmac-shader/src/emit/lower.rs').read_text()
if not target.exists():shutil.copytree(src,target,ignore=shutil.ignore_patterns('target'))
p='crates/winmac-shader/src/emit/f16_host_tests.rs'
s=(src/p).read_text()
k=s.index('    fn probe(body:')
start=s.index('        let p = ir::build(',k)
s=s[:start]+'        capture_program(&native);\n'+s[start:]
s=s[:k]+(root/'direct/src/synthetic.rs').read_text()+'\n    mod air_backend { include!(concat!(env!("CARGO_MANIFEST_DIR"), "/air_backend.rs")); }\n'+s[k:]
(target/p).write_text(s)
shutil.copyfile(root/'direct/src/air_backend.rs',target/'crates/winmac-shader/air_backend.rs')
sp.run(['cargo','test','--offline','--quiet','-p','winmac-shader','--lib','produce_offline_probes','--','--nocapture'],cwd=target,env=dict(os.environ,FULL_PROBES=str(a)),check=True)
