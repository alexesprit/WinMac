"""Compile independent subsets of the otherwise unstable log and exp changes."""
from exp_one import *
def regions(tag,n,ops):
    if tag=='prefix':return set(range(1,n-2))
    if tag=='tail':return set(range(n-2,n+1))
    if tag in ('exp2','log2'):return {i for i,q in enumerate(ops,1) if q[2]==tag}
    if tag.startswith('r'):
        a,b=map(int,tag[1:].split('-'))
        ids=set(range(n+a+1 if a<0 else a,n+b+1 if b<0 else b+1))
        assert min(ids)>0 and max(ids)<=n
        return ids
    if tag.startswith('not'):return set(range(1,n+1))-regions(tag[3:],n,ops)
    raise ValueError(tag)
def split(prefix,stage,tags):
    q=key(prefix);h=q['hash'];mode='runtime'
    assert [v['status'] for v in read(rawdir/'runtime.csv') if v['hash']==h]==['length']
    lib,s,b=reference(q);folder=files/h
    ops=[v for v in matcher.finditer(s) if v[2]!='rsqrt']
    assert build(folder,q,lib,s,'baseline',mode,'audit')==b
    path=folder/'chunks.csv'
    done={i['tag']:i for i in read(path)} if path.is_file() else {}
    with path.open('a',buffering=1) as fp:
        w=csv.writer(fp)
        if not fp.tell():w.writerow('hash tag air status delta sites predicted extra first last exp_after log_after sha'.split())
        for tag in tags or list(done):
            ids=regions(tag,len(ops),ops)
            t=edits(s,ops,lambda i:i in ids)
            alt=build(folder,q,lib,t,'chunk-'+tag,mode,stage)
            status,diff=classify(b,alt)
            pr=dict(new.scan(b));following=Counter(op for _,op in new.scan(alt))
            matched=diff.items()&pr.items()
            r=[h,tag,len(ids),status,len(alt)-len(b),len(diff),len(matched),len(diff)-len(matched),
               min(diff,default=''),max(diff,default=''),following['exp2'],following['log2'],digest(alt)]
            print(h[:4],*r[1:-1],flush=True)
            if stage=='audit' or tag in done:assert list(map(str,r))==list(done[tag].values())
            else:w.writerow(r)
if __name__=='__main__':
    version()
    for prefix in ('4a55','6a19'):split(prefix,sys.argv[1],sys.argv[2:])

