"""Corpus-wide local arithmetic screen using the existing pre-DXIL study exporter.

Retain one row per input including refusals. Temporary graphs are regenerable
from the local containers. This pass does not issue Metal commands.
"""
from matrix_pattern import *
from itertools import combinations
import gc
compiler=root/'direct/artifacts/module/compiler/target/release/examples/vote_emit'
def analyze(text):
    _,*lines=text.splitlines()
    counts=Counter()
    blocks=defaultdict(list)
    for line in lines:
        key,*a=line.split()
        if a[:3]in (['float','bin','Mul'],['float','bin','Add']):counts[a[2]]+=1
        elif a[:3]==['half','cast','FpTrunc']:counts['trunc']+=1
        elif a[:3]==['float','call','dx.op.tertiary.f32']:counts['fma']+=1
    count=[counts[k]for k in ('Mul','fma','Add','trunc')]
    if not counts['fma']and counts['Mul']<4:return ['none','few products',*count,0,0,0,0,0,0]
    g,kind,reason=read_pattern(text)
    sums={}
    for k,v in g.defs.items():
        if v[:2]!=('float','call')and v[:2]!=('float','bin'):continue
        if v[2]=='dx.op.tertiary.f32'and g.const(v[3])in (46,47):
            sums[k]=v[6:]
            operands=v[4:6]
        elif v[2]=='Mul':
            sums[k]=()
            operands=v[-2:]
        elif v[2]=='Add':
            sums[k]=v[-2:]
            continue
        else:continue
        x,y=operands
        if x.startswith('v')and y.startswith('v')and x!=y:
            blocks[g.block[k]].append((x,y))
    n_edges=cycles=p3=p4=p8=0
    for b,edges in blocks.items():
        # A symmetric, constant-free bipartite screen. A necessary 2×N
        # rectangle is much cheaper to test than all N×N combinations.
        adj=defaultdict(set)
        for x,y in edges:adj[x].add(y);adj[y].add(x)
        n_edges+=len(edges)
        repeated=Counter()
        for x,neighbors in adj.items():
            if len(neighbors)>1:
                repeated.update(combinations(sorted(y for y in neighbors if len(adj[y])>=2),2))
        for n in repeated.values():
            cycles+=n>=2;p3+=n>=3;p4+=n>=4;p8+=n>=8
    from functools import lru_cache
    @lru_cache(None)
    def depth(k):
        if k not in sums:return 0
        return 1+max((depth(x)for x in sums[k]),default=0)
    dp=max(map(depth,sums),default=0)
    return [kind,reason,*count,n_edges,cycles,p3,p4,p8,dp]
def new_record(row,f):
    h=row['hash']
    source=reports/'containers'/(h+'.cdxil')
    assert sha(source)==row['digest']
    oldgraph=data/'ssa'/(h+'.ssa')
    oldlog=raw/'ssa'/(h+'.log')
    if oldlog.exists():
        text=oldgraph.read_text()if oldgraph.exists()else ''
        stderr=oldlog.read_text()
    else:
        env={k:v for k,v in os.environ.items()if not k.startswith(('STUDY_','WINMAC_','RECORD_'))}
        task=sp.run([compiler,source],stdout=sp.PIPE,stderr=sp.STDOUT,check=False,
            env=dict(env,STUDY_SSA=str(f),STUDY_DEMAND='1',STUDY_VOTES='2',
                     STUDY_READERS='off',STUDY_SCOPE='off',STUDY_LDS='off'),timeout=60)
        text=f.read_text()if f.exists()else ''
        stderr=task.stdout.decode()
    if text:
        result=analyze(text)
        graph=hashlib.sha256(text.encode()).hexdigest()
    else:
        error=re.search(r'unsupported (?:effect|type) ([^(\n ]+)',stderr)
        result=['refused',error[1] if error else 'unknown']+['']*10
        graph=''
    return [h,row['digest'],graph,result,stderr if not text else '']
def scan(task):
    final=raw/'survey-graph.jsonl'
    mapping={r['hash']:r for r in rows(raw/'coverage.csv')}
    known={}
    if final.exists():
        for line in final.read_text().splitlines():
            a=json.loads(line)
            assert a[0]not in known and a[1]==mapping[a[0]]['digest']
            known[a[0]]=a
    assign(task,raw/'survey-compiler.sha',sha(compiler))
    if task=='run' and len(known)<len(mapping):
        with tempfile.TemporaryDirectory(dir=data)as td,final.open('a')as out:
            for h,r in mapping.items():
                if h in known:continue
                f=Path(td)/(h+'.ssa')
                record=new_record(r,f)
                if f.exists():f.unlink()
                known[h]=record
                print(json.dumps(record,separators=(',',':')),file=out,flush=True)
                if len(known)%100==0:gc.collect();print('screened',len(known),flush=True)
    assert set(known)==set(mapping)
    table=[];group=Counter()
    for h,row in mapping.items():
        hh,digest,graph,res,err=known[h]
        requested=any(float(y)>0 for k,y in row.items()if k.endswith('_calls'))
        group[res[0]]+=1
        table.append([h,row['program'],row['category'],int(requested),*res,graph])
    save(raw/'survey-graph.csv','hash program expected seen match reason mul mad add trunc edges n2 n3 n4 n8 depth digest',table,task)
    print(group,'refusals',Counter(q[5]for q in table if q[4]=='refused'))
    print('seen',Counter(q[4] for q in table if q[3]))
    for idx in [11,12,13,14]:
        val=[q for q in table if q[idx]]
        print('N',idx,len(val),sum(q[3]for q in val),'sample',','.join(q[1][:30]for q in val[:5]))
if __name__=='__main__':
    task,=sys.argv[1:];locations(task);scan(task)
