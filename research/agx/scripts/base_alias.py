"""Keep a pointer in SSA across synchronization in an immutable synthetic argument table."""
from base_bar import *
import bank_air as ba
def ordinary(kind,n,m):
    layout=layouts0[n]
    if n and m=='dev':return first_level(kind,layout,0)
    return call(kind,layout,0,m)
def cached(n,m):
    old=ordinary('device',n,m);code=old.text
    assert code.count('t.ref[')==2
    pos=code.index('out[i+64]')
    t=code[:pos]+'device const uint *ptr=t.ref;'+code[pos:].replace('t.ref[','ptr[')
    return Example(f'kept-{n}-{m}',t,old.readout)
def cases():
    for n in [0,1,3,5]:
        for m in ('none','tg','dev','simd'):yield n,m
def pointer(t):
    return [x for x in t.splitlines() if ' = load i32 addrspace(1)*,' in x]
def survey_alias(task):
    data=[]
    for n,m in [*cases(),*((k,'plain') for k in (0,1,3,5))]:
        a=ordinary('device',n,m);b=ordinary('constant',n,m)
        for e in [a,b]+([] if m=='plain' else [cached(n,m)]):
            lib,t=ba.original(task,e);d=sections(e)
            b0=d['__GPU_METADATA'];k=observed(d['main'])
            items=[entry(b0,i) for i in records(b0)]
            barrier=re.findall(r'tail call void (@air\.[^(]+\.barrier\([^)]+\))',t)
            assert len(barrier)==int(m!='plain')
            expected=2 if e==a and m!='plain' else 1
            assert len(pointer(t))==expected
            for i in [0,1]:assert sha(e.path(f'{i}.out'))==sha(a.path(f'{i}.out'))
            data.append([n,m,e.name,sha(lib),sha(e.path('ll')),len(pointer(t)),t.count(' = load '),','.join(barrier),len(d['main']),
                         int(d['main']==sections(b)['main']),int(d['main']==sections(a)['main']),
                         sum(z[4]==152 for _,z in k),json.dumps(decode_window(d['prefix'][12:26])),
                         json.dumps(items),*meta.decode(b0)[:4],sha(d['main']),sha(d['prefix'])])
    save(logs/'base-alias.csv','n mode name mtl ir refs loads barrier main constant device indirect prefix_load items f0 f1 f3 f14 code prefix',data,task)
    print(Counter((r[5],r[9],r[10],r[11],r[12]) for r in data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    bh.construct(task,'base-cache',[cached(n,m) for n,m in cases()])
    survey_alias(task)
