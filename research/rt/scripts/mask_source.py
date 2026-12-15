"""Compile the prior compile-only HLSL study, plus negative controls with no lane predicate."""
from pathlib import Path
import sys,subprocess as sp,os
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'msc/scripts'))
from waves import dx,d,dll
def original(file):
    return sp.check_output(['git','show','174dd03:tools/metal/msc-probes/rt-study/hot/'+file],text=True,cwd=base.parent)
def items():
    h=original('mask.hlsl')
    for k in [1,2,3,5]:yield 'pass'+str(k),k,h
    # Equivalent to visiting the union, with all lanes doing work per selected bit.
    for k in [1,2,3]:yield 'all'+str(k),k,h.replace('if(own&(1u<<bit)){','{')
if __name__=='__main__':
    if 'source' in sys.argv:
        for tag,mode,src in items():
            f=d/('profile_'+tag+'.hlsl')
            f.write_text(src)
            sp.run([dx,'-T','cs_6_6','-E','main','-Fo',f.with_suffix('.dxil'),f,'-DMODE='+str(mode)],env=dict(os.environ,DXC_LIB=str(dll)),check=True)
            print(tag,f.with_suffix('.dxil').stat().st_size)
    if 'convert' in sys.argv:
        sp.run([sys.executable,base/'msc/scripts/convert.py','--waves',*['profile_'+n for n,_,_ in items()]],check=True)
