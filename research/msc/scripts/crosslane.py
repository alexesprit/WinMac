"""Export the original Windows-only compute fixture set for offline Metal tests."""
from waves import root,d,sp,os,sys,Path
import json,struct,csv,hashlib
tree=root/'msc/artifacts/crosslane'
fixtures=tree/'fixtures'
def build():
    fixtures.mkdir(exist_ok=True,parents=True)
    git=lambda *args:sp.check_output(['git',*args],cwd=root.parent)
    sp.run(['tar','-xf','-','-C',tree],input=git('archive','781f76d','Cargo.toml','Cargo.lock','crates/winmac-shader','crates/winmac-metal-host','crates/winmac-metal-proto'),check=True)
    c=tree/'Cargo.toml';c.write_text(c.read_text().replace('"crates/*", "apps/*", "xtask"','"crates/*"'))
    emit=tree/'crates/winmac-shader/src/emit'
    p=emit/'mod.rs'
    p.write_text(p.read_text().replace('#[cfg(all(test, windows))]\nmod crosslane_tests;', '#[cfg(test)]\nmod crosslane_tests;'))
    p=emit/'crosslane_tests.rs'
    s=p.read_text()
    s=s[:s.index('use windows::')]+'''use super::{HostShader,lower};
'''+s[s.index('use crate::gfx10'):]
    s=s[:s.index('    if let Ok(mut v) = validator::')] + '''
    PROGRAMS.with(|p| p.borrow_mut().push(native.code));
    shader
}

thread_local! {
    static PROGRAMS: std::cell::RefCell<Vec<Vec<u8>>> = const { std::cell::RefCell::new(Vec::new()) };
}
fn check_cases(suite: &str, items: &[(&str, HostShader, [u32; 32])]) {
    let dir=std::path::PathBuf::from(std::env::var_os("CROSS_OUT").unwrap());
    let suite=suite.replace('/',"_");
    for (n,(label,shader,expected)) in items.iter().enumerate(){
        let stem=dir.join(format!("cross_{suite}_{n}"));
        std::fs::write(stem.with_extension("dxil"),&shader.dxil).unwrap();
        std::fs::write(stem.with_extension("label"),label).unwrap();
        std::fs::write(stem.with_extension("expected"),expected.iter().flat_map(|v|v.to_le_bytes()).collect::<Vec<_>>()).unwrap();
        PROGRAMS.with(|p| std::fs::write(stem.with_extension("gfx"),&p.borrow()[n]).unwrap());
        println!("{} {} {} {}",suite,n,label,shader.dxil.len());
    }
}

''' + s[s.index('#[test]\nfn cpu_reference_oracle'):]
    s=s[:s.index('#[test]\nfn pixel_quad')]
    p.write_text(s)
    sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','emit::crosslane_tests::','--','--nocapture','--test-threads=1'],
           cwd=tree,env=dict(os.environ,CROSS_OUT=str(fixtures)),check=True)
def convert():
    files=sorted(fixtures.glob('cross_*.dxil'))
    assert files
    for p in files:(d/p.name).write_bytes(p.read_bytes())
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*[p.stem for p in files]],check=True)
if __name__=='__main__':(build if sys.argv[1]=='build' else convert)()
