"""Install the selector hook only into a disposable, post-lowering compiler."""
from ssa_masks import *
from rt_graph import tree as base_tree,relative,data,os,shutil,edit
tree=dest/'compiler'
exe=tree/'target/release/examples/vote_emit'
rt=root/'rt/src'
def build():
    if not tree.exists():shutil.copytree(base_tree,tree,ignore=shutil.ignore_patterns('target','compiled','synthetic'))
    source=tree/relative
    for rel in ['bitcode.rs','shader.rs','../../examples/vote_emit.rs']:
        shutil.copyfile(base_tree/relative/rel,source/rel)
    shutil.copyfile(rt/'ssa_study.rs',source/'bitcode/ssa_study.rs')
    edit(source/'bitcode.rs','mod study_export;','mod study_export;\nmod ssa_study;')
    hook='        if std::env::var_os("STUDY_SSA").is_some() {'
    edit(source/'shader.rs',hook,'''        if std::env::var_os("STUDY_MASK_MODE").is_some() {
            assert!(self.mesh.is_none() && self.gs.is_none() && !self.pixel);
            self.m.study_local_masks(self.threads.unwrap(), self.lds_dwords, ud_size);
            if let Some(p)=std::env::var_os("STUDY_SAVE_LIVE") {
                std::fs::write(p,self.m.study_export(self.threads.unwrap(),self.lds_dwords,ud_size)).unwrap();
            }
        }
'''+hook)
    example=source/'../../examples/vote_emit.rs'
    edit(example,'"STUDY_SSA"','"STUDY_MASK_OUTPUT"')
    edit(example,'b"compute "','b"DXBC"')
    edit(example,'fs::write(stem,shader.dxil).unwrap();',
         'let wrapped=winmac_shader::emit::root::with_root_signature(&shader.dxil,&root.serialize()).unwrap();\n    fs::write(stem,wrapped).unwrap();')
    with (out/'build.log').open('w') as log:
        sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,stdout=log,stderr=log,check=True)
def environment(mode,f,live=False):
    env=dict(os.environ,STUDY_DEMAND='0',STUDY_VOTES='0',STUDY_READERS='off',STUDY_SCOPE='off',STUDY_LDS='off',
             STUDY_MASK_OUTPUT=str(f),STUDY_MASK_SELECTOR=str(root/'rt/scripts/ssa_plugin.py'),
             STUDY_MASK_PYTHON=sys.executable,STUDY_MASK_MODE=mode,STUDY_STABLE_INPUTS='checked')
    env.pop('STUDY_SSA',None)
    if live:env['STUDY_SAVE_LIVE']=str(f.with_suffix('.ssa'))
    else:env.pop('STUDY_SAVE_LIVE',None)
    return env
def case(h,m,live=True):
    f=dest/f'{h}-{m}.dxil';log=out/(f.stem+'.log')
    with log.open('w') as o:
        sp.run([exe,data/(h+'.cdxil'),rows[h]['mode']],cwd=tree,env=environment(m,f,live),
               stdout=o,stderr=o,check=True,timeout=90)
    want=[q for q in csv.DictReader((out/'guards.csv').open()) if q['hash']==h and q['result']=='eligible']
    hits=re.findall(r'^local-mask \w+ (\d+) (\d+) (\d+)$',log.read_text(),re.M)
    expected=[tuple(q[key][1:] for key in ['union','broadcast','source']) for q in want]
    if m=='off':expected=[]
    assert hits==expected,(f.stem,hits,expected)
    assert f.with_suffix('.root').read_bytes()==file(h,'.root').read_bytes()
    assert f.with_suffix('.layout').read_bytes()==(direct/(h+'.layout')).read_bytes()
    same=sha(f)==sha(file(h,'.dxil'))
    assert same==(m in ['off','inspect'] or not expected),(h,m,same)
    if live and m in ['off','inspect']:assert sha(f.with_suffix('.ssa'))==sha(direct/(h+'.ssa'))
    print(f.stem,len(hits),f.stat().st_size,'identical',same,flush=True)
    return [h,m,len(hits),f.stat().st_size,sha(f),same,sha(file(h,'.dxil'))]
if __name__=='__main__':
    if 'build' in sys.argv:build()
    if sys.argv[1]=='emit':
        h=identify(sys.argv[2])
        for m in sys.argv[3:]:case(h,m)
