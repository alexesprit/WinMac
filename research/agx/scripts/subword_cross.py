"""Exchange short and long displacements with exact words from positive controls."""
from subword_pairs import *
from subword_template import training,strict,expanded,positions
@lru_cache(None)
def dataset():
    tables={};donors={}
    for c in training:
        x=data(c); seq=strict(x); z=recurrence(x)
        assert len(z)==c
        table={}
        for i,t,k,v in seq:
            assert 0<=v<c-248 and (t[0],v) not in table
            assert (i+int(t[1])<z[0] if t[0]=='w' else i>z[0])
            window=x[i:i+int(t[1])]
            assert pack(bytes.fromhex(k),positions[t],v)==window
            donors.setdefault((t,k,v),(window,c,i))
            table[t[0],v]=(t,k,i)
        assert len(table)==2*max(c-248,0)
        tables[c]=table
    return tables,donors
def options(c,lo,hi):
    tables,source=dataset();T=tables[c]
    result={}
    for s in 'rw':
        a,b=(T[s,v] for v in (lo,hi))
        if all((t,k,v) in source for (t,k,i),v in [(a,hi),(b,lo)]):
            result[s]=(a[0],b[0])
    return result
@lru_cache(None)
def get(c):
    name=f'live-ushort-{c}'
    x=data(c);arc=(m/(name+'.archive')).read_bytes()
    assert arc.count(x)==1 and not info(m/(name+'.obj'))['relocs']
    assert struct.unpack('<512I',(n/(name+'.out')).read_bytes())[::8]==model(c)
    return name,x,arc
def execute(mode,c,lo,hi,kind):
    assert 0<=lo<hi<c-248 and kind in ('w','r','wr') and set(kind)<=options(c,lo,hi).keys()
    name,x,arc=get(c);y=bytearray(x)
    tables,source=dataset();T=tables[c].copy()
    notes=[];forms=[]
    for s in kind:
        for u,v in ((lo,hi),(hi,lo)):
            t,k,i=tables[c][s,u]
            donor,origin,j=source[t,k,v]
            assert len(donor)==int(t[1])
            assert splitbits(donor,positions[t])==(k,v)
            assert splitbits(x[i:i+len(donor)],positions[t])==(k,u)
            y[i:i+len(donor)]=donor
            T[s,v]=(t,k,i)
            notes.append(f'{i}={origin}@{j}')
            forms.append(t)
    edited=strict(bytes(y))
    assert len(edited)==len(T)
    assert all(T[t[0],v]==(t,k,i) for i,t,k,v in edited)
    label=f'hcross-{c}-{lo}-{hi}-{kind}'
    got,archive,stream=reload_variant(mode,name,label,arc.replace(x,y),y)
    expected=model(c,() if kind=='wr' else (lo,hi))
    before=model(c)
    changed=sum(v!=w for v,w in zip(got[::8],before))
    errors=sum(v!=w for v,w in zip(got[::8],expected))
    return [c,lo,hi,kind,'+'.join(forms),'+'.join(notes),changed,errors,archive,stream]
def control(group):
    pilot=[(260,4,11),(272,2,23),(288,24,38),(320,36,71),(350,51,100),(375,77,126)]
    if group=='pilot':
        for a in pilot:yield (*a,'r')
    else:raise ValueError(group)
def record(mode,group,gen=control):
    result=[]
    for args in gen(group):
        q=execute(mode,*args);result.append(q)
        if mode=='run':print(*q[:8],flush=True)
    save(sub/('cross-'+group+'.csv'),'count lo hi op forms donors changed errors archive output',result,mode)
    print(group,len(result),Counter((q[3],q[6],q[7]) for q in result))
if __name__=='__main__':record(*sys.argv[1:])
