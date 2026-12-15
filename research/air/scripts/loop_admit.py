"""Bind each of the five address loads to the prior CPU graph. Check dynamic visits."""
from loop_reach import *
@lru_cache(None)
def sites(h,variant):
    p=(root/'direct/artifacts/rt'/(h+'.ssa') if variant=='stock' else pt.art/(h+'-all.ssa'))
    s=p.read_text()
    constants=dict(re.findall(r'^(c\d+) i32 int (-?\d+)$',s,re.M))
    ans={}
    for b,t in re.findall(r'^block b(\d+)\n(.*?)(?=^block |\Z)',s,re.M|re.S):
        if 'rawBufferLoad' not in t:continue
        pairs={constants.get(c):v for v,c in re.findall(r'^v\d+ i32 bin Add (v\d+) (c\d+)$',t,re.M)}
        if '1588' not in pairs or '1680' not in pairs:continue
        idx=pairs['1588']
        assert idx==pairs['1680'] and (idx+' i32 bin Shl ') in t
        loads=re.findall(r'^(v\d+) dx.types.ResRet.f32 call dx.op.rawBufferLoad.f32 c\d+ (v\d+).*$',t,re.M)
        assert len(loads)==5 and len(set(z[1] for z in loads))==1
        ans[int(b)]=[loads[0][1],*[q[0] for q in loads]]
    assert len(ans) in (4,5)
    return ans
def previous(task):
    records=[];old=[]
    for h in targets:
        for v in ['stock','all']:
            blocks=sites(h,v)
            for idx,(b,loads) in enumerate(blocks.items()):records.append([h,v,idx,b,*loads])
            for label in ['lit-uneven','early-uneven','late-uneven','lit-two','lit-eight','lit-off']:
                for n in (1,256):
                    d=pt.location(h,label,n,'split-'+v)
                    visits=pt.visits(d)
                    old.append([h,v,label,n,len(blocks),sum(visits[b] for b in blocks),sha(d/'cpu.csv')])
    save(folder/'sites.csv','hash variant ordinal block handle x y z w scale',records,task)
    save(folder/'previous.csv','hash variant case groups blocks hits table',old,task)
    print('sites',len(records),'previous walks',len(old),'visits',sum(x[-2] for x in old))
def prove(task,h,label,n):
    route,key,count=label.split('.')
    k=route+'-uneven'
    directories={}
    def split(mode,unit,case,m,version):
        assert (mode,unit,case,m)==(task,h,k,n)
        d,rc=sample(task,h,label,n,version)
        assert rc==0,(h,label,n,version)
        directories[version]=d
        return d
    admit=FunctionType(pd.admit.__code__,dict(vars(pd),split=split),argdefs=pd.admit.__defaults__)
    proof=admit(h,k,n,task)
    stats=[]
    for v,d in directories.items():
        expected=''.join(' '.join(map(str,q))+'\n' for q in configure(h,label)[0])
        assert (d/'input.cfg').read_text()==expected
        table=sites(h,v);visits=pt.visits(d)
        hits=[visits[b] for b in table]
        log=(d/'cpu.log').read_text()
        limits=pd.access(log)[65]
        assert limits[1]==0 and 0<=limits[2]<=limits[3]<=65532
        reads=Counter((name,int(address)) for name,address in re.findall(r'^read (v\d+) op4 s65 index(\d+)$',log,re.M))
        # Read logs are a trace of selected lanes, not the full invocation count.
        for b,(handle,*names) in table.items():
            if visits[b]:assert 'handle '+handle+' range 65 65' in log
            for name,offset in zip(names,[1588,1592,1596,1600,1680]):
                observed={addr for query,addr in reads if query==name}
                if n==1 and b==next(iter(table)) and visits[b]:assert observed
                assert observed<={offset+16*i for i in range(1,int(count))}
        stats.append([*hits])
    assert len(stats)==2 and stats[0]==stats[1]
    return proof,stats[0]
def host(task,label,n,group):
    records=[]
    for h in group:
        rec,hits=prove(task,h,label,n)
        records.append([h,*rec,json.dumps(hits),sum(hits)])
        print(h[:4],label,n,hits,flush=True)
    tag='all' if group==targets else 'first'
    save(folder/f'{tag}-{label}-{n}.csv','hash path groups active visits tail reads0 reads1 saved sha290 sha292 cfg details per_site steps',records,task)
if __name__=='__main__':
    task,action,*cases=sys.argv[1:]
    if action=='old':previous(task)
    else:
        group=targets[:1] if action=='first' else targets
        for label in cases:
            for n in ([1,256] if action!='probe' else [1]):host(task,label,n,group)
