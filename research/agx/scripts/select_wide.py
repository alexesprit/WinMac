"""Sweep live direct texture counts and check all bounded writes."""
from select_texrun import *
wide=lab/'tex128out'
def build_wide(task):
    x=target.with_suffix('.m').read_text().replace('64*18*sizeof(float)','64*130*sizeof(float)')
    assert x.count('64*130*sizeof(float)')==1
    src=wide.with_suffix('.m')
    if task=='run' and not wide.exists():
        src.write_text(x)
        sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',wide],check=True)
    assert src.read_text()==x
    save(logs/'wide-host.csv','source exe',[[sha(src),sha(wide)]],task)
def wider(op,order):
    assert sorted(order)==list(range(len(order))) and len(order)<=128
    x=shader_tex(op,[0]*16,keep=sorted(order))[0]
    pre,body=x.split(') {\n')
    statements=body.splitlines()[:16]
    lines=[];ref=bytearray(b'\xcc'*(2*130*256))
    for j,idx in enumerate(order):
        s=statements[j%16].replace('=im0.',f'=im{idx}.').replace(f'[i+{64*(j%16)}u]',f'[i+{64*j}u]')
        lines.append(s)
        for t in range(2):
            for i in range(64):
                p=max(0,min(63,i+bias[j%16]))
                value=idx*8+1+((p*29+17)%64 if t else p)
                struct.pack_into('<f',ref,(t*130+j)*256+4*i,value)
    return pre+') {\n'+'\n'.join(lines)+'\n}\n',bytes(ref)
def wide_trials():
    for n in [16,17,32,33,64,65,96,128]:
        for direction in [0,n-1]:
            if direction and n not in (32,64,128):continue
            yield 'sample',n,direction
def measure_wide(task,jobs,group):
    data=[]
    for op,n,direction in jobs:
        key=f'wide-{op}-{n}-{direction}'
        seq=list(range(n))
        if direction:seq.reverse()
        code,ref=wider(op,seq)
        r=run_case(task,key,code,ref,wide)
        z=info(key);b=z['main']
        assert textures(z['__GPU_LD_MD'])==(1<<n)-1
        hits=list(detect_more(b))
        print(key,len(b),len(z['prefix']),len(hits),dict(Counter(w[2:4] for _,w,_ in hits)),flush=True)
        data.append([op,n,direction,*r,json.dumps(hits)])
    save(logs/(group+'.csv'),'op n reverse '+heading+' hits',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    build_wide(task)
    measure_wide(task,wide_trials(),'wide')
