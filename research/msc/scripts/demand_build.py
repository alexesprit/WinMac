"""Install the tagged pass in a private emitter, leaving the working crate untouched."""
from pathlib import Path
import subprocess as sp,shutil,os,sys
root=Path(__file__).resolve().parents[2]
src=root/'msc/artifacts/compiler'
tree=root/'msc/artifacts/demand'
full=root/'direct/artifacts/full'
relative='crates/winmac-shader/src/emit'
out=root/'replay/artifacts'
def edit(p,old,new):
    s=p.read_text()
    assert s.count(old)==1,(p,old)
    p.write_text(s.replace(old,new))
def install(tree):
    emit=tree/relative
    shutil.copyfile(root/'msc/src/demand.rs',emit/'bitcode/demand.rs')
    edit(emit/'bitcode.rs','pub(crate) mod opt;', 'pub(crate) mod opt;\nmod demand;')
    edit(emit/'bitcode.rs','pub(crate) struct Module {','pub(crate) struct Module {\n    study_halves: Vec<(u32,V)>,')
    edit(emit/'lower.rs','            self.s.m.select(c, is_nan, signed_nan, r)','''            let fixed = self.s.m.select(c, is_nan, signed_nan, r);
            self.s.m.tag_signed_repair(fixed, r)''')
    edit(emit/'shader.rs','        let passes = self.clean;', '''        self.m.study_demand();
        let passes = self.clean;''')
def prepare():
    shutil.copytree(src,tree,dirs_exist_ok=True,ignore=shutil.ignore_patterns('target'))
    install(tree)
    test=tree/relative/'f16_host_tests.rs'
    shutil.copyfile(full/'compiler'/relative/test.name,test)
    shutil.copyfile(root/'direct/src/air_backend.rs',test.parents[2]/'air_backend.rs')
    edit(test,'stem.with_extension("signed.dxil")','stem.with_extension("demand.dxil")')
def run():
    fixture=Path.home()/'WinMac/reports/compiler-next/containers/f8425d3c03df62a0.cdxil'
    sp.run(['cargo','build','--offline','-q','-p','winmac-shader','--example','matrix'],cwd=tree,check=True)
    for enabled,name in enumerate(['demand-off','demand']):
        f=out/(name+'.dxil')
        sp.run([tree/'target/debug/examples/matrix',fixture,f],env=dict(os.environ,STUDY_DEMAND=str(enabled),STUDY_TRACE='1'),check=True)
        print(name,len(f.read_bytes()),flush=True)
        if not enabled:assert f.read_bytes()==(out/'dselect.dxil').read_bytes()
    scratch=tree/'synthetic'
    scratch.mkdir(exist_ok=True)
    sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','produce_offline_probes','--','--nocapture'],
           cwd=tree,env=dict(os.environ,FULL_PROBES=str(scratch),STUDY_DEMAND='1'),check=True)
    for f in scratch.glob('*.demand.dxil'):
        assert (full/(f.stem.split('.')[0]+'.dxil')).read_bytes()==f.with_name(f.stem.split('.')[0]+'.dxil').read_bytes()
        shutil.copyfile(f,full/f.name)
        print(f.name,len(f.read_bytes()),'same as signed',f.read_bytes()==(full/f.name.replace('.demand.','.signed.')).read_bytes())
if __name__=='__main__':
    prepare()
    run()
