"""Diagnostic SSA name liveness. PHI uses belong on incoming edges.
Ignore aggregate widths, uniformity and late physical-register merging."""
from memory_ir import *
from collections import defaultdict,deque
sys.path.insert(0,str(root/'rt/scripts'))
from traversal import Graph,var,names
phiarg=re.compile(r'\[ (.*?), ('+var+r') \]')
token=re.compile(var+r'$')
def live_graph(src):
    data=src.split('define void @main(',1)[1].split('\n}',1)[0]
    sig,body=data.split('\n',1)
    args=set(re.findall(r'('+var+r')(?=[,)])',sig))
    g=Graph(body,True)
    implicit='%'+str(1+max((int(v[1:]) for v in args if v[1:].isdigit()),default=-1))
    assert g.lines and args
    inside=set(g.s)|args
    pred=g.pred
    succ=defaultdict(set)
    for b,prev in pred.items():
        assert b in g.lines
        for p in prev:succ[p].add(b)
    for b,lines in g.lines.items():
        assert bool(succ[b]) or g.s[lines[-1]] in ('ret void','unreachable'),(b,g.s[lines[-1]])
    assigned=defaultdict(set);edge=defaultdict(set);needed=defaultdict(set)
    inputs={};phi=set();phase=set()
    for b,lines in g.lines.items():
        seen=assigned[b]
        for sym in lines:
            rhs=g.s[sym]
            if rhs.startswith('phi '):
                assert b not in phase
                phi.add(sym);inputs[sym]=()
                values=phiarg.findall(rhs)
                assert len(values)==rhs.count('[ '),(sym,rhs[:80])
                ps=set()
                for val,prev in values:
                    if prev==implicit and 'entry' in g.lines:prev='entry'
                    ps.add(prev)
                    edge[prev].update(t for t in names.findall(val) if t in inside)
                assert ps==pred[b],(b,ps^pred[b])
            else:
                phase.add(b)
                inputs[sym]=tuple(t for t in names.findall(rhs) if t in inside)
                needed[b].update(t for t in inputs[sym] if t not in seen)
            if sym.startswith('%'):seen.add(sym)
    queue=deque(reversed(g.lines));pending=set(queue)
    livein=defaultdict(set);liveout={}
    while queue:
        b=queue.popleft();pending.remove(b)
        vals=set(edge[b])
        for t in succ[b]:vals.update(livein[t])
        liveout[b]=vals
        new=needed[b]|(vals-assigned[b])
        if livein[b]!=new:
            assert livein[b]<=new
            livein[b]=new
            for p in pred[b]:
                if p not in pending:
                    queue.append(p);pending.add(p)
    assert livein[next(iter(g.lines))]<=args
    g.inputs=inputs;g.livein=livein;g.liveout=liveout;g.args=args;g.phi=phi
    return g
# Simple sound sufficient conditions for an i32 value's representation.
# No relaxed float assumptions, no implicit freedom to move texture reads.
integer=r'(?:'+var+r'|-?\d+)'
bits=re.compile(r'^(and|or|xor|lshr|ashr) i32 ('+integer+r'), ('+integer+r')$')
ext=re.compile(r'^(zext|sext) i(?:1|8|16) '+var+r' to i32$')
choice=re.compile(r'^select i1 '+var+r', i32 ('+integer+r'), i32 ('+integer+r')$')
def bounds(g):
    facts={};joins={}
    for k,line in g.s.items():
        if not k.startswith('%'):continue
        if (q:=ext.match(line)):facts[k]=1 if q[1]=='zext' else 2
        elif (q:=bits.match(line)):
            op,x,y=q.groups()
            if op=='and' and y.isdigit() and int(y)<=65535:facts[k]=1
            elif op in ('lshr','ashr') and y.isdigit() and 16<=int(y)<=31:facts[k]=1 if op=='lshr' else 2
            elif op in ('and','or','xor'):joins[k]=(op,[x,y])
        elif (q:=choice.match(line)):joins[k]=('select',q.groups())
        elif line.startswith('phi i32 '):
            src=[v for v,p in phiarg.findall(line)]
            if src and all(x.startswith('%') or x.lstrip('-').isdigit() for x in src):joins[k]=('phi',src)
    def f(x):
        if x.startswith('%'):return facts.get(x,0)
        v=int(x);return int(0<=v<=65535)+2*int(-32768<=v<=32767)
    change=True
    while change:
        change=False
        for k,(op,args) in joins.items():
            z=3;one=0
            for x in args:
                code=f(x);z&=code;one|=code
            if op=='and':z|=one&1
            if z and z!=facts.get(k,0):facts[k]=z;change=True
    return facts
groups='small widen pred i16 load texture address bitcast phi other'.split()
def tag(g,facts,v):
    if v in facts:return 'small'
    s=g.s.get(v,'')
    if '@air.convert.f.f32.f.f16(' in s:return 'widen'
    if s.startswith(('icmp ','fcmp ','phi i1 ')):return 'pred'
    if s.startswith(('trunc i32 ','phi i16 ','bitcast i16 ','bitcast half ')) and s.endswith(('i16','half')):return 'i16'
    if s.startswith('load '):return 'load'
    if '@air.read_texture' in s or '@air.sample' in s:return 'texture'
    if s.startswith(('getelementptr ','inttoptr ')) or s.endswith('*'):return 'address'
    if s.startswith('bitcast '):return 'bitcast'
    if s.startswith('phi '):return 'phi'
    return 'other'
def sweep(g):
    facts=bounds(g)
    cats={k:tag(g,facts,k) for k in g.s if k.startswith('%')}
    cats.update({k:'other' for k in g.args})
    out=[]
    for b,ls in g.lines.items():
        live=g.liveout[b].copy()
        peak=len(live);at='exit';peakset=live.copy()
        phis=set();best=width=sum(t in facts for t in live);wb=peak
        for v in reversed(ls):
            if v in g.phi:phis.add(v);continue
            if v in live:
                live.remove(v);width-=int(v in facts)
            for z in g.inputs[v]:
                if z not in live:live.add(z);width+=int(z in facts)
            if len(live)>peak:peak=len(live);peakset=live.copy();at=v
            if width>best:best=width;wb=len(live)
        live-=phis
        assert live==g.livein[b]
        counts=Counter(cats[v] for v in peakset)
        out.append([b,len(ls),len(phis),len(live),len(g.liveout[b]),peak,at,best,wb,*[counts[t] for t in groups]])
    return out,facts
def run(key,fam,stage,p,mode):
    t=live_graph(p.read_text());data,facts=sweep(t)
    row=max(data,key=lambda z:z[5]);maxs=max(z[7] for z in data)
    header='block lines phis livein liveout peak before max_small at_count '+' '.join(groups)
    if key in (focus,series[0]['hash'],'current','A-hair','A-nohair'):
        save(log/(key+'-'+stage+'-blocks.csv'),header,data,mode)
    return [key,fam,stage,len(data),len(t.s),len(facts),maxs,*row,sha(p)]
summary='key family stage blocks lines proved max_proved block block_size phis livein liveout peak before max_small at_count '+' '.join(groups)+' sha'
def visit(mode,selection):
    path=log/('peaks-'+selection+'.csv')
    selected=[]
    ids={focus,series[0]['hash'],'current','A-hair','A-nohair'}
    for key,fam,stage,p in entries():
        if stage=='dxil' or (key not in ids and selection=='pilot'):continue
        selected.append((key,fam,stage,p))
    if mode=='run':
        import csv
        old={(q['key'],q['stage']):q for q in rows(log/'peaks-pilot.csv')} if selection=='all' else {}
        done=rows(path) if path.exists() else []
        with path.open('a',buffering=1) as out:
            w=csv.writer(out)
            if not out.tell():w.writerow(summary.split())
            for i,args in enumerate(selected):
                if i<len(done):
                    assert [done[i][k] for k in ['key','family','stage']]==list(args[:3]) and sha(args[3])==done[i]['sha']
                    continue
                if (args[0],args[2]) in old:
                    rec=old[args[0],args[2]]
                    assert sha(args[3])==rec['sha']
                    w.writerow(list(rec.values()))
                    continue
                q=run(*args,mode)
                print(*q[:14],flush=True);w.writerow(q)
    elif mode=='audit':save(path,summary,[run(*a,mode) for a in selected],mode)
if __name__=='__main__':visit(*sys.argv[1:])
