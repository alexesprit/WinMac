"""Isolated canonical sampler-outside, image-inside waterfall prototype."""
from first_panel import *
from waterfall import names
tree=a/'inner'
fixtures=a/'waves'
cases=['same','i2','i8','i32','s2i4','s4i8']
def install():
    tree.mkdir(exist_ok=True)
    git=lambda *a:sp.check_output(['git',*a],cwd=root.parent)
    sp.run(['tar','-xf','-','-C',tree],input=git('archive','781f76d','Cargo.toml','Cargo.lock','crates/winmac-shader','crates/winmac-metal-host','crates/winmac-metal-proto'),check=True)
    edit(tree/'Cargo.toml','"crates/*", "apps/*", "xtask"','"crates/*"')
    examples=tree/'crates/winmac-shader/examples'
    examples.mkdir(exist_ok=True)
    shutil.copyfile(root/'msc/src/vote_emit.rs',examples/'vote_emit.rs')
    (examples/'study_layout.rs').write_bytes(git('show','781f76d:crates/winmac-gpu/src/pipeline/layout.rs'))
    p=tree/relative
    r=p.parent/'resource.rs'
    mark='            out.waterfall.loads.extend(loads);\n        }'
    edit(r,mark,mark+'\n'+(root/'msc/src/inner.inc').read_text())
    mark='    fn waterfall(\n        &self,\n        b: usize,\n        accesses: &[usize],\n        reads: &[Value],\n    ) -> Result<Waterfall, &\'static str> {'
    edit(r,mark,mark+'''
        self.waterfall_checked(b,accesses,reads,false)
    }
'''+(root/'msc/src/inner_retry.inc').read_text()+mark.replace('fn waterfall(', 'fn waterfall_checked(').replace('reads: &[Value],','reads: &[Value], inner:bool,'))
    edit(r,'            return Err(RETRY);','            if !inner || self.inner_retry(b,access).is_none() {return Err(RETRY)}')
    edit(p/'mod.rs','#[cfg(all(test, windows))]\nmod waterfall_tests;','#[cfg(test)]\nmod waterfall_tests;')
    s=(p/'waterfall_tests.rs').read_text()
    s=s[:s.index('use windows::')]+'use super::{HostShader,lower};\n'+s[s.index('use crate::native'):]
    s=s[:s.index('    if let Ok(mut v) = validator::')]+'    shader\n}\n'+(root/'msc/src/inner.rs').read_text()
    s=s.replace('host_wave32: false','host_wave32: true').replace('narrow_waves: false','narrow_waves: true').replace('rsrc2: 2 << 1,','rsrc2: 2 << 1 | 1 << 7,').replace('ResourceType::Uav, 16','ResourceType::Uav, 256')
    s=s.replace('    assert_eq!(lowered.nonuniform_handles, nonuniform_handles);\n    assert!(!lowered.wave_ops);','''    eprintln!("handles {} waves {} {:?}",lowered.nonuniform_handles,lowered.wave_ops,res.waterfall);
    let _ = nonuniform_handles;''')
    s=s.replace('    let st = structure::structure','''    if std::env::var_os("TRACE_INNER").is_some() {for b in &p.blocks{for i in &b.insts{eprintln!("{} {:?}",i.name(),i.fields)}}}
    let st = structure::structure''')
    s=s.replace('        let f=dst.join(','''        if std::env::var_os("STUDY_CONTROLS").is_some(){
            if name=="i8"{perturb(&w,outer,inner);}
            continue;
        }
        let f=dst.join(''')
    (p/'waterfall_tests.rs').write_text(s+(root/'msc/src/inner_controls.rs').read_text())
def test(cap=0):
    for name in ('base','inner'):
        env=dict(os.environ,INNER_OUT=str(fixtures),VARIANT=name)
        if cap:env.update(VARIANT=name+str(cap),WINMAC_SHADER_LOOP_LIMIT=str(cap))
        if name=='inner':env['STUDY_INNER']='1'
        sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--features','diagnostics','--lib','nested_images','--','--nocapture'],cwd=tree,env=env,check=True)
    if cap:return
    for c in cases:
        assert (fixtures/f'tex_{c}_base.gfx').read_bytes()==(fixtures/f'tex_{c}_inner.gfx').read_bytes()
        print(c,'changed',(fixtures/f'tex_{c}_base.dxil').read_bytes()!=(fixtures/f'tex_{c}_inner.dxil').read_bytes())
def controls():
    sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','nested_images','--','--nocapture'],cwd=tree,
           env=dict(os.environ,STUDY_INNER='1',STUDY_REORDER='1',STUDY_CONTROLS='1',VARIANT='ctrl',INNER_OUT=str(fixtures)),check=True)
    sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','resource::tests::'],cwd=tree,
           env=dict(os.environ,STUDY_INNER='1',STUDY_REORDER='1'),check=True)
def compile():
    sp.run(['cargo','build','--offline','-q','--release','-p','winmac-shader','--example','vote_emit'],cwd=tree,check=True)
def convert(suffix=''):
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*[f'tex_{c}_{v}{suffix}' for c in cases for v in ['base','inner']]],check=True)
if __name__=='__main__':
    for cmd in sys.argv[1:]:dict(install=install,controls=controls,test=test,cap=lambda:test(40),cconvert=lambda:convert(40),compile=compile,convert=convert)[cmd]()
