"""Observed resource vector in compute table field 4, separate from field 2 preloads."""
from base_case import *
def base_fields(b):
    c=meta.table(b,meta.table(b)[0])
    p=c[4];v=p+get(b,p);count=get(b,v)
    assert 0<=v<=v+4+count*4<=len(b)
    return [meta.table(b,v+4*(j+1)) for j in range(count)]
def describe(b,t):
    return (b[t[0]] if 0 in t else 0,meta.numeric(b,t,1),meta.numeric(b,t,2),b[t[3]] if 3 in t else 0)
def view(b):return [describe(b,t) for t in base_fields(b)]
def observed(b):
    return [(i,b[i:i+8]) for i in range(0,len(b)-7,2) if b[i]&15==15 and b[i+2]==3]
def predict(e,bindings):
    d=sections(e);b=d['__GPU_METADATA'];r=view(b);z=observed(d['main'])
    expect=[(5,j,2*k,int(j==1)) for k,j in enumerate(sorted(set(bindings)|{1}))]
    assert r==expect
    fields={slot:2*off for _,slot,off,_ in r}
    v=[q[1] for _,q in z]
    return b,d['main'],fields,v
def simple(task):
    data=[]
    for e in direct():
        _,kind,n,j=e.name.split('-');n=int(n);j=int(j)
        b,q,t,v=predict(e,[j])
        assert v==[t[j],t[1]]
        if j in (0,2):continue
        o=form(2,n,{'d':'device','c':'constant'}[kind])
        m=sections(o)['__GPU_METADATA']
        rec,=[item for item in base_fields(m) if describe(m,item)[1]==2]
        y=bytearray(m);struct.pack_into('<I',y,rec[1],j)
        assert len(diff(m,bytes(y)))==1
        data.append(substitute(task,'remap',o,e,'__GPU_METADATA',m,bytes(y),['__GPU_METADATA']))
    save(logs/'base-remap.csv',spec,data,task)
def selected(task):
    data=[]
    for layout in first_three:
        for r in (0,1):
            for pos in range(3):
                e=witness(layout,pos,bool(r))
                b,body,f,v=predict(e,layout)
                assert v==[f[j] for j in [*layout,1,layout[pos],1]],(layout,v)
                assert body==sections(witness(layout,pos,not r))['main']
                pc,inst=observed(body)[4]
                assert inst[4:]==bytes.fromhex('180210c0')
                for y in range(3):
                    if y==pos:continue
                    donor=witness(layout,y,bool(r));k=pc+1
                    q=body[:k]+bytes([f[layout[y]]])+body[k+1:]
                    data.append(substitute(task,'operand',e,donor,'main',body,q,['main','__TEXT']))
    save(logs/'base-select.csv',spec,data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    simple(task);selected(task)
