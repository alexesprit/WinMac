"""Execution evidence for per-call selections and the complementary loader binding mask."""
from select_predict import *
def swap(task,tag,src,which,region,alt,ref,exe):
    x=info(src)
    assert not x['relocs'] and x['obj'].count(x[which])==1
    path=lab/(src+'.archive');b=path.read_bytes()
    assert b.count(x['obj'])==1 and region+len(alt)<=len(x[which])
    off=b.index(x['obj'])+x['obj'].index(x[which])+region
    old=b[off:off+len(alt)];assert old!=alt
    out=b[:off]+alt+b[off+len(alt):]
    p=lab/(tag+'.archive')
    if task=='run' and not p.exists():p.write_bytes(out)
    assert p.read_bytes()==out
    status,actual,m=execute(task,tag,[path.with_suffix('.metal'),'test','0',p,'load'],logs,exe)
    assert status==0,m[:260]
    check(actual,ref,tag)
    return [src,tag,which,region,off,digest(old),digest(alt),sum(a!=b for a,b in zip(old,alt)),sha(p),digest(ref)]
head='source tag section rel position old new changed archive output'
def bits(task):
    data=[]
    for op,via in matrix:
        key=ident(op,via,'full');base=info(key)
        for mask in (1,2,4,8):
            donor=ident(op,via,'xor'+str(mask))
            other=info(donor)
            x=base['main'];y=other['main']
            assert {k for k in base if base[k]!=other[k]}=={'main','obj','__GPU_STATS_MD','__TEXT'}
            diff=[i for i,(a,b) in enumerate(zip(x,y,strict=True)) if a!=b]
            assert diff==[pc+5 for pc,_,_ in candidates(x)] and len(diff)==16
            for site,off in enumerate(diff):
                assert x[off]^y[off]==mask and x[off]&15==site
                choices=list(range(16));choices[site]^=mask
                name=donor+'-site'+str(site)
                ref=model(op,choices)
                assert ref!=model(op,list(range(16)))
                r=swap(task,name,key,'main',off,y[off:off+1],ref,driver(op,via))
                data.append([op,via,donor,site,mask,x[off],y[off],*r])
        print('bits',op,via,len(data),flush=True)
    save(logs/'bits.csv','op via donor site bit from to '+head,data,task)
def ldmodel(task):
    data=[]
    for g in ('corrected','indexed','blind'):
        for row in rows(logs/(g+'.csv')):
            key=row['key'];order=json.loads(row['order']);z=info(key)
            mask=sum(1<<i for i in set(order))
            actual=struct.unpack_from('<H',z['__GPU_LD_MD'],152)[0]
            assert mask==actual,(key,mask,actual)
            data.append([key,len(z['__GPU_LD_MD']),mask,actual,len(set(order))])
    save(logs/'loader-mask.csv','key size mask actual slots',data,task)
    print('mask',len(data),flush=True)
def loader(task):
    choices={'dense':[0,1,2,3],'sparse':[1,4,10,15],'first':[0],'last':[15]}
    data=[]
    for op,via in matrix:
        for x,y in [('dense','sparse'),('sparse','dense'),('first','last'),('last','first')]:
            src=ident(op,via,x);dst=ident(op,via,y)
            b=info(src);c=info(dst)
            assert {k for k in b if b[k]!=c[k]}=={'__GPU_LD_MD','__GPU_STATS_MD','obj'}
            for part,pos in [('__GPU_LD_MD',152),('__GPU_STATS_MD',0)]:
                r=c[part][pos:154] if pos else c[part]
                assert b[part][:pos]+r+b[part][pos+len(r):]==c[part]
                tag=('ld-' if pos else 'stat-')+src+'-'+y
                ref=model(op,choices[y if pos else x])
                ans=swap(task,tag,src,part,pos,r,ref,driver(op,via))
                data.append([op,via,dst,'donor' if pos else 'source',*ans])
        print('loader',op,via,len(data),flush=True)
    save(logs/'loader-checked.csv','op via donor result '+head,data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:{'bits':bits,'mask':ldmodel,'loader':loader}[step](task)
