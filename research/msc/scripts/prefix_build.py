"""Build only the disposable study copy. Keep the runtime source tree unchanged."""
from pathlib import Path
import sys,shutil,subprocess as sp,os,re,json,csv
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'rt/scripts'))
import nested_emit as ne
from ssa_build import environment,data,relative,rows,direct,file,sha
art=root/'msc/artifacts/coeff';log=root/'msc/raw/coeff'
for p in art,log:p.mkdir(exist_ok=True)
tree=art/'compiler';binary=tree/'target/release/examples/vote_emit'
focus='9a6eb0b35e956927'
def build(label):
    if not tree.exists():
        shutil.copytree(ne.tree,tree,ignore=shutil.ignore_patterns('target','*.dxil','*.ssa','*.cdxil'))
    source=tree/relative
    opt=Path('bitcode/opt.rs')
    orig=(ne.tree/relative/opt).read_text()
    (source/opt).write_text(orig+'\nmod study_prefix;\n')
    impl='prefix_inspect.inc' if label=='first' else 'study_prefix.rs'
    shutil.copyfile(root/'msc/src'/impl,source/'bitcode/opt/study_prefix.rs')
    if label!='first':shutil.copyfile(root/'msc/src/prefix_checks.inc',source/'bitcode/opt/prefix_checks.inc')
    old='            if let Some(p)=std::env::var_os("STUDY_SAVE_LIVE") {'
    text=(ne.tree/relative/'shader.rs').read_text()
    assert text.count(old)==1
    (source/'shader.rs').write_text(text.replace(old,'            self.m.study_prefix();\n'+old))
    with (log/(label+'-build.log')).open('w') as f:
        sp.run(['cargo','build','--release','--offline','-p','winmac-shader','--example','vote_emit'],cwd=tree,stdout=f,stderr=f,check=True)
    print(binary,sha(binary))
def names(h,mode,owner):
    k=h+'-'+mode+('-own' if owner else '')
    return art/(k+'.dxil'),log/(k+'.log')
def invoke(h,mode,owner,emit=True,pick=None):
    lib,path=names(h,mode,owner)
    env=environment('local' if owner else 'off',lib,True)
    env.pop('STUDY_TRACE',None)
    env.update(STUDY_MASK_SELECTOR=str(Path(ne.__file__).resolve()),STUDY_PREFIX=mode)
    env.pop('STUDY_PREFIX_PICK',None)
    if pick is not None:
        assert pick and mode in ('visited','dormant')
        env.update(STUDY_PREFIX='profile',STUDY_PREFIX_PICK=','.join(map(str,pick)))
    if emit:
        with path.open('w') as f:
            sp.run([binary,data/(h+'.cdxil'),rows[h]['mode']],cwd=tree,stdout=f,stderr=f,env=env,timeout=90,check=True)
    old=ne.tools(h)[0] if owner else file(h,'.dxil')
    for ext in ('.layout','.root'):assert sha(lib.with_suffix(ext))==sha((old if owner else direct/h).with_suffix(ext))
    same=sha(lib)==sha(old)
    assert same==(sha(lib.with_suffix('.ssa'))==sha((old.with_suffix('.ssa') if owner else direct/(h+'.ssa'))))
    return lib,path,same
if __name__=='__main__':
    if sys.argv[1]=='build':build(sys.argv[2])
    else:
        for mode in sys.argv[2:]:
            for owner in (False,True):
                lib,path,same=invoke(focus,mode,owner,sys.argv[1]=='run')
                print(mode,owner,same,lib.stat().st_size,sha(lib)[:14])
