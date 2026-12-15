"""Do compiler-generated sampler records in the compute object affect a strict hit?"""
from sampler_probe import *
def pairs():
    for k in ['one','two']:
        data=list(candidates(k))
        for i,x in enumerate(data):
            for j in range(len(data)):
                if i==j:continue
                if k=='two' and not (x[1][0]==data[j][1][0] or x[1]==data[j][1][::-1]):continue
                yield x,data[j]
def ld_control(task,x,y,which):
    u,v=x[0],y[0]
    src=samples/(u+'.archive');a,b=[pp.info(samples/(n+'.obj')) for n in (u,v)]
    changes={k for k in a if a[k]!=b[k]}
    assert changes-{'obj','__GPU_LD_MD','__GPU_STATS_MD'}==set()
    assert a['relocs']==b['relocs']==() and '__GPU_LD_MD' in changes
    key='__GPU_LD_MD' if which=='loader' else '__GPU_STATS_MD'
    old=a[key];new=b[key]
    if old==new:return
    assert len(old)==len(new) and a['obj'].count(old)==b['obj'].count(new)==1
    raw0=src.read_bytes();assert raw0.count(a['obj'])==1
    off=raw0.index(a['obj'])+a['obj'].index(old)
    tag=which+'-'+u+'-'+v;p=samples/(tag+'.archive')
    data=raw0[:off]+new+raw0[off+len(old):]
    if task=='run' and not p.exists():p.write_bytes(data)
    assert data==p.read_bytes()
    status,out,log=execute(task,tag,[src.with_suffix('.metal'),'test','0',p,'load'],results,tool)
    assert status==0,log[:242]
    where='source' if out==exact(*x[1:]) else 'donor' if out==exact(*y[1:]) else 'other'
    return [u,v,which,off,len(new),sum(i!=j for i,j in zip(old,new)),sha(p),digest(out),where]
def verify(task,which):
    data=[]
    for index,(x,y) in enumerate(pairs()):
        if which=='stats' and index%5:continue
        r=ld_control(task,x,y,which)
        if r:data.append(r)
        if len(data)%20==0:print(len(data),flush=True)
    save(results/(which+'.csv'),'src dst area offset bytes changes archive out choice',data,task)
    print(which,len(data),Counter(r[-1] for r in data))
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    setup('audit')
    for step in steps:verify(task,step)
