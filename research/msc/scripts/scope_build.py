"""Private WinMac lowering clone. No changes to the workspace shader crate."""
from demand_census import data,a,r,root,relative,edit,os,shutil,sp,sys,Path
import json,csv,hashlib
tree=a/'scope-build'
emit=tree/relative
exe=tree/'target/release/examples/vote_emit'
out=root/'replay/artifacts'
fixture='f8425d3c03df62a0'
def install():
    if not emit.exists():
        shutil.copytree(a/'demand-match',tree,ignore=shutil.ignore_patterns('target','compiled'))
        f=emit/'lower.rs'
        edit(f,'mod barriers;', 'mod barriers;\nmod study_scope;')
        edit(f,'    writes_uavs: bool,','    study_local: Set<Site>,\n    writes_uavs: bool,')
        edit(f,'            writes_uavs,\n            device_sync,','''            study_local: study_scope::select(x, writes_uavs, device_sync, lockstep.is_some(), !split_barriers.is_empty()),
            writes_uavs,
            device_sync,''')
        edit(f,'                self.group_barrier();\n                Ok(())\n            }\n            Fields::Sopp',
               '''                if self.study_local.contains(&(b,i)) {
                    self.tgsm_barrier(self.cur);
                } else {
                    self.group_barrier();
                }
                Ok(())
            }
            Fields::Sopp''')
    shutil.copyfile(root/'msc/src/study_scope.rs',emit/'lower/study_scope.rs')
    sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,check=True)
def run(h,dest,mode,detail=False):
    env=dict(os.environ,STUDY_VOTES='2',STUDY_DEMAND='1',STUDY_SCOPE=mode,STUDY_DETAIL=str(int(detail)))
    return sp.run([exe,data/(h+'.cdxil'),dest],env=env,capture_output=True,check=True,timeout=120).stderr.decode()
def check():
    for k,mode in [('off','off'),('dx','disjoint')]:
        f=out/f'scope-{k}.dxil'
        log=run(fixture,f,mode,True)
        (r/f'scope-{k}.txt').write_text(log)
        same=f.read_bytes()==(out/'demand.dxil').read_bytes()
        print(mode,f.stat().st_size,same)
        if mode=='off':assert same
if __name__=='__main__':
    if 'build' in sys.argv:install()
    if 'check' in sys.argv:check()
