"""Prepare isolated DXIL/MSC and SSA/AIR probes from one compute function."""
from rt_graph import *
mode=next((k for k in ('line','vertical','explicit') if '--'+k in sys.argv),'')
if mode:sys.argv.remove('--'+mode)
stem={'line':'rtline','vertical':'rtquad','explicit':'rtlevel','':'rtcase'}[mode]
def build(dest=a,verify=False):
    d=tree/relative
    shutil.copyfile(root/'direct/src/rt_fixture.rs',d/'rt_fixture.rs')
    mod=d/'mod.rs'
    if 'mod rt_fixture;' not in mod.read_text():
        with mod.open('a') as f:f.write('\n#[cfg(test)] mod rt_fixture;\n')
    for label in ['dx','ssa']:
        env=dict(os.environ,RT_FIXTURE=str(dest))
        env.pop('STUDY_SSA',None)
        for feature in ('LINE','VERTICAL','EXPLICIT'):
            env.pop('RT_'+feature,None)
        if mode:env['RT_'+mode.upper()]='1'
        if label=='ssa':env['STUDY_SSA']='1'
        with ((dest if verify else r)/(stem+'-'+label+'.log')).open('w') as out:
            sp.run(['cargo','test','--offline','-p','winmac-shader','--lib','emit::rt_fixture::emit_rt_case','--','--nocapture'],cwd=tree,env=env,stdout=out,stderr=out,check=True)
        assert (dest/(stem+'.'+('dxil' if label=='dx' else 'ssa'))).is_file()
def verify():
    import tempfile
    with tempfile.TemporaryDirectory(dir=a) as td:
        build(Path(td),True)
        for ext in ['ssa','layout','dxil']:
            name=stem+'.'+ext
            assert sha(Path(td)/name)==sha(a/name),name
    print(stem,'identical graph, layout and DXIL')
def convert():
    src=(root/'msc/scripts/convert.py').read_text()
    cmd=a/'convert.py'
    cmd.write_text(src.replace('parents[2]','parents[3]').replace("folder=base/'replay/artifacts'","folder=base/'direct/artifacts/rt'"))
    sp.run([sys.executable,cmd,stem],check=True)
if __name__=='__main__':
    for action in sys.argv[1:]:
        assert action in ('build','convert','verify')
        globals()[action]()
