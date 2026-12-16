"""Separate repeated within-thread factors from evidence for cross-thread sharing."""
from matrix_geometry import *
from collections import deque
def selected():
    return [r for q in [raw/'geometry.csv',raw/'graphics1/metrics.csv']for r in rows(q)
        if int(r['share8'])>=2 or int(r['share4'])>=4 or r['hash'].startswith(('0679','2fe0'))]
def saved_graph(r,task,folder,bank):
    h=r['hash'];graphic='stage'in r
    f=data/'outside'/(h+('.inv' if graphic else '.ssa'))
    if f.exists():
        assert sha(f)==r['digest']
        return f.read_text()
    if not graphic:
        text=recover(bank[h],folder)
    else:
        temp=Path(folder)/(h+'.inv')
        exe=data/'graphics1/survey_emit'
        env={k:v for k,v in os.environ.items()if not k.startswith(('STUDY_','WINMAC_','RECORD_'))}
        sp.run([exe,reports/'containers'/(h+'.cdxil')],env=dict(env,STUDY_SSA=str(temp),STUDY_VOTES='2',STUDY_DEMAND='1',
            STUDY_LDS='off',STUDY_SCOPE='off',STUDY_READERS='off'),capture_output=True,check=True,timeout=60)
        text=temp.read_text();temp.unlink()
    assert hashlib.sha256(text.encode()).hexdigest()==r['digest']
    if task=='run'and (int(r['share8'])>=4 or ('stage'not in r and int(r['share8'])>=2)
          or h.startswith(('0679','2fe0','36e0','dbbc'))):assign(task,f,text)
    return text
def chains(g):
    active={};terminal=set()
    for k,v in g.defs.items():
        if v[0]!='float':continue
        if v[1:3]==('call','dx.op.tertiary.f32')and g.const(v[3])in (46,47):
            pair=v[4:6];args=v[6:]
        elif v[1:3]==('bin','Mul'):pair=v[3:5];args=()
        elif v[1:3]==('bin','Add'):args=v[3:5];pair=()
        else:continue
        x=tuple(p for a in args for p in active.get(a,()))+((pair,)if pair else ())
        if x:
            active[k]=x[-64:];terminal.add(k);terminal.difference_update(args)
    return {k:v for k,v in active.items()if k in terminal}
def reuse(path,width):
    series=defaultdict(dict)
    for k,pairs in path.items():
        for off in range(len(pairs)-width+1):
            x,y=zip(*pairs[off:off+width])
            if len(set(x))<width//2 or len(set(y))<width//2:continue
            series[x].setdefault(y,(k,off))
            series[y].setdefault(x,(k,off))
    return series
def variation(g):
    # A positive path witnesses a possible dependency, not unequal values.
    # Keep broadcasts out of the propagation. No conclusion from a missing path.
    uses=defaultdict(set)
    roots=set();loads=set()
    for k,v in g.defs.items():
        if v[1]=='call':
            name=v[2][6:]
            if name.startswith(('waveReadLane','waveActive','getDimensions')):continue
            if name.startswith(('threadId','flattenedThreadId','loadInput','waveGetLaneIndex',
                'primitiveID','domainLocation','outputControlPointID','sampleIndex')):roots.add(k)
            if name.startswith(('rawBufferLoad','bufferLoad','texture','sample','cbufferLoad')):loads.add(k)
        for arg in v[2:]:
            if arg in g.defs:uses[arg].add(k)
    def forward(seeds):
        paths={k:None for k in seeds};pending=deque(sorted(paths))
        while pending:
            k=pending.popleft()
            for node in sorted(uses[k]):
                if node in paths:continue
                paths[node]=k;pending.append(node)
        return paths
    thread=forward(roots)
    varying_ids=forward(loads&thread.keys())
    return thread,varying_ids
def one(r,text):
    g=scan.Graph(text);path=chains(g)
    thread,indexed=variation(g);out=[]
    for width in [4,8]:
        series=reuse(path,width)
        peak=max(map(len,series.values()),default=0)
        assert peak==int(r['share'+str(width)])
        if peak<2:continue
        for shared,others in series.items():
            if len(others)!=peak:continue
            def hits(keys,dep):return sum(k in dep for k in keys)
            targets=[k for k,off in others.values()]
            rhs=[k for p in others for k in p]
            out.append([r['hash'],r.get('stage','Cs'),r['program'],width,peak,len(set(targets)),
                hits(shared,thread),hits(shared,indexed),len(rhs),hits(rhs,thread),hits(rhs,indexed),
                sum(all(k in thread for k in p)for p in others),sum(all(k in indexed for k in p)for p in others),
                ' '.join(shared),' '.join(targets)])
    return out
def run_sharing(task):
    bank={r['hash']:r for r in rows(raw/'extra1/complete.csv')}
    dest=raw/'sharing.jsonl';known={}
    if task=='run':(data/'outside').mkdir(exist_ok=True)
    if dest.exists():
        for l in dest.read_text().splitlines():
            h,digest,measure=json.loads(l)
            assert h not in known;known[h]=(digest,measure)
    jobs=selected()
    if task=='run'and len(known)<len(jobs):
        with tempfile.TemporaryDirectory(dir=data)as tmp,dest.open('a')as output:
            for i,r in enumerate(jobs):
                h=r['hash']
                if h in known:continue
                measure=one(r,saved_graph(r,task,tmp,bank))
                known[h]=(r['digest'],measure)
                print(json.dumps([h,r['digest'],measure]),file=output,flush=True)
                if i%50==0:gc.collect();print(i,len(jobs),flush=True)
    assert len(known)==len(jobs)
    data0=[]
    for r in jobs:
        digest,measure=known[r['hash']]
        assert digest==r['digest']
        data0.extend(measure)
    save(raw/'sharing.csv','hash stage program k reuse outputs left_lane left_indexed right right_lane right_indexed varying_vectors indexed_vectors fixed uses',data0,task)
    for stage in ('Cs','Ms','Ps','Vs'):
        for k in [4,8]:
            z=[r for r in data0 if r[3]==k and r[1]==stage]
            if not z:continue
            print(stage,k,'IDs',len(set(r[0]for r in z)),len(z),'hits both sides',
                    sum(bool(r[6] and r[9])for r in z),'all lane',sum(r[6]==k and r[8]==r[9]for r in z),
                    'indexed',sum(r[7]==k and r[8]==r[10]for r in z))
if __name__=='__main__':
    task,=sys.argv[1:];locations(task);run_sharing(task)
