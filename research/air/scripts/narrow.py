"""Experimental narrow-site ablations. Restricted to checked integer RNE chains."""
from passes import *
import re
def transform(text,mode):
    lines=text.splitlines()
    def var(i):return lines[i].split()[0]
    changed=0
    for start,l in enumerate(lines):
        if not re.search(r' = (fadd float|fmul float|call .*@air.fma.f32)',l):continue
        x=var(start);bits=var(start+1)
        assert lines[start+1].endswith('bitcast float '+x+' to i32')
        k=next(j for j in range(start+2,start+50) if lines[j].endswith(', 32256'))
        assert lines[k-2].endswith('lshr i32 '+bits+', 13')
        assert lines[k-1].endswith('and i32 '+var(k-2)+', 511')
        assert lines[k-3].endswith(', 2139095040') and 'icmp ugt' in lines[k-3]
        assert lines[k-5].endswith(', 947912704')
        assert f'select i1 {var(k-3)}, i32 {var(k)}, i32 {var(k-4)}' in lines[k+1]
        a='%alt'+str(changed)
        code=f"""  {a}h = fptrunc float {x} to half
  {a}i = bitcast half {a}h to i16
  {a}w = zext i16 {a}i to i32
"""
        if mode=='guard':
            code+=f'  {a}m = and i32 {a}w, 32767\n'
            lines[k+1]=code+lines[k+1].rsplit(' ',1)[0]+' '+a+'m'
        else:
            high='shl i32' in lines[k+2]
            end=k+(4 if high else 3 if ', 65535' in lines[k+2] else 2)
            assert ' = or i32 ' in lines[end]
            # Original sign+payload expression stays live only on NaN.
            v=var(end)
            code+=lines[end].replace(v+' =',a+'old =')+'\n'
            native=a+'w'
            if high:
                code+=f'  {a}s = shl i32 {native}, 16\n'
                native=a+'s'
            if mode in ('select','uno'):
                if mode=='uno':lines[k-3]=f'  {var(k-3)} = fcmp uno float {x}, {x}'
                code+=f'  {v} = select i1 {var(k-3)}, i32 {a}old, i32 {native}'
                # Drop the unreachable finite side of the original expression.
                lines[k+1]=f'  {var(k+1)} = or i32 {var(k)}, 0'
            elif mode=='unsafe':
                code+=f'  {v} = or i32 {native}, 0'
            else:raise ValueError(mode)
            lines[end]=code
        changed+=1
    print(mode,changed)
    assert changed
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    src=sys.argv[1]
    for mode in sys.argv[2:]:
        ll=transform(Path(src+'-typed.original.ll').read_text(),mode)
        Path(src+'-'+mode+'.input.ll').write_text(ll)
        write(src,src+'-'+mode,'function(dce)',ll)
