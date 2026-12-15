"""True resource indirection with a host-built synthetic input table."""
from bank_lib import *
table_host=dest/'heap-probe'
def heap_setup():
    return '''        check(device.argumentBuffersSupport==MTLArgumentBuffersTier2, @"argument buffers", nil);
        id<MTLBuffer> stateBuffer=[device newBufferWithLength:4104 options:MTLResourceStorageModeShared];
        check(stateBuffer!=nil, @"state", nil);
        memcpy(stateBuffer.contents,input.contents,4096);
        uint64_t baseAddress=input.gpuAddress+512;
        memcpy((uint8_t*)stateBuffer.contents+4096,&baseAddress,sizeof(baseAddress));
        [encoder useResource:input usage:MTLResourceUsageRead];
        [encoder setBuffer:stateBuffer offset:0 atIndex:0];'''
def host_heap(task):
    s=multi.with_suffix('.m').read_text()
    m='        [encoder setBuffer:input offset:0 atIndex:0];'
    assert s.count(m)==1
    t=s.replace(m,heap_setup())
    p=table_host.with_suffix('.m')
    if task=='run':
        p.write_text(t)
        sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',p,'-o',table_host],check=True)
    assert t==p.read_text()
    save(logs/'heap-host.csv','source program',[[sha(p),sha(table_host)]],task)
def shape(n,k):
    assert n<=512 and k in ['constant','device']
    ex=example(n)
    t=ex.text
    t=t.replace('kernel void test(', '''struct Table {
    uint words[1024];
    device const uint *ref;
};
kernel void test(''')
    t=t.replace('constant const uint *x',k+' const Table &tab')
    t=t.replace(', constant uint *root [[buffer(2)]]','')
    t=t.replace('x[','tab.words[').replace('root[','tab.ref[')
    assert t.count('tab.words[')==n and t.count('tab.ref[')==2
    return Example(f'indirect-{k[0]}-{n}',t,ex.readout)
heap_exec=FunctionType(execute.__code__,dict(vars(mem_case),exe=table_host))
construct=FunctionType(generate.__code__,dict(vars(mem_case),execute=heap_exec))
def action(task,nums,key):
    exs={(n,k):shape(n,k) for n in nums for k in ['constant','device']}
    construct(task,'bank-heap-'+key,exs.values())
    data=[]
    for (n,k),e in exs.items():
        for j in (0,1):assert sha(e.path(f'{j}.out'))==sha(example(n).path(f'{j}.out'))
        _,s=original(task,e)
        d=sections(e);b=d['__GPU_METADATA']
        items=[entry(b,r) for r in records(b)]
        data.append([n,k,e.name,*meta.decode(b)[:4],len(d['prefix']),len(d['main']),s.count(' load '),
                     s.count('"air.indirect_buffer"'),s.count('"air.buffer"'),sum(x[2] for x in items if x[0]==5),json.dumps(items),sha(d['main']),sha(e.path('ll'))])
        print(n,k,*data[-1][3:13])
    save(logs/('indirect-'+key+'.csv'),'words kind name f0 f1 f3 f14 prefix main loads indirect flat covered records hash air',data,task)
heap_samples={'pilot':[250],'extra':[64,244,248,249,251,256,288,320,512]}
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for op in steps:
        if op=='host':host_heap(task)
        else:action(task,heap_samples[op],op)
