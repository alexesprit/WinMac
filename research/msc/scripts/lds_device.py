"""Proof correspondence and GPU replay of the private source-level lowerer."""
from lds_build import *
import csv,collections
sys.path.insert(0,str(root/'air/scripts'))
from shape_sync import diag,run,audit,inputs,text
def compare():
    air=list(csv.DictReader((root/'air/raw/lds-proof.csv').open()))
    for h,i,srv,name,dst in stems():
        signed=[tuple(map(int,l.split()[2:])) for l in (r/f'{dst}.txt').read_text().splitlines() if l.startswith('ldstest ')]
        assert len(signed)%48==0 and signed==signed[:48]*(len(signed)//48)
        words=1024 if i else 4096
        proof=[]
        for elem in air:
            if int(elem['h'])==i and elem['source']==name:
                n,lo,hi,bound=(int(elem[k]) for k in ['count','lo','hi','limit'])
                factor=bound//words
                assert factor in [1,4] and lo%factor==hi%factor==0
                proof.append((n,lo//factor,hi//factor,words))
        assert collections.Counter(signed[:48])==collections.Counter(proof)
        d=(work/(dst+'.dxil.dis')).read_text()
        orig=(work/f'h{i}-{name}.dxil.dis').read_text()
        condition=rf'icmp ult i32 %\d+, {words}$'
        assert len(re.findall(condition,orig,re.M))==48 and not re.search(condition,d,re.M)
        s=text(i,dst[3:]);prev=text(i,name)
        for match in ['@air.wg.barrier','@air.fence_texture_buffer','@air.read_texture_buffer','@air.write_texture_buffer']:
            assert s.count(match)==prev.count(match)
        print(dst,'predicate summaries',len(proof),'same order',proof==signed[:48],'DXIL select true',d.count('select i1 true'))
def native():
    with (r/'lds-main.csv').open('w') as f:
        w=csv.writer(f);w.writerow('name air_name native_equal src_bytes air_bytes src_hash air_hash'.split())
        for h,i,srv,name,dst in stems():
            tag=f'h{i}-'+('srvbound' if srv else 'bound')
            x,y=[work/(v+'.metallib.archive.bin') for v in (dst,tag)]
            row=[dst,tag,int(x.read_bytes()==y.read_bytes()),x.stat().st_size,y.stat().st_size,sha(x),sha(y)]
            w.writerow(row);print(*row[:5])
def bench(label):
    rev=label.endswith('rev')
    if label.startswith('ldspanel'):
        names=['current','tagged','srctag','srv','srcsrv','bound','srvbound','msl','texture']
        run(label,names,sorted(inputs(),reverse=rev),7,32,split=True,reverse=rev)
    elif label=='ldsstress':
        cases=[(h,35,k,3 if h==1 else 32,s) for h in range(3) for k,s in
               [(28,0),(36,0),(128,0),(256,0),(268,1),(520,1),(520,2),(32,1)]]
        run(label,['current','srctag','srcsrv'],cases,modes=(0,1,5,10,20,30,40),split=True,chains=(1,3))
    else:
        cases=diag()+[(0,64,256,128,0),(1,115,32,3,0),(2,115,32,32,0)]
        run(label,['current','tagged','srctag','bound','srv','srcsrv','srvbound','msl'],cases[::-1] if rev else cases,
              9,32,modes=(0,1,5),split=True,reverse=rev,chains=(1,3))
    audit(label)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg in ['compare','native']:globals()[arg]()
        elif arg in ['ldssrc','ldssrc-rev','ldspanel','ldspanel-rev','ldsstress']:bench(arg)
        else:raise ValueError(arg)
