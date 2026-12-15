"""Install into a private copy and test the GFX10 -> DXIL boundary."""
from readers import a,root,tree as base,relative,edit,r,ids,work,sha,data
from pathlib import Path
import re,sys,subprocess as sp,os,shutil
tree=a/'study-lds'
exe=tree/'target/release/examples/vote_emit'
def install():
    d=tree/relative
    if not d.exists():
        shutil.copytree(base,tree,ignore=shutil.ignore_patterns('target','compiled','synthetic'))
        edit(d/'bitcode.rs','    study_halves: Vec<(u32,V)>,','    pub(crate) study_lds: Vec<V>,\n    study_halves: Vec<(u32,V)>,')
        edit(d/'bitcode/opt.rs','use std::collections::HashMap;','mod lds;\nuse std::collections::HashMap;')
        hook='            let inside = l.s.m.cmp(c, pred::IULT, index, n);'
        edit(d/'lower.rs',hook,hook+'\n            l.s.m.study_lds.push(inside);')
        edit(d/'shader.rs','        self.m.study_demand();','''        self.m.study_demand();
        if let Some(threads) = self.threads {
            if self.gs.is_none() && self.mesh.is_none() && !self.pixel {
                self.m.study_lds_bounds(threads, self.lds_dwords);
            }
        }''')
    shutil.copyfile(root/'msc/src/lds.rs',d/'bitcode/opt/lds.rs')
    sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,check=True)
def emit(h,dest,on=True,srv=True,scope=False):
    env=dict(os.environ,STUDY_DEMAND='1',STUDY_VOTES='2',STUDY_READERS='disjoint' if srv else 'off',
        STUDY_SCOPE='disjoint' if scope else 'off',STUDY_LDS='fixed' if on else 'off',STUDY_LDS_TRACE='1')
    return sp.run([exe,data/(h+'.cdxil'),dest],capture_output=True,env=env,check=True,timeout=120).stderr.decode()
def stems():
    for i,h in enumerate(ids):
        for srv in [False,True]:
            name='srv' if srv else 'tagged'
            yield h,i,srv,name,f'h{i}-src'+('srv' if srv else 'tag')
def prepare():
    for h,i,srv,name,dst in stems():
        check=tree/'check.dxil';emit(h,check,False,srv)
        before=work/f'h{i}-{name}.dxil'
        assert check.read_bytes()==before.read_bytes()
        f=work/(dst+'.dxil')
        log=emit(h,f,True,srv)
        (r/f'{dst}.txt').write_text(log)
        print(dst,check.stat().st_size,f.stat().st_size,[x for x in log.splitlines() if x.startswith('lds ')])
def convert():
    sp.run([sys.executable,work/'convert.py',*[dst for *_,dst in stems()]],check=True)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg in ['install','prepare','convert']:globals()[arg]()
        else:raise ValueError(arg)
