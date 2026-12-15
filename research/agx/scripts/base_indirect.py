"""Direct storage and indirect buffer addresses can coexist in the same draw."""
from base_verify import *
import bank_heap as bh
indirect=FunctionType(exchange.__code__,dict(vars(mem_swap),execute=bh.heap_exec),argdefs=exchange.__defaults__)
layouts0=[(),(5,),(29,3),(5,21,12),(29,3,21,5),(12,3,5,29,21)]
def first_level(kind,layout,choice):
    assert choice==0 or choice in layout
    args=[f'{kind} const Table &t [[buffer(0)]]']
    args.extend(f'device const uint *q{j} [[buffer({j})]]' for j in layout)
    body=''
    if layout:
        body='out[i+64]=t.ref[i];'
        body+=''.join(f'out[i+{64*(j+2)}]=q{k}[i];' for j,k in enumerate(layout))
        body+='threadgroup_barrier(mem_flags::mem_device);'
    body+='out[i]='+('t.ref' if choice==0 else 'q'+str(choice))+'[i+320];'
    t=source(body).replace('device const uint *x [[buffer(0)]]',', '.join(args))
    t=t.replace('kernel void','struct Table {uint words[1024];device const uint *ref;};\nkernel void')
    def cpu(i,b):
        if layout:
            yield 4*(i+64),raw(i,2,b)
            for j,k in enumerate(layout):yield 4*(i+64*(j+2)),raw(i,k,b)
        yield 4*i,raw(i+320,choice or 2,b)
    return Example(f'via-{kind[0]}-{len(layout)}-{choice}',t,cpu)
def through():
    for kind in ('constant','device'):
        for layout in layouts0:
            for choice in (0,*layout):yield kind,layout,choice,first_level(kind,layout,choice)
def snap(e):
    o=sections(e);md=o['__GPU_METADATA'];b=o['main'];p=o['prefix']
    items=[entry(md,t) for t in records(md)]
    seq=[(k,x.hex()) for k,x in observed(b)]
    return [e.name,len(b),len(p),*meta.decode(md)[:4],json.dumps(view(md)),json.dumps(items),json.dumps(seq),sha(md),sha(b),sha(p)]
header='name main prefix f0 f1 f3 f14 bases items reads md_sha main_sha prefix_sha'
def inspect(task):
    data=[snap(e) for *_,e in through()]
    save(logs/'base-indirect.csv',header,data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    bh.construct(task,'base-via',[e for *_,e in through()])
    inspect(task)
