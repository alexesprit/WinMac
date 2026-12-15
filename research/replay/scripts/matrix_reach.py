"""Join the candidate census to existing opening, exterior, dockside and split encoder captures."""
from matrix_inputs import *
def census(task):
    first=rows(raw/'compute.csv')
    bank={r['hash']:r for r in first}
    assert len(bank)==len(first)==2734
    for r in first:
        h=r['hash']
        if not r['program']:
            b=(reports/'containers'/(h+'.cdxil')).read_bytes()
            names=set(re.findall(rb'([A-Za-z0-9_.$-]+?)_Wrapped',b))
            if len(names)==1:r['program']=next(iter(names)).decode()
    print('still unnamed',sum(not r['program']for r in first))
    extra=defaultdict(Counter)
    with (reports/'census.csv').open()as f:
        for h,stage,_,op,n in csv.reader(f):
            if stage!='Cs':continue
            if re.fullmatch('v_(?:pk_)?(?:fma.*|mac|mad.*)_f(?:16|32)',op):
                extra[h][op]+=int(n)
    for h,r in bank.items():
        r['fused']=sum(v*(2 if 'pk_'in k else 1)for k,v in extra[h].items())
        r['full_tile']=int(list(map(int,[r['pk_mul'],r['pk_fma'],r['ds_read'],r['ds_write']]))==[32,32,16,8]
                           and int(r['add16'])+2*int(r['pk_add'])==80 and int(r['typed_write'])>0)
    return bank
def evidence(task):
    bank=census(task)
    gemm={k for k,v in bank.items()if v['full_tile']}
    gemv={k for k,v in bank.items()if [int(v[f])for f in ['pk_mul','pk_fma']]==[4,4]
          and (int(v['add16'])+int(v['pk_add'])*2)==32 and int(v['typed_write'])>0}
    names={h for h,v in bank.items()if 'matmul'in v['program'].lower()}
    print('gemm',len(gemm),'gemv',len(gemv),'other',names-gemm-gemv,'false hits',(gemm|gemv)-names)
    items=gemm|gemv|names
    pathlog=[]
    def load(p):
        pathlog.append([p.parent.name,p.name,sha(p)])
        return rows(p)
    sources={};width={};report=[];geometries=[];usage=[]
    for letter in 'ABC':
        f=letter+'profile'
        sample=load(abc/(f+'-events.csv'))
        buckets=defaultdict(Counter)
        for row in sample:
            frame=int(row['frame'])
            if row['stage']=='compute'and 1500<=frame<2700:buckets[frame][row['hash']]+=int(row['count'])
        assert sorted(buckets)==list(range(1500,2700,60))
        assert all(c[programs[1]]==c[programs[2]] and c[programs[0]]*11==c[programs[1]]*5 for c in buckets.values())
        sources[f]=sum(buckets.values(),Counter());width[f]=1200
        # Include windows even when no calls were reported for a given program.
        for frame,c in sorted(buckets.items()):
            usage.append([f,frame,60,sum(c.values()),*[c[h]for h in programs+vectors]])
    active=load(reports/'activity.csv')
    exterior=Counter()
    for row in active:
        if not row['shaders'].startswith('compute '):continue
        name=row['shaders'].removeprefix('compute ')
        assert math.isclose(float(row['per_frame']),int(row['total'])/1034)
        exterior[name]+=int(row['total'])
    sources['outdoor']=exterior;width['outdoor']=1034
    for h,v in bank.items():assert abs(float(v['outdoor'])-exterior[h]/1034)<.0051
    grids={}
    for size in ['lo','mid','hi']:
        station=load(scale/(size+'-grids.csv'))
        span=defaultdict(Counter)
        geometry=Counter()
        per_frame={}
        for r in station:
            f=int(r['frame']);h=r['hash'];span[f][h]+=1
            if h in items:
                assert r['kind']=='SCdirect'
                q=tuple(int(r[k])for k in 'x y z tx ty tz'.split())
                geometry[h,*q]+=1
                per_frame.setdefault(f,Counter())[h,*q]+=1
        assert sorted(span)==[42,43,44,45]
        for frame,c in sorted(span.items()):
            usage.append([size,frame,1,sum(c.values()),*[c[h]for h in programs+vectors]])
        for k,n in sorted(geometry.items()):geometries.append([size,*k,n,fraction(n,len(span))])
        sources[size]=sum(span.values(),Counter());width[size]=len(span)
        print(size,'distinct workload grids by frame',len(set(tuple(sorted(v.items()))for v in per_frame.values())))
        grids[size]=geometry
    print('same across scales',grids['lo']==grids['mid']==grids['hi'])
    path=trace/'cost.txt'
    pathlog.append([path.parent.name,path.name,sha(path)])
    text=path.read_text().split('Focus (same columns)')[0]
    rt={};cost={}
    for line in text.splitlines():
        f=line.split()
        if len(f)>=8 and re.fullmatch('[0-9a-f]{16}',f[6]):
            assert f[6] not in rt
            rt[f[6]]=int(f[4]);cost[f[6]]=float(f[3])
    assert len(rt)==635 and '531 estimated frames' in text
    sources['RT']=Counter(rt);width['RT']=531
    print('RT compute ms/f',sum(cost.values())/531)
    for cohort,c in sources.items():
        frames=width[cohort]
        direct=sum(c[i]for i in gemm);vector=sum(c[i]for i in gemv)
        print(cohort,frames,len(c),sum(c.values()),'unjoined',sum(n for h,n in c.items() if h not in bank),
              'calls',*[round(x/frames,3)for x in [direct,vector]],'other',sum(c[i]for i in items-set(programs+vectors)))
        for what,K in [('all',set(c)),('tile',gemm),('vector',gemv),*[(h,{h})for h in sorted(items)]]:
            a=sum(c[x]for x in K);b=sum(cost.get(x,0.)for x in K)
            report.append([cohort,what,frames,a,fraction(a,frames),fraction(a,sum(c.values())),
                           fraction(b,frames)if cohort=='RT'else '',fraction(b,sum(cost.values()))if cohort=='RT'else ''])
    save(raw/'profiles.csv','capture family frames calls calls_per_frame call_share rt_ms_per_frame rt_time_share',report,task)
    save(raw/'grids.csv','size hash x y z tx ty tz total per_frame',geometries,task)
    save(raw/'windows.csv','source begin frames all h0 h1 h2 vec_aligned vec_transpose vec_scalar',usage,task)
    save(raw/'capture-inputs.csv','collection name sha',pathlog,task)
    for h,v in bank.items():
        v['category']='tile'if h in gemm else 'vector'if h in gemv else 'other'
        v.update({key+'_calls':s[h] for key,s in sources.items()})
        v['rt_ms']=cost.get(h,0.)
    save(raw/'coverage.csv',' '.join(next(iter(bank.values())).keys()),[list(r.values())for r in bank.values()],task)
    for v in sorted(bank.values(),key=lambda v:-v['rt_ms']):
        if v['category']!='other':print(v['hash'][:4],v['program'],v['rt_ms'])
    print('fused ≥16, active and with LDS',sum(r['fused']>=16 and int(r['ds_read'])>0 and any(s[h] for s in sources.values())for h,r in bank.items()))
if __name__=='__main__':
    task,=sys.argv[1:];locations(task);evidence(task)
