"""Vary only MSL deployment version and retain compiler inputs and helper names."""
from matrix_inputs import *
def version(task,tag,target,source,includes=()):
    assert re.fullmatch('26[.][026]',target)
    out=data/tag;dest=raw/tag
    if task=='run':
        for path in out,dest:path.mkdir(exist_ok=True)
    commands=[['metal','-std=metal4.0','-fno-fast-math','-mmacosx-version-min='+target,
        '-fmodules-cache-path='+str(data/'cache'),'-c',str(src/source),'-o','shader.air'],
        ['metal','shader.air','-o','shader.metallib'],
        ['metal-opt','-S','-passes=verify','shader.air','-o','shader.ll']]
    if task=='run'and not (dest/'build.json').exists():
        with (dest/'compile.log').open('x')as f:
            for cmd in commands:sp.run(cmd,cwd=out,stdout=f,stderr=f,check=True)
    files=[src/source,*[src/k for k in includes],Path(shutil.which('metal')),Path(shutil.which('metal-opt'))]
    identity={'inputs':{str(p):sha(p) for p in files},'commands':commands,
        'outputs':{k:sha(out/k) for k in ('shader.air','shader.ll','shader.metallib')}}
    assign(task,dest/'build.json',json.dumps(identity,indent=2))
    ir=(out/'shader.ll').read_text()
    assert re.search('target triple = "air.*apple-macosx'+target.replace('.','[.]')+r'[.]0"',ir)
    for s in ir.splitlines():
        if s.startswith('declare ')and 'get_coordinate' in s:print(s.split('@')[-1].split('(')[0])
    return out,dest
if __name__=='__main__':
    task,tag,target,*rest=sys.argv[1:]
    locations(task)
    version(task,tag,target,*(rest or ['matrix_reuse.metal',['matrix_controls.metal','matrix_hardware.metal']]))
