"""Strictly reopen a synthetic source pipeline with a compiler-confirmed field substitution."""
from mem_fields import *
def exchange(task,tag,src,dst,key,old,new,meta_keys,origin=None):
    x=sections(src);y=sections(dst)
    assert old==x[key] and new==y[key] and len(old)==len(new) and new!=old
    assert x['relocs']==y['relocs']==()
    diff_keys={k for k in x if x[k]!=y[k]}
    assert not diff_keys-set(meta_keys)-{'__GPU_STATS_MD','obj'},(src.name,dst.name,diff_keys)
    arc=src.path('archive').read_bytes()
    assert arc.count(x['obj'])==1 and x['obj'].count(old)==1
    start=arc.index(x['obj'])+x['obj'].index(old)
    if origin is not None:assert origin==start
    expected=arc[:start]+new+arc[start+len(new):]
    p=dest/(tag+'-'+src.name+'-to-'+dst.name+'.archive')
    if task=='run' and not p.exists():p.write_bytes(expected)
    assert p.read_bytes()==expected
    hashes=[]
    for j in [0,1]:
        out=p.with_suffix(f'.{j}.out')
        if task=='run' and not out.exists():execute(src,p,'load',j,out)
        record=exact(out,dst,j)
        assert record==sha(dst.path(f'{j}.out'))
        different=sum(v!=w for v,w in zip(src.path(f'{j}.out').read_bytes(),out.read_bytes()))
        assert different
        hashes.extend([different,record])
    print(src.name,'->',dst.name,key,hashes[0],hashes[2],flush=True)
    return [src.name,dst.name,key,start,json.dumps(diff(old,new)),sha(p),*hashes]
spec='src dst area start changes archive changed0 output0 changed1 output1'
def use_prefix(task):
    data=[]
    for e in examples():
        group,_,o=e.name.split('-');i=int(o)
        if group[0]!='d' or i>=8192:continue
        z=gather(int(group[-1]),0,0)
        p=prefix(z);q=predict(p,i)
        assert decode_window(q[12:26])==(int(group[-1]),i)
        data.append(exchange(task,'prefix',z,e,'prefix',p,q,['prefix','__TEXT']))
    save(logs/'patched-prefix.csv',spec,data,task)
def use_metadata(task):
    data=[]
    for n in (1,2,4):
        for before,after in [(4,64),(64,460),(460,16380),(397,4095),(4095,8193)]:
            a,b=[gather(n,0,x,'constant') for x in [before,after]]
            p=sections(a)['__GPU_METADATA']
            t,fields=literal(p)
            assert fields==(5,0,n+before%2,4,before&~1)
            q=bytearray(p);struct.pack_into('<I',q,t[4],after&~1)
            assert literal(q)[1]==(5,0,n+after%2,4,after&~1)
            data.append(exchange(task,'meta',a,b,'__GPU_METADATA',p,bytes(q),['__GPU_METADATA']))
    save(logs/'patched-metadata.csv',spec,data,task)
if __name__=='__main__':
    for action in sys.argv[2:]:
        {'metadata':use_metadata,'prefix':use_prefix}[action](sys.argv[1])
