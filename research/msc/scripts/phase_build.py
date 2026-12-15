"""Trace implicit split-wave sync in a disposable IR emitter."""
from readers import root,tree as base,relative,edit,a,r,data,ids,work,sha
from pathlib import Path
import subprocess as sp,os,csv,sys,shutil,re
tree=a/'phase'
exe=tree/'target/release/examples/vote_emit'
def build():
    d=tree/relative
    if not d.exists():
        shutil.copytree(base,tree,ignore=shutil.ignore_patterns('target','synthetic','compiled'))
        edit(d/'lower.rs','mod study_scope;','mod study_scope;\nmod phase;')
        edit(d/'lower.rs','            let order = uav_order::applies(x)','''            phase::observe(x,group,s.lds_dwords,lockstep.is_some(),&split_barriers);
            let order = uav_order::applies(x)''')
    shutil.copyfile(root/'msc/src/phase.rs',d/'lower/phase.rs')
    sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,check=True)
def trace():
    for i,h in enumerate(ids):
        tmp=tree/'check.dxil'
        log=sp.run([exe,data/(h+'.cdxil'),tmp],env=dict(os.environ,STUDY_PHASE_LOG='1',STUDY_DEMAND='1',
             STUDY_VOTES='2',STUDY_READERS='disjoint',STUDY_SCOPE='off'),capture_output=True,check=True).stderr.decode()
        (r/f'phase{i}.txt').write_text(log)
        assert tmp.read_bytes()==(work/f'h{i}-srv.dxil').read_bytes()
        print(i,set(s for s in log.splitlines() if s.startswith('plan')))
if __name__=='__main__':
    if 'build' in sys.argv:build()
    if 'trace' in sys.argv:trace()
