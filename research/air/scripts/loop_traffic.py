"""Reconcile slot 65 accesses with the 1840-byte invariant in stock SSA, DXIL and AIR."""
from loop_reads import *
def air_edges(h):
    s=lib(h,'stock','closed').with_suffix('.ll').read_text()
    origins=re.findall(r' = add i32 (%\d+), 1588\n  %\d+ = add i32 \1, 1680\n  %\d+ = bitcast i8 addrspace\(1\)\* (%[^ ]+) to float',s)
    assert len(origins)==len(sites(h,'stock'))
    heap,={x[1] for x in origins}
    matches=re.findall(r'  (%[-\w.]+) = getelementptr i8, i8 addrspace\(1\)\* '+re.escape(heap)+r', i64 1840\n'
                       r'  (%[-\w.]+) = bitcast i8 addrspace\(1\)\* \1 to i32 addrspace\(1\)\*\n'
                       r'  (%[-\w.]+) = load i32, i32 addrspace\(1\)\* \2, align 4',s)
    assert len(matches)==s.count(heap+', i64 1840\n')
    return heap,matches
def code(h,ids):
    g=pe.GraphSSA(h)
    blocks={x:b for b,ls in g.body.items() for x in ls}
    handle,={x[0] for x in sites(h,'stock').values()}
    dx=(root/'rt/artifacts/series'/(h+'.dxil.dis')).read_text()
    pairs=re.findall(r'  (%\d+) = add i32 1840, 0\n  %\d+ = call %dx.types.ResRet.f32 @dx.op.rawBufferLoad.f32\(i32 139, %dx.types.Handle (%\d+), i32 \1, i32 undef, i8 1, i32 4\)',dx)
    owner,=[k for k,n in Counter(v for u,v in pairs).items() if n==len(ids)]
    heap,reads=air_edges(h)
    assert len(reads)==len(ids)
    for k in ids:
        v='v'+str(k);t=g.d[v]
        assert t[2]=='dx.op.rawBufferLoad.f32' and t[4]==handle
        assert g.d[t[5]][:3]==['i32','bin','Add']
    return {k:int(blocks['v'+str(k)][1:]) for k in ids},handle,owner,heap
def delta(task,h):
    old=pt.location(h,'lit-uneven',1,'split-stock')
    new=host_ref(h,'row','lit.fade.4',False)
    a,b=[trace(task,h,'',p)[1] for p in [old,new]]
    u,v=[Counter((k,o,w) for _,l,k,o,w,z in events) for events in [a,b]]
    moved=u-v
    assert all(w in (1,4) and (o,w) in {(1428,4),(1520,1)} for (k,o,w) in moved),moved
    assert all(v[k,o+48,w]-u[k,o+48,w]==n for (k,o,w),n in moved.items())
    extra=Counter({(k,o+48,w):n for (k,o,w),n in moved.items()})
    more=v-u-extra
    assert sum(more.values())==len(b)-len(a)
    ids={int(name[1:]) for _,*vals in sites(h,'stock').values() for name in vals}
    hits=sum(pt.visits(new)[b] for b in sites(h,'stock'))
    rows_n=sum(n for (k,o,w),n in more.items() if k in ids)
    assert rows_n==hits*5
    counts=[Counter(k for _,l,k,o,w,z in events if o==1840) for events in [a,b]]
    lookup,handle,owner,heap=code(h,counts[1])
    before,after=map(pt.visits,[old,new])
    for k,block in lookup.items():assert (counts[0][k],counts[1][k])==(before[block],after[block])
    repeat=counts[1]-counts[0]
    assert all(k not in counts[0] for k in repeat)
    assert sum(repeat.values())+rows_n==len(b)-len(a)
    assert not (ids & set(lookup))
    records=[[h,k,lookup[k],counts[0][k],counts[1][k],repeat[k]] for k in sorted(lookup)]
    return [h,len(a),len(b),len(b)-len(a),hits,rows_n,len(repeat),sum(repeat.values()),len(lookup),sum(moved.values()),handle,owner,heap],records
def account(task):
    data=[];records=[]
    for h in targets:
        rec,index=delta(task,h)
        print(h[:4],*rec[3:],flush=True)
        data.append(rec);records+=index
    save(obs/'load-counts.csv','hash read0 read1 delta hits words repeaters extra_count constant_loads moved ssa dxil air',data,task)
    save(obs/'bounds.csv','hash ordinal block read0 read1 delta',records,task)
if __name__=='__main__':account(sys.argv[1])

