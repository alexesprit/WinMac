"""Hold two root words live while increasing non-overlapping constant operands."""
from mem_bind import *
from functools import lru_cache
small=[0,1,2,3,4,7,8,15,16,23,31,32,63,64,96,120,124,128,160,192,224,232,240,244,248,249,250,251,252,253,254,255,256,257,260,264,288,320,384,512]
def word(src,j):
    return struct.unpack_from('<I',src,4*j)[0]
def example(n,stride=1,region='constant',position='ends',bias=512):
    assert n>=0 and stride>=1 and bias>164 and bias+stride*n<16384
    key=f'bank-{region[0]}-{position}-{n}-{stride}-{bias}'
    ai=8;bi=9
    start='i ^ root[8]';end='v ^ root[9]'
    if position=='early':start='(i ^ root[8])*47u ^ root[9]';end='v'
    if position=='late':start='i';end='(v ^ root[8])*47u ^ root[9]'
    if position=='empty':start='i';end='v'
    assert position in ['early','late','empty','ends']
    ops=[f'uint v = {start};']
    for i in range(n):ops.append(f'v=v*16777619u ^ x[{bias+i*stride}];')
    ops.append(f'out[i]={end};')
    t=source('\n    '.join(ops),region+' const uint *x',extra=', constant uint *root [[buffer(2)]]')
    def expect(i,b):
        a=word(b,2*64+ai);z=word(b,2*64+bi)
        v=i
        if position in ('early','ends'):v^=a
        if position=='early':v=(v*47^z)&0xffffffff
        for j in range(n):
            v=((v*16777619)^word(b,bias+j*stride))&0xffffffff
        if position=='late':v=(((v^a)*47)^z)&0xffffffff
        if position=='ends':v^=z
        yield 4*i,struct.pack('<I',v)
    return Example(key,t,expect)
def group(key):
    if key=='first':return [example(n) for n in small]
    raise ValueError(key)
def inspect_cases(task,key):
    data=[]
    for ex in group(key):
        _,region,pos,n,step,bias=ex.name.split('-')
        t=sections(ex);b=t['__GPU_METADATA']
        items=[entry(b,z) for z in records(b)]
        f0,f1,f3,f14,*_=meta.decode(b)
        root=[q for q in items if q[:2]==(5,2)]
        inputs=[q for q in items if q[:2]==(5,0)]
        end=max([s[2]+s[3] for s in items]+[0])
        inwords=sum(q[2] for q in inputs)
        data.append([ex.name,region,pos,n,step,bias,f0,f1,f3,f14,len(t['prefix']),len(t['main']),len(root),
                     sum(x[2] for x in root),len(inputs),inwords,end,json.dumps(items),sha(t['main']),sha(t['prefix'])])
        print(n,*data[-1][6:17])
    save(logs/('bank-'+key+'-view.csv'),
         'name space stage count step bias f0 f1 f3 f14 prefix main roots rwords entries words end items mainhash prefixhash',data,task)
if __name__=='__main__':
    task,*keys=sys.argv[1:]
    for key in keys:
        builder(task,'bank-'+key,group(key))
        inspect_cases(task,key)
