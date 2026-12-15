"""Conditional SSA experiment. Check each nested broadcast under the ORIGINAL
iteration. Assumes valid typed SSA, defined operations with deterministic results,
converged word-loop entry, stable nonaliasing input, downstream reconvergence.
"""
from ssa_guard import *
import ssa_guard
from types import FunctionType
atlas=root/'rt/artifacts/nested'
ledger=root/'rt/raw/nested'
for p in atlas,ledger:p.mkdir(exist_ok=True)
first='dx.op.waveReadLaneFirst.i32'
def context(g,k):
    # Reuse all checks in the previous certificate unmodified. Check candidates
    # deferred here only after a second pass over the entire body and dependencies.
    local=dict(vars(ssa_guard),pure={**pure,first:{118}})
    inspect=FunctionType(inspect_core.__code__,local)
    seen=[]
    def record(*args):
        result=inspect(*args)
        seen.append(result[0])
        return result
    local['inspect_core']=record
    plan=FunctionType(certify.__code__,local)(g,k)
    core,=seen
    inner=[v for b in sorted(core) for v in g.body[b] if g.d[v][1:3]==['call',first]]
    require(inner,'ordinary')
    return plan,core,inner

def words(g,k,exit,variant='guard'):
    # Outer word and watchdog are both uniform by induction. No path can
    # skip or repeat an iteration before entering this bit traversal.
    op,c,nextb,head=g.br[exit]
    logic,preds='Or',('32','35')
    if variant!='empty' and g.d[c][:3]==['i1','bin','And']:
        nextb,head=head,nextb
        logic,preds='And',('33','36')
    require(op=='cond' and nextb!=head and exit in g.pred[head],'word latch')
    if variant=='empty':require(len(g.pred[head])==2,'unexpected shape')
    require(len(g.pred[head])==2,'word predecessors')
    front,=g.pred[head]-{exit}
    if variant=='empty':require(not g.body[front],'word seed')
    require(edge(g,front,head) and all(g.d[u][1] in ('cast','bin','cmp','select') for u in g.body[front]),'word seed')
    require(g.d[c][:3]==['i1','bin',logic] and g.at[c]==exit,'word limits')
    result=[]
    for v,p,lim in zip(g.d[c][3:],preds,(8,16384)):
        typ,op,pred,step,stop=g.d[v]
        require((typ,op,pred)==('i1','cmp',p) and const(g,stop,'i32',lim),'word limit')
        typ,op,add,i,one=g.d[step]
        require((typ,op,add)==('i32','bin','Add') and const(g,one,'i32',1),'word step')
        require(g.at[v]==g.at[step]==exit and g.at[i]==head and g.d[i][:2]==['i32','phi'],'word position')
        ph=g.phi(i)
        require(set(ph)=={exit,front} and ph[exit]==step and const(g,ph[front],'i32',0),'word recurrence')
        result.append(i)
    require(len(set(result))==2,'word counters')
    require(len(g.body[exit])==sum(g.d[v][1]=='phi' for v in g.body[exit])+5,'latch effects')
    pre=g.at[k]
    todo=[head];done=set()
    while todo:
        b=todo.pop()
        if b in done:continue
        require(b not in (exit,front,nextb),'word bypass')
        done.add(b)
        if b==pre:continue
        succ=g.edges(b)
        require(succ and head not in succ,'word exit')
        todo+=succ
    require(pre in done and all(g.pred[b]<=done for b in done-{head}),'word entry')
    ready=[head];covered=set()
    while ready:
        b=ready.pop();covered.add(b)
        if b!=pre:ready.extend(e for e in set(g.edges(b)) if g.pred[e]<=covered)
    require(covered==done,'word cycle')
    todo=[nextb];visited=set()
    while todo:
        b=todo.pop()
        if b in visited:continue
        require(b not in done,'word reentry')
        visited.add(b);todo+=g.edges(b)
    return result[0]

def proof(g,k,variant='guard'):
    z,core,inner=context(g,k)
    ind=words(g,k,z['exit'],variant)
    body=core|{g.br[g.at[k]][3]} if variant=='guard' else core
    bit=g.body[z['header']][-6] # ctz of the original uniform broadcast
    roots={ind,bit}
    deps=[];allseen=set();reads=set();handles=set()
    for v in inner:
        require(g.d[v][:3]==['i32','call',first] and len(g.d[v])==5 and const(g,g.d[v][3],'i32',118),'first shape')
        arg=g.d[v][4]
        require(arg.startswith('v') and g.d[arg][0]=='i32','first operand')
        todo=[arg];seen=set()
        while todo:
            u=todo.pop()
            if u in seen:continue
            seen.add(u)
            if u in roots:continue
            ty,op,*q=g.d[u]
            if u.startswith('c'):
                require(op in ('int','float'),'operand literal')
                continue
            require(g.at[u] in body,'external input')
            if op=='select':todo+=q
            elif op=='cast' and q[0]=='Bitcast':todo+=q[1:]
            elif op=='cmp' and q[0]=='32':todo+=q[1:]
            elif op=='bin' and q[0] in ('Add','Sub','Mul','And','Or','Shl','LShr'):todo+=q[1:]
            elif op=='call' and q[0] in pure and g.lit(q[1]) in pure[q[0]]:todo+=q[2:]
            elif op=='extract' and q[1]=='0':
                obj=q[0];load=g.d[obj]
                require(g.at[obj] in core and load[:3]==['dx.types.ResRet.f32','call','dx.op.rawBufferLoad.f32'],'load')
                # inspect_core already validates opcode, undef field, alignment,
                # mask, and entry-local fixed handle. Require scalar offset form.
                require(const(g,load[-2],'i8',1) and g.d[load[5]][0]=='i32','load width')
                handles.add(load[4]);reads.add(obj);todo.append(load[5])
            else:raise Refusal('operand '+op)
        require(roots<=seen,'dependency roots')
        deps.append((v,arg));allseen|=seen
    require(len(handles)==1,'record sources')
    return z,ind,deps,len(allseen),len(reads)
denied=(Refusal,IndexError,ValueError,TypeError,KeyError,RecursionError,AssertionError)
def inspect_site(g,k,variant='guard'):
    try:return 'conditional',proof(g,k,variant)
    except Refusal as e:return str(e),None
    except denied:return 'unexpected shape',None
def commands(g):
    used=set()
    for k in g.orsites():
        why,info=inspect_site(g,k)
        if not info:continue
        z,ind,pairs,_,_=info
        a=[z[j] for j in 'duplicate union broadcast source remaining guard bit clear last'.split()]
        writes=[*a[:3],*a[5:],*(v for v,arg in pairs)]
        require(all(i.startswith('v') and i[1:].isdigit() for i in writes+a+[arg for v,arg in pairs]),'value kind')
        require(len(set(writes))==len(writes) and not used.intersection(writes),'overlap')
        used.update(writes)
        # Keep the nested identities and their traversal on a single record.
        yield ' '.join(x[1:] for x in a+[t for pair in pairs for t in pair])
def select(s):
    try:return list(commands(GraphSSA(code=s)))
    except denied:return []
def screen(keys,variant='guard'):
    assert variant in ('empty','preheader','guard')
    totals=Counter()
    with (ledger/(variant+'.csv')).open('w',buffering=1) as f:
        w=csv.writer(f)
        w.writerow('program site result header ind deps reads pairs'.split())
        for h in keys:
            g=GraphSSA(h)
            for k in g.orsites():
                why,info=inspect_site(g,k,variant)
                totals[why]+=1
                if not info:w.writerow([h,k,why]);continue
                z,ind,deps,n,r=info
                w.writerow([h,k,why,z['header'],ind,n,r,' '.join(a+'='+b for a,b in deps)])
    print(totals)
if __name__=='__main__':
    if sys.argv[1]=='screen':screen(rows,*sys.argv[2:])
    elif sys.argv[1]=='select':
        for line in select(sys.stdin.read()):print(line)
    else:
        g=GraphSSA(identify(sys.argv[1]))
        for k in g.orsites():print(k,inspect_site(g,k))

