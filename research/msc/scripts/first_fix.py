"""Private capability-gated correctness reference, no change to production."""
from first import *
import shutil
src=tree/'crates/winmac-shader/src/emit/lower.rs'
out=tree/'explicit'
def buildfix():
    out.mkdir(exist_ok=True)
    raw=sp.check_output(['git','show','781f76d:crates/winmac-shader/src/emit/lower.rs'],cwd=root.parent,text=True)
    mark='                // shortcut: without console lanes, the first lane of the host'
    assert raw.count(mark)==1
    gate='                n.starts_with("ds_swizzle")'
    assert raw.count(gate)==1
    if '--skip-gate' not in sys.argv:
        raw=raw.replace(gate,gate+'''
                    || (x.host_wave32 && !x.native.wave64 && n == "v_readfirstlane_b32"
                        && std::env::var_os("STUDY_FIRST").is_some())''')
    src.write_text(raw.replace(mark,(root/'msc/src/first.inc').read_text()+mark))
    sp.run(['cargo','test','--offline','-q','-p','winmac-shader','--lib','first_lane_metal','--','--nocapture'],
           cwd=tree,env=dict(os.environ,CROSS_OUT=str(out),STUDY_FIRST='1'),check=True)
    for p in sorted(out.glob('cross_*.dxil')):
        assert p.with_suffix('.gfx').read_bytes()==(ext/p.with_suffix('.gfx').name).read_bytes()
        print(p.name,'changed',p.read_bytes()!=(ext/p.name).read_bytes())
        for suf in ['.dxil','.gfx','.label','.expected']:
            shutil.copyfile(p.with_suffix(suf),out/('corrected_'+p.with_suffix(suf).name))
def convertfix():
    files=sorted(out.glob('corrected_*.dxil'))
    assert len(files)==20
    for p in files:(d/p.name).write_bytes(p.read_bytes())
    sp.run([sys.executable,root/'msc/scripts/convert.py','--waves',*[p.stem for p in files]],check=True)
def runfix():
    prepare()
    execute(sorted(out.glob('corrected_*.dxil')),'crosslane-fixed')
if __name__=='__main__':{'build':buildfix,'convert':convertfix,'run':runfix}[sys.argv[1]]()
