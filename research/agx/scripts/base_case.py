"""Bind identical data at distinct offsets with the existing binding host."""
from mem_bind import *
def raw(i,j,buf,w=1):
    off=4*(i*w+64*j)
    assert 0<=off<=len(buf)-4*w
    return buf[off:off+4*w]
def form(j,w=1,kind='device'):
    typ='uint' if w==1 else 'uint'+str(w)
    t=source('out[i]=x[i];',kind+' const '+typ+' *x','device '+typ+' *out')
    t=t.replace('[[buffer(0)]]',f'[[buffer({j})]]')
    def cpu(i,b):yield 4*w*i,raw(i,j,b,w)
    return Example(f'index-{kind[0]}-{w}-{j}',t,cpu)
def direct():
    for j in slots:
        for region in ('device','constant'):
            for w in (1,4):yield form(j,w,region)
def witness(layout,pos,rev=False,bar=True):
    assert len(layout)==3 and len(set(layout))==3 and set(layout)<=set(slots)
    args=[f'device const uint *x{j} [[buffer({k})]]' for j,k in enumerate(layout)]
    if rev:args.reverse()
    body='out[i+64]=uint4(x0[i],x1[i],x2[i],i);'
    if bar:body+='threadgroup_barrier(mem_flags::mem_device);'
    body+=f'out[i]=uint4(x{pos}[i+320],0,0,0);'
    t=source(body,output='device uint4 *out').replace('device const uint *x [[buffer(0)]]',', '.join(args))
    def cpu(i,b):
        yield 16*(i+64),b''.join(raw(i,j,b) for j in layout)+struct.pack('<I',i)
        yield 16*i,raw(i+320,layout[pos],b)+bytes(12)
    return Example('bases-'+'.'.join(map(str,layout))+f'-{int(rev)}-{int(bar)}-{pos}',t,cpu)
first_three=[(0,2,3),(0,12,29),(2,5,12),(29,2,21),(21,29,0)]
def choices():
    for layout in first_three:
        for rev in (False,True):
            for j in range(3):yield witness(layout,j,rev)
def peek(task):
    data=[]
    for e in [*direct(),*choices()]:
        d=sections(e);b=d['main'];g=d['__GPU_METADATA']
        seq=[(i,b[i:i+8].hex()) for i in range(0,len(b)-7,2) if b[i]&15==15 and b[i+2]==3]
        data.append([e.name,len(b),sha(b),sha(d['prefix']),sha(g),json.dumps([entry(g,z) for z in records(g)]),json.dumps(seq)])
    save(logs/'base-details.csv','name bytes main prefix metadata records windows',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    builder(task,'base-direct',direct())
    builder(task,'base-mixed',choices())
    peek(task)
