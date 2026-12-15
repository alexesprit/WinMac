"""Reuse the upstream GFX10 words, lowering and Rust CPU oracles on Metal."""
from waves import root,d,os,sp,sys,Path
import vote, re, json
tree=root/'msc/artifacts/halves'
fixtures=tree/'fixtures'
emit=tree/'crates/winmac-shader/src/emit'
def install():
    fixtures.mkdir(exist_ok=True,parents=True)
    sp.run(['tar','-xf','-','-C',tree],input=vote.git('archive','781f76d','Cargo.toml','Cargo.lock','crates/winmac-shader','crates/winmac-metal-host','crates/winmac-metal-proto'),check=True)
    vote.edit(tree/'Cargo.toml','"crates/*", "apps/*", "xtask"','"crates/*"')
    vote.install(tree,compile_runner=False)
    vote.edit(emit/'mod.rs','#[cfg(all(test, windows))]\nmod halves_tests;', '#[cfg(test)]\nmod halves_tests;')
    f=emit/'halves_tests.rs'
    s=f.read_text().replace('use super::host::{Dispatch, Host, Root, Stride, View};','').replace('use super::{lower, validator};','use super::lower;')
    s,n=re.subn(r'(?ms)^( +)if let Ok\(mut v\) =\s*validator::.*?^\1\}\n','',s)
    assert n==5
    s=s[:s.index('    let forms = if wave64')] + '''
    let shader=shader(lowered_with(&n, wave64, narrow_waves).expect("original lowering"));
    static IDX:std::sync::atomic::AtomicU32=std::sync::atomic::AtomicU32::new(0);
    let i=IDX.fetch_add(1,std::sync::atomic::Ordering::Relaxed);
    let path=std::path::PathBuf::from(std::env::var_os("HALF_OUT").unwrap()).join(format!("halves_{i:03}"));
    let label=std::thread::current().name().unwrap().split("::").last().unwrap().to_string();
    assert_eq!(want.len(),threads as usize * per_lane);
    std::fs::write(path.with_extension("label"),format!("{label} {threads} {per_lane} {wave64} {lds_bytes} {narrow_waves}")).unwrap();
    std::fs::write(path.with_extension("gfx"),n.code).unwrap();
    std::fs::write(path.with_extension("dxil"),shader.dxil).unwrap();
    std::fs::write(path.with_extension("expected"),want.iter().flat_map(|v|v.to_le_bytes()).collect::<Vec<_>>()).unwrap();
    println!("{i} {label} {threads} {per_lane} {wave64} {lds_bytes}");
    Vec::new()
}
''' +s[s.index('fn dpp_row_mask()'):]
    f.write_text(s)
def build():
    install()
    env=dict(os.environ,HALF_OUT=str(fixtures));env.pop('STUDY_VOTES',None)
    # Keep Rust's neighboring code-generation and decoder checks as controls.
    sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','emit::halves_tests::','--','--nocapture','--test-threads=1'],cwd=tree,env=env,check=True)
def convert(prefix='halves_'):
    files=sorted(fixtures.glob(prefix+'*.dxil'))
    assert files
    for p in files:(d/p.name).write_bytes(p.read_bytes())
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*[p.stem for p in files]],check=True)
if __name__=='__main__':(build if sys.argv[1]=='build' else convert)()
