"""Request SRV only for typed reads with provenance and a disjoint-views contract."""
from scope_build import root,tree as base,relative,edit,a,r,data
import os,sys,csv,shutil,hashlib,subprocess as sp,re
from pathlib import Path
sys.path.insert(0,str(root/'replay/scripts'))
from shapes import work,ids,sha
tree=a/'study-readers'
exe=tree/'target/release/examples/vote_emit'
def install():
    emit=tree/relative
    if not emit.exists():
        shutil.copytree(base,tree,ignore=shutil.ignore_patterns('target','compiled','synthetic'))
        p=emit/'lower.rs'
        edit(p,'    study_local: Set<Site>,','    study_local: Set<Site>,\n    study_readers: Set<Site>,')
        edit(p,'            study_local: study_scope::select(','''            study_readers: study_scope::readers(x,device_sync),
            study_local: study_scope::select(''')
        p=emit/'lower/buffer.rs'
        edit(p,'        let uav = store || atomic.is_some() || used.is_some_and(|u| u.kind == ResourceType::Uav);','''        let proven = !self.pops && !self.device_sync && typed && self.study_readers.contains(&site);
        let uav = store || atomic.is_some() || (!proven && used.is_some_and(|u| u.kind == ResourceType::Uav));''')
    (emit/'lower/study_scope.rs').write_text((root/'msc/src/study_scope.rs').read_text()+(root/'msc/src/readers.inc').read_text())
    sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,check=True)
def compile_input(h,dest,on=True,scope=False):
    env=dict(os.environ,STUDY_VOTES='2',STUDY_DEMAND='1',STUDY_READERS='disjoint' if on else 'off',STUDY_SCOPE='disjoint' if scope else 'off')
    task=sp.run([exe,data/(h+'.cdxil'),dest],capture_output=True,check=True,env=env,timeout=120)
    return task.stderr.decode()
def prepare():
    for h,code in enumerate(ids):
        check=tree/'ref.dxil';compile_input(code,check,False)
        before=work/f'h{h}-tagged.dxil'
        assert check.read_bytes()==before.read_bytes()
        dest=work/f'h{h}-srv.dxil'
        s=compile_input(code,dest)
        (r/f'readviews-{h}.log').write_text(s)
        print(h,set(x for x in s.splitlines() if x.startswith('readviews')),before.stat().st_size,dest.stat().st_size,sha(before)==sha(dest))
def convert():
    stems=[f'h{h}-srv' for h in range(3)]
    sp.run([sys.executable,work/'convert.py',*stems],check=True)
def check():
    for h in range(3):
        def read(k,ext):return (work/f'h{h}-{k}{ext}').read_text()
        def props(s):return re.findall(r'%dx.types.ResourceProperties \{ i32 (\d+), i32 1033 \}',s)
        b=read('tagged','.dxil.dis');t=read('srv','.dxil.dis')
        def counts(k):
            txt=read(k,'-typed.original.ll')
            return tuple(txt.count('@air.'+x)-1 for x in ['read_texture_buffer_1d','write_texture_buffer_1d','fence_texture_buffer_1d'])
        n=72 if h==1 else 12
        stores=16 if h==1 else 4
        assert props(b)==['4106']*3 and sorted(props(t))==['10','10','4106']
        assert counts('tagged')==(n,stores,n)
        assert counts('srv')==(n,stores,stores)
        print(h,props(b),props(t),counts('tagged'),counts('srv'))
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op in ['install','prepare','convert','check']:globals()[op]()
        else:raise ValueError(op)
