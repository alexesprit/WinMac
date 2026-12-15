"""Vary the synchronization scope with exactly the same read-only pointer and outputs."""
from base_indirect import *
def call(kind,layout,choice,mode):
    if not layout:
        assert choice==0
        e=first_level(kind,(),0)
        t=e.text.replace('out[i]=t.ref[i+320];','out[i+64]=t.ref[i];threadgroup_barrier(mem_flags::mem_device);out[i]=t.ref[i+320];')
        def readout(i,b):
            yield 4*(i+64),raw(i,2,b)
            yield from e.readout(i,b)
    else:
        e=first_level(kind,layout,choice)
        t=e.text;readout=e.readout
    old='threadgroup_barrier(mem_flags::mem_device);'
    assert t.count(old)==1
    op={'plain':'','none':old.replace('mem_device','mem_none'),'tg':old.replace('mem_device','mem_threadgroup'),
        'dev':old,'simd':old.replace('threadgroup_barrier','simdgroup_barrier')}[mode]
    return Example(f'via{mode}-{kind[0]}-{len(layout)}-{choice}',t.replace(old,op),readout)
def group():
    for kind in ('constant','device'):
        for n in [0,1,3,5]:
            for m in ('plain','none','tg','dev','simd'):
                if n and m=='dev':continue
                yield kind,n,m,call(kind,layouts0[n],0,m)
def survey(task):
    data=[]
    for kind,n,m,e in group():
        if n:
            for j in (0,1):assert sha(e.path(f'{j}.out'))==sha(first_level(kind,layouts0[n],0).path(f'{j}.out'))
        data.append(snap(e))
    save(logs/'base-bar.csv',header,data,task)
def execute_base(task):
    rows=[]
    for kind,layout,choice,e in through():
        if kind!='constant' or not layout:continue
        obj=sections(e);md=obj['__GPU_METADATA'];u=observed(obj['main'])
        rec=[entry(md,t) for t in records(md)]
        _,_,size,base0,_=next(t for t in rec if t[0]==3)
        _,slot,n,local,word=next(t for t in rec if t[0]==5)
        assert (base0,slot,n,word,local,size)==(2,0,2,1024,2*len(layout)+4,2*len(layout)+2)
        f={k:2*(dest+base0) for _,k,dest,_ in view(md)};f[0]=2*local
        assert [x[1] for _,x in u]==[f[i] for k in (0,*layout,choice) for i in [k,1]]
        targets=layout if choice==0 else [0]
        body=obj['main'];k=u[-2][0]+1
        for t in targets:
            expected=body[:k]+bytes([f[t]])+body[k+1:]
            rows.append(indirect(task,'via',e,first_level(kind,layout,t),'main',body,expected,['main','__TEXT']))
    save(logs/'base-cross.csv',spec,rows,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:
        if step=='build':bh.construct(task,'base-fence',[e for *_,e in group()])
        elif step=='inspect':survey(task)
        elif step=='test':execute_base(task)
        else:raise ValueError(step)
