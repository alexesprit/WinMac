"""Read only a tested narrow compute-loader table shape. No absolute archive offsets."""
from select_modes import *
def table(b,start):
    delta,=struct.unpack_from('<i',b,start)
    at=start-delta
    assert 0<=at<=len(b)-4 and at%2==0
    m,n=struct.unpack_from('<HH',b,at)
    assert m%2==0 and m>=4 and n>=4 and at+m<=len(b) and start+n<=len(b)
    v=struct.unpack_from('<'+'H'*(m//2-2),b,at+4)
    assert all(x==0 or 4<=x<n for x in v)
    return {k:start+w for k,w in enumerate(v) if w},start+n
def directory(b):
    start,=struct.unpack_from('<I',b)
    h,_=table(b,start)
    delta,=struct.unpack_from('<I',b,h[0])
    child=h[0]+delta
    assert child>h[0]
    f,end=table(b,child)
    def read(k,size):
        if k not in f:return -1,0
        p=f[k]
        assert p+size<=end and not any(p<t<p+size for t in f.values())
        return p,int.from_bytes(b[p:p+size],'little')
    return child,*read(13,2),*read(9,8)
def observations():
    for name in ('corrected','indexed','blind','modes'):
        for row in rows(logs/(name+'.csv')):
            order=json.loads(row['order']) if name!='modes' else list(range(4))
            yield row['key'],info(row['key']),sum(1<<k for k in set(order)),int(row['via']=='0')
    for key in ('hair','two','nohair'):
        for mode in ('msc','static','slots','list','copy'):
            name=key+'-'+mode
            yield name,pp.info(root/'air/artifacts/slots'/(name+'.metallib.archive.obj')),15 if mode=='slots' else 0,0
def inspect(task):
    data=[]
    for key,z,sm,tex in observations():
        b=z['__GPU_LD_MD']
        idx,so,ms,to,mt=directory(b)
        assert (ms,mt)==(sm,tex),(key,sm,ms,tex,mt)
        data.append([key,len(b),idx,so,ms,sm,to,mt,tex])
    save(logs/'directory.csv','key size child sampler mask expected texture bits direct',data,task)
    print('directory',len(data),Counter(v[3] for v in data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    inspect(task)
