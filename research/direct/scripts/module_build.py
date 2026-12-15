"""Copy the range study. Split before serialization. Input is native CDXIL or synthetic GFX10."""
from pathlib import Path
import sys,os,subprocess as sp,shutil
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'msc/scripts'))
from lds_build import tree as base,relative,edit,data,ids,work
d=root/'direct/artifacts/module'
r=root/'direct/raw'
tree=d/'compiler'
exe=tree/'target/release/examples/vote_emit'

def install():
    src=tree/relative
    if not src.exists():
        shutil.copytree(base,tree,ignore=shutil.ignore_patterns('target','compiled','synthetic'))
    for file in ['bitcode.rs','shader.rs','../../examples/vote_emit.rs','study_lds_cases.rs']:
        shutil.copyfile(base/relative/file,src/file)
    def patch():
        edit(src/'bitcode.rs','mod demand;', 'mod demand;\nmod study_export;')
        hook='    pub fn write_with_uses(&self, uses: Uses) -> Vec<u8> {'
        edit(src/'bitcode.rs',hook,hook+'''
        assert!(std::env::var_os("STUDY_SSA").is_none(), "unexpected DXIL writer");''')
        hook='        let passes = self.clean;'
        edit(src/'shader.rs',hook,'''        if std::env::var_os("STUDY_SSA").is_some() {
            assert!(self.mesh.is_none() && self.gs.is_none() && !self.pixel);
            return self.m.study_export(self.threads.unwrap(), self.lds_dwords, ud_size);
        }
'''+hook)
        example=src/'../../examples/vote_emit.rs'
        original=example.read_text()
        example.write_text('use std::{env,fs};\nuse winmac_shader::emit::{translate_with,Options};\n'+
            original[original.index('fn main'):original.index('    let root=')]+'    assert!(shader.dxil.starts_with(b"compute ")); fs::write(env::var_os("STUDY_SSA").unwrap(),shader.dxil).unwrap();\n}\n')
        cases=src/'study_lds_cases.rs'
        hook='        let dx = lock_shader(&w, t, 512).unwrap().dxil;'
        edit(cases,hook,'''        // Only this test runs in the process. One invocation per size.
        if t.to_string() != std::env::var("STUDY_T").unwrap() {continue;}
'''+hook)
        edit(cases,'        std::fs::write(path.with_extension("dxil"), dx).unwrap();','        assert!(dx.starts_with(b"compute ")); std::fs::write(std::env::var_os("STUDY_SSA").unwrap(),dx).unwrap();')
    patch()
    shutil.copyfile(root/'direct/src/module.rs',src/'bitcode/study_export.rs')
    with (r/'module-build.log').open('w') as out:
        sp.run(['cargo','build','--offline','-q','--release','-p','winmac-shader','--example','vote_emit'],
               cwd=tree,check=True,stdout=out,stderr=sp.STDOUT)

def run(stem,cmd,fixed=True,srv=False,**extra):
    env=dict(os.environ,STUDY_SSA=str(d/(stem+'.ssa')),STUDY_DEMAND='1',STUDY_VOTES='2',STUDY_READERS='disjoint' if srv else 'off',
        STUDY_SCOPE='off',STUDY_LDS='fixed' if fixed else 'off',STUDY_LDS_TRACE='1',**extra)
    with (r/('module-'+stem+'.log')).open('w') as out:
        sp.run(cmd,cwd=tree,env=env,stdout=out,stderr=sp.STDOUT,check=True,timeout=180)
    log=(r/('module-'+stem+'.log')).read_text().splitlines()
    print(stem,[x for x in log if x.startswith(('ssa ','lds '))],flush=True)
    assert any(x.startswith('ssa ') for x in log) and (d/(stem+'.ssa')).read_bytes().startswith(b'compute ')

def controls():
    for t in [64,128]:
        for mode in ['off','fixed']:
            run(f'mixed-{t}-{mode}',['cargo','test','--offline','-q','-p','winmac-shader','--lib','study_lds_cases::emit_lds_controls',
                '--','--nocapture','--test-threads=1'],mode=='fixed',LDS_DIR=str(d),STUDY_T=str(t))

def matrices():
    for i,h in enumerate(ids):
        for name,bounds,reader in [('plain',False,False),('bounds',True,False),('read',False,True),('both',True,True)]:
            run(f'h{i}-{name}',[exe,data/(h+'.cdxil')],bounds,reader)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg in ['install','controls','matrices']:globals()[arg]()
        else:raise ValueError(arg)
