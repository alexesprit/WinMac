"""Compare float read, half read, packed load, and RGBA16Float texture round trip."""
from pathlib import Path
import collections,struct

def analyze(path):
    n=4*65536
    d=memoryview(path.read_bytes())
    assert len(d)==32*n
    h=d[:2*n].cast('H')
    assert all(h[4*i+k]==(i*(2*k+1)+157*k)&65535 for i in range(65536) for k in range(4))
    v=d[2*n:30*n].cast('I')
    rgba=d[30*n:].cast('H')
    result={}
    names='float half_widen raw_widen rtz narrow half raw store'.split()
    for j,name in enumerate(names):
        c=collections.Counter()
        first={}
        values=rgba if j==7 else v[j*n:(j+1)*n]
        for x,y in zip(h,values):
            a=x&32767
            kind=('sNaN' if a<0x7e00 else 'qNaN') if a>0x7c00 else 'inf' if a==0x7c00 else 'zero' if a==0 else 'subnormal' if a<0x400 else 'normal'
            if j<3:
                expected=(x>>15<<31)|0x7f800000|((a&1023)<<13) if a>0x7c00 else struct.unpack('<I',struct.pack('<f',struct.unpack('<e',struct.pack('<H',x))[0]))[0]
            else:expected=x
            if expected!=y:
                c[kind]+=1
                first.setdefault(kind,(hex(x),hex(y)))
        print(path.stem,name,'vs literal bits',dict(c),first)
        result[name]=dict(c)
    for a,b in [(0,1),(0,2),(3,4),(3,5),(3,6),(3,7)]:
        av=v[a*n:(a+1)*n]
        bv=rgba if b==7 else v[b*n:(b+1)*n]
        result[names[a]+'_'+names[b]]=sum(x!=y for x,y in zip(av,bv))
        print(' ',names[a],names[b],result[names[a]+'_'+names[b]])
    return result

if __name__=='__main__':
    for mode in ('fast','safe'): analyze(Path(f'air/raw/texels-{mode}.bin'))
