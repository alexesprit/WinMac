"""Make the gather footprint valid and force distinct sampler signatures, including depth."""
from select_sample import *
import functools
def machine(op,indirect):
    if not indirect and op!='compare':return host_for(op)
    return lab/(('via-' if indirect else '')+('depth-fixed' if op=='compare' else 'color'))
def build(task):
    data=[]
    for op,indirect in [('sample',True),('compare',True),('compare',False)]:
        text=host_for(op).with_suffix('.m').read_text()
        if op=='compare':
            pos='            id<MTLCommandBuffer> upload='
            assert text.count(pos)==1
            text=text.replace(pos,'            ((float*)staging.contents)[0]=((float*)staging.contents)[63]=1.0f;\n'+pos)
        if indirect:
            pos='        for(int t=0;t<2;t++){'
            text=text.replace(pos,'''        id<MTLBuffer> heap=[device newBufferWithLength:3*24 options:MTLResourceStorageModeShared];
        memset(heap.contents,0,heap.length);
        ((uint64_t *)heap.contents)[7]=image.gpuResourceID._impl;
'''+pos)
            tag='            [encoder setTexture:image atIndex:0];'
            assert text.count(tag)==1
            text=text.replace(tag,'''            [encoder setBuffer:heap offset:0 atIndex:3];
            [encoder useResource:image usage:MTLResourceUsageRead];''')
        exe=machine(op,indirect);src=exe.with_suffix('.m')
        if task=='run' and not exe.exists():
            src.write_text(text)
            sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',exe],check=True)
        assert text==src.read_text()
        data.append([op,int(indirect),sha(src),sha(exe)])
    save(logs/'fixed-host.csv','op indirect src exe',data,task)
def gen(op,indirect,order,keep):
    code=pattern(op,order,order,keep)
    if op=='gather':code=code.replace('64.0f,0.5f)','64.0f,0.25f)')
    if indirect:
        tex='depth2d' if op=='compare' else 'texture2d'
        name=tex+'<float> im'
        code=code.replace('kernel void test','struct Entry {ulong a; '+name+'; ulong b;};\nkernel void test')
        code=code.replace(name+' [[texture(0)]]','constant Entry *heap [[buffer(3)]]').replace('=im.','=heap[2].im.')
    return code
@functools.lru_cache(None)
def depth_one(t,j,slot):
    mode=slot>>(2*t)&3
    values=[]
    for i in range(64):
        ix=i+bias[j]
        if mode==0:ix=max(0,min(ix,63))
        elif mode==1:ix%=64
        elif mode==2:
            ix%=128
            if ix>=64:ix=127-ix
        if not 0<=ix<64:v=0
        elif ix in (0,63):v=64
        else:v=((ix*29+17)%64 if t else (ix*13+13)%64)+1
        values.append(float(v>=32))
    return struct.pack('<64f',*values)
def model(op,order):
    if op!='compare':return output(op,order)
    z=bytearray(b'\xcc'*(2*18*256))
    for j,slot in enumerate(order):
        for t in (0,1):
            start=(18*t+j)*256
            z[start:start+256]=depth_one(t,j,slot)
    return bytes(z)
def distinguish(task):
    data=[]
    for op in types0:
        all0=[model(op,[k]*16) for k in range(16)]
        for j in range(16):
            keys={x[j*256:(j+1)*256]+x[(18+j)*256:(19+j)*256] for x in all0}
            assert len(keys)==16,(op,j,len(keys))
            data.append([op,j,bias[j],len(keys),digest(b''.join(sorted(keys)))])
    save(logs/'distinct.csv','op output displacement unique hash',data,task)
def candidates(b):
    for j in range(0,len(b)-7,2):
        if b[j]&15==15 and b[j+1] in (4,5,6,7,12,13,14,15) and b[j+2]&63==18:
            yield j,b[j:j+8].hex(),b[j+5]&15
def key_for(op,indirect,name):
    prefix='via-' if indirect else '' if op=='sample' else 'fixed-'
    return prefix+op+'-'+name
def compile1(task,op,indirect,name,order,keep):
    key=key_for(op,indirect,name)
    r=run_case(task,key,gen(op,indirect,order,keep),model(op,order),machine(op,indirect))
    z=pp.info(lab/(key+'.obj'));assert not z['relocs']
    hits=list(candidates(z['main']))
    print(key,len(order),len(z['main']),[x[2] for x in hits],flush=True)
    return [op,int(indirect),name,json.dumps(order),json.dumps(keep),*r,json.dumps(hits)]
def corrected():
    for ind in [False,True]:
        for op,name,order,keep in pilot():yield op,ind,name,order,keep
def batch(task,group,jobs):
    data=[]
    for job in jobs:data.append(compile1(task,*job))
    save(logs/(group+'.csv'),'op via label order keep '+heading+' candidates',data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:
        if step=='build':build(task);distinguish(task)
        elif step=='cases':batch(task,'corrected',corrected())
        else:raise ValueError(step)
