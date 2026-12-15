"""Broader, approximate FP32 coverage beyond the packed FP16 recurrence.

Test operand sharing AND dot chains. A reused source pair alone often just
represents many independent filter taps. Candidate metrics cannot prove a map.
"""
from matrix_missing import *
from itertools import combinations
import gc
def rectangles(adj,size):
    # An m-by-n product grid needs m vertices with at least n common neighbors.
    # No approximate graph isomorphism. Restrict to explicit SSA values here.
    neighbors=defaultdict(set)
    for k,ns in adj.items():
        if len(ns)>=size:
            for a,b in combinations(sorted(v for v in ns if len(adj[v])>=size),2):
                neighbors[(a,b)].add(k)
    viable=defaultdict(list)
    for (a,b),s in neighbors.items():
        if len(s)>=size:viable[a].append(b)
    for a,others in viable.items():
        for rest in combinations(others,size-1):
            shared=set(adj[a])
            for b in rest:shared&=adj[b]
            if len(shared)>=size:return (a,*rest),sorted(shared)[:size]
def block_pairs(group):
    adj=defaultdict(set)
    for a,b in group:
        if a==b:continue
        adj[a].add(b);adj[b].add(a)
    count=Counter()
    for k,ns in adj.items():
        if len(ns)>=2:count.update(combinations(sorted(v for v in ns if len(adj[v])>=2),2))
    return [max(count.values(),default=0),int(bool(rectangles(adj,4))),int(bool(rectangles(adj,8)))]
def evaluate(text):
    g=scan.Graph(text)
    roots=defaultdict(list)
    chains={}
    # Preserve operand order per path, also consider each entire sequence swapped.
    # Follow FP32 multiply-add and explicit binary adds. Stop at a PHI,
    # conversion, max/min, div, nonlinear operation or other outside source.
    phi=set(g.nodes('float','phi'))
    loop=set();terminals=set()
    for k,v in g.defs.items():
        if v[0]!='float':continue
        args=();pair=()
        if v[1:3]==('call','dx.op.tertiary.f32')and g.const(v[3])in (46,47):
            pair=v[4:6];args=v[6:]
        elif v[1:3]==('bin','Mul'):pair=v[3:5]
        elif v[1:3]==('bin','Add'):args=v[3:5]
        else:continue
        if pair:roots[g.block[k]].append(pair)
        t=[]
        for arg in args:
            if arg in phi:loop.add(k)
            t.extend(chains.get(arg,()))
            if arg in chains:terminals.discard(arg)
        if pair:t.append(pair)
        if t:
            chains[k]=tuple(t[-64:]);terminals.add(k)
    blocks=[block_pairs([p for p in e if all(v.startswith('v')for v in p)]) for e in roots.values()]
    common,outer4,outer8=map(max,zip(*blocks))if blocks else (0,0,0)
    panels=[];deep=max(map(len,chains.values()),default=0)
    for width in [4,8,16]:
        windows=set();sources=defaultdict(set)
        for end in sorted(terminals):
            path=chains[end]
            for last in range(width,len(path)+1):
                q=path[last-width:last]
                a,b=zip(*q)
                # Track explicit ordered vectors. Drop a repeated scalar.
                if len(set(a))<width//2 or len(set(b))<width//2:continue
                windows.add((a,b))
                sources[a].add(b);sources[b].add(a)
        n,star=max(((len(v),k)for k,v in sources.items()),default=(0,()))
        panels.extend([len(windows),n,int(bool(rectangles(sources,4)))if n>=4 else 0])
    return [len(roots),sum(map(len,roots.values())),common,outer4,outer8,deep,len(loop),*panels]
def recover(r,folder,tag='extra1'):
    h=r['hash'];original=data/'ssa'/(h+'.ssa')
    if original.exists():source=original.read_text()
    else:
        f=Path(folder)/(h+'.ssa')
        p=reports/'containers'/(h+'.cdxil')
        compiler=data/tag/'survey_emit'if r['extended']=='1'else scan.compiler
        env={k:v for k,v in os.environ.items()if not k.startswith(('STUDY_','WINMAC_','RECORD_'))}
        sp.run([compiler,p],env=dict(env,STUDY_SSA=str(f),STUDY_VOTES='2',STUDY_DEMAND='1',
            STUDY_LDS='off',STUDY_SCOPE='off',STUDY_READERS='off'),capture_output=True,check=True,timeout=60)
        source=f.read_text();f.unlink()
    assert hashlib.sha256(source.encode()).hexdigest()==r['digest'],h
    return source
def profile(task):
    rows0=rows(raw/'extra1/complete.csv')
    relevant=[r for r in rows0 if r['seen']=='1'and r['digest']and int(r['mad'])+int(r['mul'])>=4]
    dest=raw/'geometry.jsonl';known={}
    if dest.exists():
        for l in dest.read_text().splitlines():
            h,digest,info=json.loads(l)
            assert h not in known;known[h]=(digest,info)
    if task=='run'and len(known)<len(relevant):
        with tempfile.TemporaryDirectory(dir=data)as path,dest.open('a')as out:
            for i,r in enumerate(sorted(relevant,key=lambda r:-int(r['n8']))):
                h=r['hash']
                if h in known:continue
                info=evaluate(recover(r,path))
                known[h]=(r['digest'],info)
                print(json.dumps([h,r['digest'],info]),file=out,flush=True)
                if (i+1)%50==0:gc.collect();print(i+1,len(relevant),flush=True)
    assert len(known)==len(relevant)
    data0=[]
    for r in relevant:
        digest,v=known[r['hash']]
        assert digest==r['digest']
        data0.append([r['hash'],r['program'],r['match'],*v,digest])
    cols='hash program match blocks muls common outer4 outer8 longest phi_inputs k4 share4 plane4 k8 share8 plane8 k16 share16 plane16 digest'
    save(raw/'geometry.csv',cols,data0,task)
    for label in cols.split()[5:-1]:
        vals=Counter(q[cols.split().index(label)]for q in data0)
        print(label,len(data0)-vals[0],max(vals),sum(n for k,n in vals.items()if k>=4))
if __name__=='__main__':
    task,=sys.argv[1:];locations(task);profile(task)
