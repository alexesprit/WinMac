"""Private compiler hook after the existing optional prefix pass, before both serializers."""
from pathlib import Path
import os,subprocess as sp,sys,shutil,re
import prefix_build as pb
root=pb.root
sys.path.insert(0,str(root/'air/scripts'))
from view_inputs import lp,rows,sha,write,target_set,guard,stems,compilers
art=root/'msc/artifacts/view'
logs=root/'msc/raw/view'
tree=art/'compiler'
compiler=tree/'target/release/examples/vote_emit'
src=root/'msc/src'
for path in (art,logs):path.mkdir(exist_ok=True)
def install(task,label):
    if task=='run' and not tree.exists():
        shutil.copytree(pb.tree,tree,ignore=shutil.ignore_patterns('target','.git','*.dxil','*.ssa','*.cdxil'))
    origin=pb.tree/pb.relative
    dest=tree/pb.relative
    mapping={}
    for f in ['study_views.rs','view_key.rs']:
        mapping[dest/'bitcode'/f]=(src/f).read_bytes()
    for f,key,add in [('bitcode.rs','mod study_export;','mod study_views;'),
                      ('shader.rs','            self.m.study_prefix();','            self.m.study_views(ud_size);')]:
        text=(origin/f).read_text()
        assert text.count(key)==1
        mapping[dest/f]=text.replace(key,key+'\n'+add).encode()
    for p,data in mapping.items():
        if task=='run' and (not p.exists() or p.read_bytes()!=data):p.write_bytes(data)
        assert p.read_bytes()==data
    ll=logs/('compiler-'+label+'.log')
    if task=='run':
        assert not ll.exists(),'use a new label if rebuilding'
        with ll.open('w') as out:
            cmd=sp.run(['cargo','build','--offline','--release','-p','winmac-shader','--example','vote_emit'],
                       cwd=tree,stderr=out,stdout=out)
        if cmd.returncode:print(ll.read_text()[-1100:]);cmd.check_returncode()
    entries=[[str(p.relative_to(tree)),sha(p)] for p in [*mapping,tree/'Cargo.lock',compiler]]
    write(logs/('compiler-'+label+'.csv'),'file sha',entries,task)
    print(label,sha(compiler))
def checks(t):
    assert 'view miss ' not in t or 'view plan ' in t
    hits=re.findall(r'^view hit (\d+) (read|write) (\d+) (-?\d+)$',t,re.M)
    summary=re.findall(r'^view plan (\d+) (\d+) (\d+)$',t,re.M)
    return [(int(i),kind,int(k),int(b))for i,kind,k,b in hits],[tuple(map(int,v))for v in summary]
def parent(h,prefix):
    if prefix=='off':
        return pb.file(h,'.dxil'),pb.direct/(h+'.ssa')
    assert prefix=='all'
    return tuple(pb.art/(h+'-all.'+ending)for ending in ['dxil','ssa'])
def emit(task,h,mode,prefix='off',key=None,test=None,tag=None):
    name=h+'-'+prefix+'-'+(tag or mode)
    lib=art/(name+'.dxil');trace=logs/(name+'.log')
    env=pb.environment('off',lib,True)
    env.update(STUDY_MASK_SELECTOR=str(Path(pb.ne.__file__).resolve()),STUDY_PREFIX=prefix,STUDY_VIEW=mode)
    for k in ('STUDY_PREFIX_PICK','STUDY_TRACE','STUDY_VIEW_USE','STUDY_VIEW_BUILD','STUDY_VIEW_NEGATIVE'):
        env.pop(k,None)
    if key:env.update(STUDY_VIEW_BUILD=str(key))
    if test:env.update(STUDY_VIEW_USE=str(test))
    if task=='run' and not trace.exists():
        with trace.open('x') as stream:
            sp.run([compiler,pb.data/(h+'.cdxil'),pb.rows[h]['mode']],cwd=tree,stdout=stream,stderr=stream,
                   env=env,check=True,timeout=90)
    text=trace.read_text();base,ssa=parent(h,prefix)
    for ext in ('.layout','.root'):
        old=(pb.direct/h).with_suffix(ext)
        assert sha(lib.with_suffix(ext))==sha(old),ext
    same=sha(base)==sha(lib)
    assert same==(sha(ssa)==sha(lib.with_suffix('.ssa')))
    if mode in ('off','inspect') or 'view fallback' in text:assert same
    hits,summary=checks(text)
    print(h[:4],prefix,mode,tag,summary,'unchanged',same,'bytes',lib.stat().st_size,flush=True)
    return lib,text,hits,summary,same
if __name__=='__main__':
    task,action,which,*args=sys.argv[1:]
    assert task in ('run','audit')
    if action=='install':install(task,which)
    elif action=='emit':
        for h in target_set(which):
            for m in args:emit(task,h,m)
    else:raise ValueError(action)
