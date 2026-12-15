"""Slot permutations with only identical-context donor fields.
Mutate a new copy of the synthetic archive. Never modify retained archives."""
from subword_live import *
from functools import lru_cache
@lru_cache(None)
def inputs(c):return [[val(j*64+i)&65535 for j in range(c)] for i in range(64)]
def model(c,pair=()):
    ans=[]
    for lane,src in enumerate(inputs(c)):
        q=lane+12345
        value=list(src)
        if pair:
            i,j=pair
            value[i],value[j]=value[j],value[i]
        for v in reversed(value):q=((q^v)*16777619)&0xffffffff
        ans.append(q)
    return tuple(ans)
@lru_cache(None)
def details(c):
    base=f'live-ushort-{c}'
    x=data(c);p=(m/(base+'.archive')).read_bytes()
    assert p.count(x)==1 and not info(m/(base+'.obj'))['relocs']
    assert struct.unpack('<512I',(n/(base+'.out')).read_bytes())[::8]==model(c)
    seq=verify_map(c)
    return base,x,p,{(t[0],v):(i,t,k) for i,t,k,v in seq}
def trial(mode,c,lo,hi,kind):
    assert lo<hi and kind in ('w','r','wr')
    base,x,p,lookup=details(c)
    locs=[];forms=[]
    y=bytearray(x)
    for s in kind:
        i,t,k=lookup[s,lo];j,u,r=lookup[s,hi]
        assert t==u and k==r and abs(i-j)>=int(t[1])
        sz=int(t[1])
        y[i:i+sz]=x[j:j+sz]
        y[j:j+sz]=x[i:i+sz]
        locs.extend([i,j]);forms.append(t)
    checked={(t[0],v):i for i,t,k,v in match(bytes(y))}
    assert len(checked)==len(lookup)
    for (s,v),(old,t,k) in lookup.items():
        slot={lo:hi,hi:lo}.get(v,v) if s in kind else v
        assert checked[s,slot]==old
    name=f'hpairs-{c}-{lo}-{hi}-{kind}'
    got,archive,stream=reload_variant(mode,base,name,p.replace(x,y),y)
    expected=model(c,() if kind=='wr' else (lo,hi))
    before=model(c)
    changed=sum(v!=w for v,w in zip(got[::8],before))
    errors=sum(v!=w for v,w in zip(got[::8],expected))
    return [c,lo,hi,kind,'+'.join(forms),'+'.join(map(str,locs)),changed,errors,archive,stream]
def tests(group):
    if group=='pilot':
        for lo,hi in [(0,1),(8,15),(13,48),(10,59)]:
            for kind in ('w','r','wr'):yield 320,lo,hi,kind
    else:raise ValueError(group)
def run(mode,group):
    result=[]
    for spec in tests(group):
        row=trial(mode,*spec)
        if mode=='run':print(*row[:8],flush=True)
        result.append(row)
    save(sub/(group+'-pairs.csv'),'count lo hi op form offsets changed errors archive output',result,mode)
    print(group,len(result),Counter((z[3],z[6],z[7]) for z in result))
if __name__=='__main__':run(*sys.argv[1:])
