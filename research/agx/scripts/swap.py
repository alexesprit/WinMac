"""Synthetic archives only, only substitute complete compiler-generated differences."""
from deltas import *
def swap(src,target):
    x,y=raw(src),raw(target)
    pos=diff(x,y)
    assert len(x)==len(y) and 0<len(pos)<=10 and pos[-1]-pos[0]<16
    b=(dest/(src+'.archive')).read_bytes()
    assert b.count(x)==1
    out=dest/(src+'-as-'+target+'.archive')
    out.write_bytes(b.replace(x,y))
    run(src,out,'load',target)
    print(src,target,','.join(f'{i}:{x[i]:02x}>{y[i]:02x}' for i in pos),'PASS',flush=True)
if __name__=='__main__':
    for g in groups+['load1 load2','floatmin floatmax','rsum rsh1','gsum gsh31']:
        first,*rest=g.split()
        for target in rest:
            if len(raw(first))==len(raw(target)) and 1<=len(diff(raw(first),raw(target)))<=10:swap(first,target)
