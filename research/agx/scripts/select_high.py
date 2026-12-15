"""Probe high texture ranks with controlled 128-input siblings."""
from select_wide import *
def locate(b):
    for j in range(0,len(b)-9,2):
        if b[j]&15==15 and b[j+1]==4 and b[j+2]&15==2:
            yield j,rank_pair(b[j:j+8])[0]|((b[j+8]&56)<<1)
def order_map(task):
    data=[]
    for op,n,direction in wide_trials():
        key=f'wide-{op}-{n}-{direction}'
        b=info(key)['main'];hits=list(locate(b))
        assert sorted(k for j,k in hits)==list(range(n))
        for pos,(j,k) in enumerate(hits):
            output=n-1-k if direction else k
            assert bool(b[j+2]&16)==(output>=n-16)
            data.append([key,pos,j,b[j:j+10].hex(),k,output,int(output==pos)])
    save(logs/'wide-rank.csv','key position pc window texture output inplace',data,task)
    print('ranks',len(data),sum(1-r[-1] for r in data))
def high_jobs():
    for n in (32,64,128):
        for mask in (16,32,64):
            if mask<n:yield n,'xor'+str(mask),[i^mask for i in range(n)]
        yield n,'affine',[(i*29+17)%n for i in range(n)]
def forecast_high(n,order):
    orig=info(f'wide-sample-{n}-0')
    b=bytearray(orig['main'])
    for j,k in list(locate(b)):
        x=order[k]
        b[j+5]^=((k^x)&14)<<3
        b[j+6]^=((k^x)&1)<<3
        b[j+8]^=(k^x)>>1&56
    return b,orig['prefix']
def prepare(task):
    order_map(task)
    data=[]
    for n,name,order in high_jobs():
        key=f'high-{n}-{name}'
        if task=='run' and not (logs/'high-plan.csv').exists():assert not (lab/(key+'.obj')).exists()
        code,ref=wider('sample',order)
        b,p=forecast_high(n,order)
        data.append([key,digest(code.encode()),digest(ref),digest(b),digest(p)])
    save(logs/'high-plan.csv','key source output main prefix',data,task)
def test_high(task):
    data=[]
    for (n,name,order),old in zip(high_jobs(),rows(logs/'high-plan.csv'),strict=True):
        code,ref=wider('sample',order)
        key=old['key']
        r=run_case(task,key,code,ref,wide)
        z=info(key);b=z['main']
        ok=int(digest(b)==old['main']);prefix=int(digest(z['prefix'])==old['prefix'])
        hits=list(locate(b))
        full=int(sorted(k for j,k in hits)==list(range(n)))
        print(key,ok,prefix,full,flush=True)
        data.append([n,name,ok,prefix,full,*r])
    save(logs/'high.csv','n label main_ok pre_ok set_ok '+heading,data,task)
def isolate(task):
    data=[]
    key='wide-sample-128-0';z=info(key);b=z['main']
    src=wider('sample',list(range(128)))[1]
    for mask in (16,32,64):
        donor='high-128-xor'+str(mask)
        v=info(donor);c=v['main']
        assert {k for k in z if z[k]!=v[k]}=={'main','__TEXT','obj','__GPU_STATS_MD'}
        assert [p for p,(x,y) in enumerate(zip(b,c,strict=True)) if x!=y]==[j+8 for j,k in locate(b)]
        for j,k in locate(b):
            assert b[j+8]^c[j+8]==mask>>1
            ref=bytearray(src)
            for t in range(2):
                ix=(t*130+k)*256
                for i in range(64):
                    addr=ix+4*i
                    r,=struct.unpack_from('<f',src,addr)
                    struct.pack_into('<f',ref,addr,r+((k^mask)-k)*8)
            tag=donor+'-out'+str(k)
            row=swap(task,tag,key,'main',j+8,c[j+8:j+9],bytes(ref),wide)
            data.append([donor,k,mask,b[j+8],c[j+8],*row])
        print('mask',mask,len(data),flush=True)
    save(logs/'high-bits.csv','donor rank bit before after '+head,data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:{'plan':prepare,'test':test_high,'bits':isolate}[step](task)
