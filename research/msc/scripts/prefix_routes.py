"""Generate both backends from matching, rooted WinMac graph exports."""
from pathlib import Path
import sys,subprocess as sp,hashlib
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'direct/scripts'))
art=root/'msc/artifacts/coeff';log=root/'msc/raw/coeff'
focus='9a6eb0b35e956927'
def stems(h=focus):
    return [h+'-'+k+suffix for k in ['off','eq','uge','all'] for suffix in ['','-own']]
def convert(keys):
    # Same PR58 pipeline as the nested study. Only change the private paths.
    text=(root/'msc/scripts/convert.py').read_text().replace('base=Path(__file__).resolve().parents[2]',
                                                            'base=Path(__file__).resolve().parents[3]')
    text=text.replace("work=base/'msc/artifacts'","work=base/'msc/artifacts/coeff'").replace("folder=base/'replay/artifacts'","folder=work")
    tool=art/'convert.py';tool.write_text(text)
    sp.run([sys.executable,tool,*keys],check=True)
def library(k,route):
    return art/(k+('.metallib' if route=='msc' else '-rt.metallib'))
def generate(route,keys):
    if route=='msc':convert(keys)
    elif route=='direct':
        import rt_air
        rt_air.a=art
        for name in keys:rt_air.generate(name)
    else:raise ValueError(route)
    for k in keys:
        lib=library(k,route)
        print(route,k,lib.stat().st_size,hashlib.sha256(lib.read_bytes()).hexdigest()[:14],flush=True)
if __name__=='__main__':generate(sys.argv[1],sys.argv[2:] or stems())
