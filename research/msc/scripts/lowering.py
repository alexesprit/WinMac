"""Compare the prior gated sign guard and an alternative selecting signed NaN.
Generate a disposable standalone compiler from the local Git object database.
No edits to the working compiler, bridge or caches. Run from research/.
"""
from pathlib import Path
import subprocess as sp, sys, hashlib, os
here=Path(__file__).resolve().parents[1]
repo=here.parents[1]
dest=here/'artifacts/compiler'
out=here.parent/'replay/artifacts'
dest.mkdir(exist_ok=True)
base='781f76d0846a614112e3ac1c46ef5de3cf1ca09b'
guard='5ba47ffb'
def git(*args):return sp.check_output(['git',*args],cwd=repo)
def edit(p,old,new):
    text=p.read_text()
    assert text.count(old)==1,(p,old)
    p.write_text(text.replace(old,new))
def run(*args):
    sp.run(args,cwd=dest,check=True)
# Restrict the workspace to a shader compiler and its two macOS test dependencies.
sp.run(['tar','-xf','-','-C',dest],input=git('archive',base,'Cargo.toml','Cargo.lock','crates/winmac-shader','crates/winmac-metal-host','crates/winmac-metal-proto'),check=True)
edit(dest/'Cargo.toml','"crates/*", "apps/*", "xtask"','"crates/*"')
sp.run(['git','apply','--directory='+str(dest.relative_to(repo))],cwd=repo,
       input=git('diff',guard+'^',guard,'--','crates/winmac-shader'),check=True)
emit=dest/'crates/winmac-shader/src/emit'
examples=emit.parents[1]/'examples'
examples.mkdir(exist_ok=True)
src=(here.parent/'direct/src/bin/matrix.rs').read_text()
src=src.replace('for host in [true,false]','for host in [false]').replace('f16_host:host','native_f16_rne:true,f16_host:host')
src=src.replace('if host {"../replay/artifacts/host.dxil"} else {"../replay/artifacts/current.dxil"}','env::args().nth(2).unwrap()')
(examples/'matrix.rs').write_text(src)
fixture=Path.home()/'WinMac/reports/compiler-next/containers/f8425d3c03df62a0.cdxil'
def compile_matrix(label):
    dx=out/(label+'.dxil')
    run('cargo','run','--offline','-p','winmac-shader','--example','matrix','--',str(fixture),str(dx))
    print(label,len(dx.read_bytes()),hashlib.sha256(dx.read_bytes()).hexdigest(),flush=True)
def select_signed():
    lower=emit/'lower.rs'
    edit(lower,'// Only the magnitude changes. Keep the original sign (even for\n            // zero) and the payload logic below. Do not narrow the producer.',
         '// Keep the producer at f32. Native conversion supplies the finite sign.')
    edit(lower,'''            let mask = k(self, 0x7FFF);
            self.s.m.bin(c, Bin::And, bits, mask)''','''            bits''')
    edit(lower,'''        let r = self.s.m.select(c, is_nan, nan, r);
        self.s.m.bin(c, Bin::Or, r, sign)''','''        if self.x.mac.native_f16_rne && self.mode16 == Some(0) {
            let signed_nan = self.s.m.bin(c, Bin::Or, nan, sign);
            self.s.m.select(c, is_nan, signed_nan, r)
        } else {
            let r = self.s.m.select(c, is_nan, nan, r);
            self.s.m.bin(c, Bin::Or, r, sign)
        }''')
if __name__=='__main__':
    compile_matrix('dguard')
    select_signed()
    compile_matrix('dselect')
