"""Inspect the resource analysis responsible for the loops before changing any proof."""
from ssa_build import *
import ssa_build
import water_build as water
b=water.b;l=water.l
tree=b/'compiler';binary=tree/'target/release/examples/vote_emit'
resource='crates/winmac-shader/src/resource.rs'
def build(patch=False):
    if not tree.exists():
        shutil.copytree(ssa_build.tree,tree,ignore=shutil.ignore_patterns('target','*.cdxil','*.dxil','*.ssa'))
    for rel in [resource,Path(relative)/'lower.rs']:
        shutil.copyfile(ssa_build.tree/rel,tree/rel)
    needle='        if let Ok(proof) = t.waterfall(block, &accesses, &reads) {'
    text=(rt/'water_trace.inc').read_text()
    edit(tree/resource,needle,text+needle)
    trace='    let t = Tracer::new(p, layout, stage, lanes)?;'
    edit(tree/resource,trace,trace+'\n'+(rt/'water_heads.inc').read_text())
    if patch:
        import water_patch
        water_patch.apply(tree)
    name='patched' if patch else 'initial'
    with (l/('build-'+name+'.log')).open('w') as log:
        sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,stdout=log,stderr=log,check=True)
def emit(h,key,trace=False):
    tag=h+'-'+key;path=b/(tag+'.dxil');log=l/(tag+'.log')
    env=environment('local' if 'local' in key else 'off',path,True)
    env.pop('STUDY_TRACE',None)
    if trace:env['STUDY_DIM_TRACE']='1'
    else:env.pop('STUDY_DIM_TRACE',None)
    env['STUDY_DIM_MODE']=key
    with log.open('w') as output:
        sp.run([binary,data/(h+'.cdxil'),rows[h]['mode']],env=env,cwd=tree,
               stdout=output,stderr=output,check=True,timeout=90)
    assert sha(path.with_suffix('.root'))==sha(file(h,'.root'))
    assert sha(path.with_suffix('.layout'))==sha(direct/(h+'.layout'))
    s=path.with_suffix('.ssa')
    same=sha(path)==sha(file(h,'.dxil'))
    if key in ['check','base']:assert same and sha(s)==sha(direct/(h+'.ssa'))
    print(tag,path.stat().st_size,same,log.read_text().count('dimension b'),flush=True)
    return path
if __name__=='__main__':
    for opt in sys.argv[1:]:
        if opt in ('build','patch'):build(opt=='patch')
        else:emit(identify('9a6e'),opt,True)
