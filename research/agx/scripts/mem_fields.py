"""Observed compute tables and exact low constant-program forms. No generic ISA assumption."""
from mem_hold import *
import meta
def get(b,p):
    assert 0<=p<=len(b)-4
    return struct.unpack_from('<I',b,p)[0]
def records(b):
    root=meta.table(b)
    t=meta.table(b,root[0])
    k=t[2];v=k+get(b,k);n=get(b,v)
    assert v+4*n+4<=len(b)
    return [meta.table(b,v+4*(i+1)) for i in range(n)]
def entry(b,item):
    f=lambda k:meta.numeric(b,item,k)
    return (b[item[0]] if 0 in item else 0,*[f(i) for i in range(1,5)])
def literal(b):
    z,=[k for k in records(b) if 0 in k and b[k[0]]==5]
    return z,entry(b,z)
def decode_window(x):
    if len(x)!=14:return
    # Count field only on the tested typed forms of this direct constant-index read.
    if x[:4]!=bytes.fromhex('0f000300') or x[4] not in (128,160,192,224):return
    n=(x[4]>>5)-3
    if x[5]!=(68 if n==1 else 76) or x[6]&127 or x[7]&224!=160:return
    if x[8:13]!=bytes.fromhex('4100800000') or x[13]&128:return
    return n,(x[6]>>7)|((x[7]&31)<<1)|(x[13]<<6)
def check_fields(task):
    data=[]
    for e in [*panel(),*training(),*examples()]:
        tag,step,o=e.name.split('-')
        if step!='0':continue
        n=int(tag[-1]);x=int(o)
        d=sections(e);b=d['__GPU_METADATA'];p=d['prefix']
        fields=[entry(b,q) for q in records(b)]
        kind='constant' if tag[0]=='c' else 'device'
        if kind=='constant':
            it,(_,slot,count,reg,lo)=literal(b)
            assert slot==0 and reg==4 and lo==x-(x%2) and count==n+(x%2)
            assert p==b'\x0e\0\0\0'+b'\x06\0'*30
            assert decode_window(p[12:26]) is None
        else:
            assert not any(q[0]==5 for q in fields)
            pred=decode_window(p[12:26])
            if x<8192:assert pred==(n,x),(e.name,pred)
            else:assert pred is None
        data.append([e.name,kind,n,x,len(p),sha(p),sha(d['main']),json.dumps(fields),sha(b)])
    save(logs/'fields.csv','name kind count word prefix_size prefix main records metadata',data,task)
    print(Counter((z[1],z[3]>=8192) for z in data))
if __name__=='__main__':check_fields(sys.argv[1])
