"""Perturbing diagnostic only. Preserve all prior compiler products."""
from ssa_build import *
import ssa_air,typed_device,typed_mix
prefix=identify('9a6e')
choices=['off','local','compact']
def build_observer():
    source=tree/relative
    full=(source/'bitcode.rs').read_text()
    if 'mod ssa_observe;' not in full:
        edit(source/'bitcode.rs','mod ssa_study;','mod ssa_study;\nmod ssa_observe;')
        hook='            self.m.study_local_masks(self.threads.unwrap(), self.lds_dwords, ud_size);'
        edit(source/'shader.rs',hook,hook+'\n            if std::env::var_os("STUDY_TRACE").is_some(){ self.m.study_observe(); }')
    shutil.copyfile(rt/'ssa_observe.rs',source/'bitcode/ssa_observe.rs')
    with (out/'observe-build.log').open('w') as log:
        sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,stdout=log,stderr=log,check=True)
def labels():return [prefix+'-trace-'+m for m in choices]
def emit():
    for m,n in zip(choices,labels()):
        p=dest/(n+'.dxil')
        with (out/(n+'.log')).open('w') as f:
            sp.run([exe,data/(prefix+'.cdxil'),rows[prefix]['mode']],cwd=tree,
                   env=dict(environment(m,p,True),STUDY_TRACE='1'),stdout=f,stderr=f,check=True)
        assert sha(p.with_suffix('.root'))==sha(file(prefix,'.root'))
        assert sha(p.with_suffix('.layout'))==sha(direct/(prefix+'.layout'))
        s=p.with_suffix('.ssa').read_text()
        assert s.count('call dx.op.waveActiveBallot')==5
        print(n,p.stat().st_size)
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='build':build_observer()
        if op=='emit':emit()
        if op=='msc':ssa_air.convert(labels())
        if op=='direct':ssa_air.alternate(labels())
