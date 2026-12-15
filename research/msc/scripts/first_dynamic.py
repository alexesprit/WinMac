from first_fix import *
sys.path.insert(0,str(root/'direct/scripts'))
import full_run
programs=['guard','branch','guardExec','branchExec','nested']
def build():
    f=tree/'crates/winmac-shader/src/emit/f16_host_tests.rs'
    src=sp.check_output(['git','show','781f76d:crates/winmac-shader/src/emit/f16_host_tests.rs'],text=True,cwd=root.parent)
    src=src[:src.index('#[cfg(windows)]\nmod gpu')] + 'mod gpu {\n    use super::super::HostShader;\n' + src[src.index('    use super::*;',src.index('mod gpu {')):]
    src=src[:src.index('        if let Ok(mut v) =',src.index('    fn probe(body:'))]+'        shader\n    }\n}\n'
    i=src.index('    fn probe(body:')
    j=src.index('        let p = ir::build(',i)
    s=(src[:i]+(root/'msc/src/first_dynamic.rs').read_text()+'\n'+src[i:j]+'''
        LIVE_CAPTURE.with(|s|{
            if let Some(stem)=s.borrow_mut().take(){std::fs::write(stem.with_extension("gfx"),&native.code).unwrap();}
        });
''' +src[j:]).replace('host_wave32: false','host_wave32: true').replace('narrow_waves: false','narrow_waves: true')
    f.write_text(s)
    for fixed in (False,True):
        env=dict(os.environ,FIRST_OUT=str(d));env.pop('STUDY_FIRST',None)
        if fixed:env['STUDY_FIRST']='1'
        sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','first_dynamic','--','--nocapture'],cwd=tree,check=True,env=env)
    for name in programs:
        for ext in ('gfx','dxil'):
            raw=[(d/f'live_{name}_{k}.{ext}').read_bytes() for k in ('base','fixed')]
            assert (raw[0]==raw[1])==(ext=='gfx'),(name,ext)
def convert_all():
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*[f'live_{p}_{k}' for p in programs for k in ('base','fixed')]],check=True)
if __name__=='__main__':(build if sys.argv[1]=='build' else convert_all)()
