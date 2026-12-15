"""Probe width, relocation-free constant reads and representation boundaries."""
from mem_constant import *
def examples():
    for n in [1,2,3,4]:
        for x in [3,93,401,1237,4095,4533,8133,8192,8193,8543,14190,16380]:yield gather(n,0,x)
    for x in (8190,8191,8224,8256,8319,8320,9216,12288,16383):yield gather(1,0,x)
    for n in [1,2,4]:
        for x in [1,4,64,397,460,4095,8193,16380]:yield gather(n,0,x,'constant')
def predict(p,x):
    assert len(p)==64 and 0<=x<8192 and p[18:26]==bytes.fromhex('00a0410080000000')
    b=bytearray(p);b[18]=x%2<<7;b[19]|=(x>>1)&31;b[25]=x>>6
    return bytes(b)
def evaluate(task):
    data=[]
    for e in examples():
        tag,_,x=e.name.split('-');n=int(tag[-1]);x=int(x)
        zero=gather(n,0,0,'device' if tag[0]=='d' else 'constant')
        r=sections(e);z=sections(zero)
        p=r['prefix'];q=z['prefix']
        same=[k for k in z if z[k]!=r[k]]
        state='different'
        if tag[0]=='d' and x<8192:state='matches' if predict(q,x)==p else 'refused'
        if p==q:state='same'
        data.append([e.name,n,x,tag,sha(p),sha(r['main']),int(z['main']==r['main']),len(p),p[12:26].hex(),state,','.join(same)])
    save(logs/'boundary.csv','name width offset group prefix main same_main size bytes state differences',data,task)
    print(Counter((z[3][0],z[6],z[9]) for z in data))
if __name__=='__main__':
    task=sys.argv[1]
    generate(task,'hold',examples())
    evaluate(task)
