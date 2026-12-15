"""Inspect AIR embedded in the probe archive itself."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'air/scripts'))
from container_air import unwrap
from operands import out,sp,struct
D=Path(sp.check_output(['xcrun','-f','metal-as'],text=True).strip()).parent
def ir(arc):
    ar=arc.read_bytes()
    _,_,p,size,_=struct.unpack_from('>5I',ar,8)
    b=ar[p:p+size]
    assert b[:4]==b'MTLB' and struct.unpack_from('<Q',b,16)[0]==size
    arc.with_suffix('.metallib').write_bytes(b)
    bc=unwrap(b)
    ll=sp.check_output([D/'metal-opt','-S','-o','-','-'],input=bc).decode()
    arc.with_suffix('.ll').write_text(ll)
    return ll
if __name__=='__main__':
    for name in sys.argv[1:]:
        s=ir(out/(name+'.archive'))
        print(name,s.count('  br i1'),s.count('select i1'),s.count('call '))
