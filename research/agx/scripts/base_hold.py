"""Vary live input count independently of the seven declared buffer slots."""
from base_parse import *
layouts=[(29,),(0,29),(29,5),(29,21,12),(2,5,12,21),(29,21,2,0),(3,29,5,21,12),
         (29,5,3,2,21,12),(29,21,12,5,3,2,0)]
def sample(layout,j,dead):
    prescribed=tuple(reversed(slots)) if dead else layout
    args=', '.join(f'device const uint *q{k} [[buffer({k})]]' for k in prescribed)
    body=''.join(f'out[i+{64*(t+1)}]=q{k}[i];' for t,k in enumerate(layout))
    body+='threadgroup_barrier(mem_flags::mem_device);'
    body+=f'out[i]=q{j}[i+320];'
    t=source(body).replace('device const uint *x [[buffer(0)]]',args)
    def ref(i,b):
        for k,index in enumerate(layout):yield 4*(i+64*(k+1)),raw(i,index,b)
        yield 4*i,raw(i+320,j,b)
    return Example(f'rank-{layouts.index(layout)}-{int(dead)}-{j}',t,ref)
def jobs():
    for layout in layouts:
        for dead in (False,True):
            if dead and len(layout)==len(slots):continue
            for j in layout:yield layout,dead,j,sample(layout,j,dead)
def predictions(task):
    data=[]
    for layout,dead,j,ex in jobs():
        if task=='run':assert not ex.path('metal').exists()
        order=sorted([*layout,1])
        data.append([ex.name,json.dumps(layout),int(dead),j,4*order.index(j),4*order.index(1),sha(ex.text.encode())])
    save(logs/'base-plan.csv','name inputs unused j read write source',data,task)
    print('plan',len(data),sha(logs/'base-plan.csv'))
def review(task):
    predictions('audit');data=[]
    for row,(layout,dead,j,ex) in zip(read(logs/'base-plan.csv'),jobs(),strict=True):
        z=sections(ex);b=z['main'];md=z['__GPU_METADATA'];r=view(md);c=observed(b)
        ok=r==[(5,k,2*i,int(k==1)) for i,k in enumerate(sorted([*layout,1]))]
        same=int(b==sections(sample(layout,j,False))['main'])
        data.append([ex.name,len(layout),int(dead),j,int(ok),same,len(b),json.dumps(r),json.dumps([(i,v.hex()) for i,v in c])])
    save(logs/'base-observed.csv','name n dead slot exact_fields same bytes fields candidates',data,task)
    print(Counter((r[4],r[5]) for r in data))
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    assert task in ('run','audit')
    for step in steps:
        if step=='plan':predictions(task)
        elif step=='compile':builder(task,'base-hold',[e for *_,e in jobs()])
        elif step=='review':review(task)
        else:raise ValueError(step)
