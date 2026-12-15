"""Install a gated layout-stage DXIL emitter in its own copy of study-lds."""
import lds_build as base
from lds_build import Path,root,relative,edit,sha,data,ids,work
import os,sys,subprocess as sp,csv,shutil,re,collections
d=root/'msc/artifacts/loop-matrix';r=root/'msc/raw/loop-matrix'
for p in (d,r):p.mkdir(exist_ok=True)
tree=d/'compiler';p=tree/relative;exe=tree/'target/release/examples/vote_emit'
def build():
    if not tree.exists():shutil.copytree(base.tree,tree,ignore=shutil.ignore_patterns('target','compiled','synthetic','*.dxil'))
    for name in ('bitcode.rs','shader.rs'):shutil.copyfile(base.tree/relative/name,p/name)
    shutil.copyfile(root/'msc/src/study_tile.rs',p/'bitcode/study_tile.rs')
    f=p/'bitcode.rs'
    edit(f,'    pub(crate) study_lds: Vec<V>,','    pub(crate) study_tile: bool,\n    pub(crate) study_lds: Vec<V>,')
    edit(f,'const METADATA_BLOCK: u64 = 15;','mod study_tile;\nconst METADATA_BLOCK: u64 = 15;')
    hook='        let bitcode = self.m.write_with_uses(uses);'
    edit(p/'shader.rs',hook,'        self.m.study_tile = compute && !self.pixel;\n'+hook)
    hook='        for (name, nodes) in &self.named {'
    edit(f,hook,r'''        let hint = study_tile::select(self,&plan);
        let id = self.mds.len() as u64;
        if let Some((_,v)) = hint {
            w.record(1,&chars("llvm.loop.unroll.count"));
            w.record(2,&[u64::from(self.type_of(v).0),u64::from(abs(v))]);
            w.record(3,&[id+1,id+2]);
            w.record(5,&[id+4,id+3]);
        }
'''+hook)
    hook='        w.exit();\n\n        w.enter(VALUE_SYMTAB_BLOCK, 4);'
    edit(f,hook,r'''        if hint.is_some() {
            let mut kind=vec![14];
            kind.extend(chars("llvm.loop"));
            w.record(6,&kind);
        }
'''+hook)
    hook='        w.exit();\n        w.exit();\n        let bytes=w.finish();'
    edit(f,hook,r'''        if let Some((attach,_))=hint {
            w.enter(16,3);
            w.record(11,&[attach,14,id+3]);
            w.exit();
        }
'''+hook)
    with (r/'build.log').open('w') as log:
        sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,stdout=log,stderr=log,check=True)
def emit(h,path,enable,*,lds=True,srv=True,scope=False,demand=True):
    env=dict(os.environ,STUDY_DEMAND=str(int(demand)),STUDY_VOTES='2',STUDY_READERS='disjoint' if srv else 'off',
             STUDY_SCOPE='disjoint' if scope else 'off',STUDY_LDS='fixed' if lds else 'off')
    if enable:env['STUDY_TILE']='2'
    else:env.pop('STUDY_TILE',None)
    return sp.run([exe,data/(h+'.cdxil'),path],capture_output=True,env=env,check=True,timeout=120).stderr.decode()
def logentry(h,stem,enable,mode,**flags):
    path=d/(stem+'.dxil');log=r/(stem+'.txt')
    if mode=='run' and not path.exists():
        log.write_text(emit(h,path,enable,**flags))
        path.with_suffix('.sha').write_text(sha(path)+' '+sha(exe)+'\n')
    assert path.with_suffix('.sha').read_text()==sha(path)+' '+sha(exe)+'\n'
    return path,re.findall(r'^tile (\d+) (\d+) (\d+) (\d+)$',log.read_text(),re.M)
def matrix():
    for h,i,srv,name,stem in base.stems():yield h,stem,dict(srv=srv)
    for i,h in enumerate(ids):
        for srv in [False,True]:
            yield h,f'h{i}-'+('srv' if srv else 'tagged'),dict(lds=False,srv=srv)
def controls(mode):
    assert (p/'bitcode/study_tile.rs').read_bytes()==(root/'msc/src/study_tile.rs').read_bytes()
    for h,stem,flags in matrix():
        old=work/(stem+'.dxil')
        off,noop=logentry(h,stem+'-base',False,mode,**flags)
        assert sha(old)==sha(off) and not noop
        on,hits=logentry(h,stem+'-hint',True,mode,**flags)
        print(stem,sha(on)==sha(old),hits,flush=True)
        assert bool(hits)==(sha(on)!=sha(old))
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:controls(sys.argv[1])
