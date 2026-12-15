"""Three ways a four-element permutation reaches the same output."""
from mem_uniform import perm,jobs
from mem_swap import *
def selector(b,k):
    # Single-buffer type 5 mapping in these probes. Disjoint windows may have padding.
    address,=[t[3]+k-t[4] for r in records(b) if (t:=entry(b,r))[0]==5 and t[1]==0 and t[4]<=k<t[4]+t[2]]
    return address*2
def earlier(e):
    _,kind,o,delta,order=e.name.split('-')
    source0=perm('0123',int(o),{'c':'constant','d':'device'}[kind],int(delta))
    return source0,kind,int(o),int(delta),order
def main_fields(e):
    original,kind,o,delta,order=earlier(e)
    s=sections(original)
    b=bytearray(s['main'])
    assert len(b)==32 and all(b[i]&15==11 and b[i+2:i+4]==b'\x01\x08' for i in range(4,20,4))
    for j in range(4):
        i=4+4*j
        if delta==1:
            # Sorted by loaded index. Send each to the requested destination.
            b[i]=11|(order.index(str(j))<<4)
        elif kind=='c':
            b[i+1]=selector(s['__GPU_METADATA'],o+int(order[j])*delta)
    return bytes(b)
def spaced(e):
    src,kind,o,delta,order=earlier(e);assert kind=='d' and delta>1
    p=prefix(src)
    assert len(p)==128
    q=bytearray(p[:12])
    for j,y in enumerate(order):
        word=o+int(y)*delta
        assert word<8192
        end=j==3
        extra=end or word>=64
        q.extend(bytes([0x4f,0x3f,0x2f,0x0f][j:j+1])+b'\x00\x03\x00')
        q.extend(bytes([128+8*j,4 if j else 68,(word&1)<<7,32+(word>>1&31)+128*extra]))
        if extra:q.extend(bytes([65 if end else 1,0,128 if end else 0,0,0,word>>6]))
    tip=bytes.fromhex('4b0809245b0609446b0409647b0009840e000000')
    q.extend(tip)
    q.extend(b'\x06\0'*((len(p)-len(q))//2))
    return bytes(q)
def analyze(task):
    data=[]
    for e in jobs():
        src,k,o,d,order=earlier(e)
        a0=sections(src);u=sections(e)
        b=main_fields(e)
        q=spaced(e) if k=='d' and d>1 else a0['prefix']
        if b!=u['main'] or q!=u['prefix']:print('miss',e.name,diff(b,u['main'])[:4],len(q),len(u['prefix']))
        # Decode each constant main back into its source word using only its metadata.
        if k=='c':
            for j in range(4):
                r=4+4*j
                idx=int(order[u['main'][r]>>4])
                assert u['main'][r+1]==selector(u['__GPU_METADATA'],o+idx*d)
        data.append([e.name,k,d,order,int(b==u['main']),int(q==u['prefix']),int(a0['__GPU_METADATA']==u['__GPU_METADATA']),sha(b),sha(q)])
    print(Counter(tuple(v[4:7]) for v in data))
    save(logs/'move-check.csv','name kind step order main prefix metadata predicted_m predicted_p',data,task)
def test(task):
    data=[]
    for e in jobs():
        src,k,o,d,order=earlier(e)
        if e.name==src.name:continue
        if k=='d' and d>1:
            region='prefix';candidate=spaced(e)
        else:region='main';candidate=main_fields(e)
        data.append(exchange(task,'perm',src,e,region,sections(src)[region],candidate,[region,'__TEXT']))
    save(logs/'patched-moves.csv',spec,data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for step in steps:{'predict':analyze,'test':test}[step](task)
