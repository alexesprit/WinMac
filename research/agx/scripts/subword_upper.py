"""Confirm that address changes in a uint form permute observable high halves."""
from subword_ir import alternate,sub,scan
from subword_swap import reload_variant
from spill_view import *
from functools import lru_cache
@lru_cache(None)
def model_hi(c,swap=()):
    result=[]
    for i in range(64):
        v=[val(64*j+i)>>16 for j in range(c)]
        if swap:
            s,t=swap;v[s],v[t]=v[t],v[s]
        q=i+12345
        for w0 in reversed(v):q=((q^w0)*16777619)&0xffffffff
        result.append(q)
    return tuple(result)
def pair(c):
    stem=f'high-live-ushort-{c}'
    x=(m/(stem+'.bin')).read_bytes()
    src=(m/(stem+'.archive')).read_bytes()
    assert src.count(x)==1 and not info(m/(stem+'.obj'))['relocs']
    assert struct.unpack('<512I',(n/(stem+'.out')).read_bytes())[::8]==model_hi(c)
    visits=defaultdict(list)
    for i,t,v,ok,last in scan(x):
        visits[t,v].append((i,without(x[i:i+8],t=='w'),ok))
    groups=defaultdict(list)
    for v in range(c-124):
        a,b=visits['w',v],visits['r',v]
        if not(len(a)==len(b)==1 and a[0][2] and b[0][2]):continue
        assert a[0][0]+8<=b[0][0]
        groups[a[0][1],b[0][1]].append(v)
    lo,hi,*_=max(groups.values(),key=len)
    assert max(visits['w',k][0][0]+8 for k in (lo,hi))<=min(visits['r',k][0][0] for k in (lo,hi))
    return stem,lo,hi,x,src,visits
def apply(mode,group):
    pilot=(320,248)
    sizes=pilot if group=='pilot' else [j for j in alternate if j not in pilot]
    out=[]
    for c in sizes:
        stem,a1,b1,x,p,where=pair(c)
        for op in ('r','w','wr'):
            y=bytearray(x);pcs=[]
            for d0 in op:
                i,j=[where[d0,k][0][0] for k in (a1,b1)]
                assert abs(i-j)>=8
                y[i:i+8],y[j:j+8]=x[j:j+8],x[i:i+8]
                pcs.extend([i,j])
            name=f'upper-{c}-{op}'
            got,archive,digest=reload_variant(mode,stem,name,p.replace(x,y),y)
            before=model_hi(c)
            pred=model_hi(c,() if op=='wr' else (a1,b1))
            changed=sum(a!=b for a,b in zip(got[::8],before))
            errors=sum(a!=b for a,b in zip(got[::8],pred))
            row=[c,a1,b1,op,'+'.join(map(str,pcs)),changed,errors,archive,digest]
            out.append(row)
            if mode=='run':print(*row[:7],flush=True)
    save(sub/('upper-'+group+'.csv'),'count lo hi op offsets changed errors archive output',out,mode)
    print(group,len(out),Counter((q[3],q[5],q[6]) for q in out))
if __name__=='__main__':apply(*sys.argv[1:])
