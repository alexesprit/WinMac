"""Conditional certificate for WinMac SSA. No name, shader ID or fixed descriptor offsets.
Assume stable disjoint reads, valid data and separate downstream convergence evidence.
"""
from ssa_masks import *
class Refusal(Exception):pass
def require(ok,why):
    if not ok:raise Refusal(why)
def cmp(g,key,op,a,b):
    return g.d[key]==['i1','cmp',str(op),a,b]
def const(g,key,ty,v):return g.d.get(key)==[ty,'int',str(v)]
def edge(g,src,target):
    return g.br[src]==['br',target]
def fixed(g,h):
    # Uniform annotation from the entry block, with an address depending
    # only on inline constant loads, literals, and scalar operations.
    if g.at.get(h)!='b0' or h not in g.ann:return False
    src,slot,kind,prop,e=g.ann[h]
    if (src,kind,prop)!=('heap',11,0):return False
    make=g.d[g.d[h][-2]]
    if make[:3]!=['dx.types.Handle','call','dx.op.createHandleFromHeap']:return False
    if not all(const(g,v,'i1',0) for v in make[-2:]):return False
    seen=set();pending=[e]
    while pending:
        k=pending.pop()
        if k in seen:continue
        seen.add(k)
        if k.startswith('c'):
            if g.d[k][1]!='int':return False
            continue
        if g.at[k]!='b0':return False
        ty,op,*q=g.d[k]
        if op=='extract':
            obj=g.d[q[0]]
            if obj[1:3]!=['call','dx.op.cbufferLoadLegacy.i32'] or g.ann[obj[4]][:3]!=('fixed',0,13):return False
            if g.d[obj[-1]][1]!='int':return False
        elif op=='bin' and q[0] in ['Add','LShr','Shl','And','Mul']:pending+=q[1:]
        elif op=='cmp' and q[0]=='34':pending+=q[1:]
        elif op=='select':pending+=q
        else:return False
    return True
def bounded(g,b):
    # Independent cap inside a body, separate from the outer bit count.
    op,c,y,n=g.br[b]
    if op!='cond' or (n==b)==(y==b):return False
    logic,pred=('Or','35') if n==b else ('And','36')
    if g.d[c][:3]!=['i1','bin',logic]:return False
    for k in g.d[c][-2:]:
        p=g.d[k]
        if p[:3]!=['i1','cmp',pred] or not const(g,p[4],'i32',16384):continue
        step=p[3];inc=g.d[step]
        if inc[:3]!=['i32','bin','Add'] or not const(g,inc[4],'i32',1):continue
        count=inc[3]
        if g.d[count][:2]!=['i32','phi'] or any(g.at[q]!=b for q in (count,step,k,c)):continue
        ph=g.phi(count)
        if len(ph)==2 and ph.get(b)==step and set(ph)==g.pred[b] and all(const(g,v,'i32',0) for t,v in ph.items() if t!=b):return True
    return False

pure={
    'dx.op.legacyF16ToF32':{131},'dx.op.binary.f32':{35,36},
    'dx.op.tertiary.f32':{46},'dx.op.unary.f32':{6,7,24,25},
}
def inspect_core(g,start,join,parent):
    seen=set();todo=[start];degree={}
    reads=0;views=set()
    while todo:
        b=todo.pop()
        if b in seen or b==join:continue
        seen.add(b)
        succ=g.edges(b)
        require(succ and parent not in succ,'body exit')
        degree[b]=len(g.pred[b]-{b,parent})
        if b in succ:require(bounded(g,b),'unbounded body')
        todo.extend(set(succ)-{b})
        for k in g.body[b]:
            ty,op,*q=g.d[k]
            if op in ['select','phi','extract','cmp']:continue
            if op=='cast' and q[0] in ('Bitcast','UiToFp','SiToFp'):continue
            if op=='bin' and (q[0] in ('Add','Sub','Mul','And','Or','Xor','Shl','LShr') or q[0]=='SDiv' and ty=='float'):continue
            require(op=='call','unknown op '+op)
            call=q[0]
            if call in pure and g.lit(q[1]) in pure[call]:continue
            require(call=='dx.op.rawBufferLoad.f32','effect '+call)
            _,opcode,h,offset,field,mask,align=q
            require(const(g,opcode,'i32',139) and g.d[field][1]=='undef' and
                    g.lit(mask) in (1,3,7,15) and const(g,align,'i32',4),'byte read')
            if h not in views:
                require(fixed(g,h),'dynamic read')
                views.add(h)
            reads+=1
    require(seen and g.pred[start]=={parent} and all(g.pred[b]<=seen for b in seen-{start}),'body entry')
    ready=[start];done=set()
    while ready:
        b=ready.pop()
        done.add(b)
        for e in set(g.edges(b))-{join,b}:
            degree[e]-=1
            if not degree[e]:ready.append(e)
    require(done==seen,'cycle')
    return seen,reads,views
def certify(g,red):
    require(g.header.split()[:5]==['compute','32','1','1','0'],'group or LDS')
    require(g.is_or(red),'operation')
    pre=g.at[red]
    z=g.body[pre]
    require(len(z)>=5 and z[-2]==red,'entry layout')
    a,dup,b,_,test=z[-5:]
    require(g.is_or(dup) and not g.use[dup] and g.d[dup][4]==a and g.d[red][4]==b,'paired OR')
    require(g.d[a]==g.d[b] and g.d[a][:2]==['i32','select'],'duplicate input')
    _,_,on,own,zero=g.d[b]
    require(const(g,on,'i1',-1) and const(g,zero,'i32',0),'neutral term')
    require(g.br[pre][:2]==['cond',test] and cmp(g,test,32,red,zero),'zero entry')
    empty,front=g.br[pre][2:]
    require(empty!=front and not g.body[empty] and g.pred[front]==g.pred[empty]=={pre},'entry edges')
    for k in g.body[front]:
        require(g.d[k][:2]==['i32','bin'] and g.d[k][2] in ['And','Add','Mul','Shl','LShr','Or'],'preheader')
    head,exit=[g.br[v][1] for v in [front,empty]]
    require(edge(g,front,head) and edge(g,empty,exit) and len(g.pred[head])==2,'header')
    back,=g.pred[head]-{front}
    h=g.body[head]
    require(10<=len(h)<=17 and all(g.d[x][:2]==['i32','phi'] for x in h[:-7]),'states')
    counter,*payload,phi=h[:-7]
    bc,low,lo1,lo2,bit,match,ok=h[-7:]
    require(g.phi(phi).get(front)==red and g.use[red]=={test,phi} and g.use[test]=={pre},'state uses')
    require(g.d[bc][:3]==['i32','call','dx.op.waveReadLaneFirst.i32'] and const(g,g.d[bc][3],'i32',118) and g.d[bc][4:]==[phi],'broadcast')
    require(g.d[low][:3]==['i32','call','dx.op.unaryBits.i32'] and const(g,g.d[low][3],'i32',32) and g.d[low][4:]==[bc],'first bit')
    for v,x in ((lo1,low),(lo2,lo1)):
        require(g.d[v][:4]==['i32','bin','And',x] and const(g,g.d[v][4],'i32',31),'bit bounds')
    require(g.d[bit][:3]==['i32','bin','Shl'] and const(g,g.d[bit][3],'i32',1) and g.d[bit][4]==lo2,'flag')
    require(g.d[match][:3]==['i32','bin','And'] and set(g.d[match][3:])=={bit,own},'ownership')
    require(cmp(g,ok,33,zero,match) and g.br[head][:2]==['cond',ok],'membership predicate')
    start,skip=g.br[head][2:]
    require(g.pred[skip]=={head} and not g.body[skip] and g.br[skip][0]=='br','bypass')
    join=g.br[skip][1]
    require(len(g.pred[join])==2,'join edges')
    combined=back==join
    require(len(g.body[join])==len(payload)+(5 if combined else 2),'join')
    values=g.body[join][:len(payload)]
    cleared,last=g.body[join][len(payload):len(payload)+2]
    if combined:
        inc,cap,done=g.body[join][-3:]
        require(g.d[done]==['i1','bin','Or',last,cap] and g.use[done]=={join},'combined cap')
        require(g.br[join]==['cond',done,g.br[join][2],head],'combined edges')
        require(g.d[cap][:4]==['i1','cmp','35',inc] and const(g,g.d[cap][4],'i32',16384),'combined limit')
        last_use=cap_use=done
    else:
        require(g.pred[back]=={join} and len(g.body[back])==2,'latch')
        require(g.br[join][:2]==['cond',last] and g.br[join][3]==back,'done branch')
        inc,cap=g.body[back]
        require(g.d[cap][:4]==['i1','cmp','36',inc] and const(g,g.d[cap][4],'i32',16384),'limit')
        require(g.br[back][:3]==['cond',cap,head] and g.br[g.br[back][3]]==['ret'],'escape')
        last_use=join;cap_use=back
    require(g.d[cleared][:3]==['i32','bin','Xor'] and set(g.d[cleared][3:])=={bc,bit} and cmp(g,last,32,bc,bit),'remove bit')
    require(g.phi(phi)=={front:red,back:cleared} and g.use[bc]=={low,cleared,last} and g.use[phi]=={bc},'loop-carried mask')
    leave=g.br[join][2]
    require(not g.body[leave] and g.pred[leave]=={join} and edge(g,leave,exit) and g.pred[exit]=={leave,empty},'exit')
    require(g.d[inc][:4]==['i32','bin','Add',counter] and const(g,g.d[inc][4],'i32',1),'step')
    require(g.phi(counter)=={front:zero,back:inc},'counter')
    for k,us in [(counter,{inc}),(inc,{counter,cap}),(cleared,{phi}),(last,{last_use}),(cap,{cap_use}),(bit,{match,cleared,last}),(match,{ok})]:
        require(g.use[k]==us,'extra state use')
    final=[v for v in g.body[exit] if g.d[v][1]=='phi']
    require(len(final)==len(values),'extra output')
    for p in payload:
        seed=g.phi(p);v=seed[back]
        require(v in values and g.phi(v).get(skip)==p and set(g.phi(v))==g.pred[join],'identity on skip')
        end=[x for x in final if g.phi(x)=={empty:seed[front],leave:v}]
        require(len(end)==1 and g.use[v]=={p,end[0]},'return payload')
    core,reads,views=inspect_core(g,start,join,head)
    require(all(g.at.get(u,u) in core for u in g.use[ok]-{head}),'owner escape')
    require(all(g.at.get(u,u) in core|{front} for k in g.body[front] for u in g.use[k]),'preheader escape')
    require(len(core & g.pred[join])==1,'body completion')
    allowed=core|{head,join}
    for block in core|{head}:
        for v in g.body[block]:
            if v==counter:continue
            require(all(g.at.get(x,x) in allowed for x in g.use[v]),'escaping value')
    return dict(duplicate=dup,union=red,broadcast=bc,source=own,remaining=phi,guard=ok,bit=bit,
                clear=cleared,last=last,header=head,body=len(core),loads=reads,roots=len(views),exit=exit)
def decision(g,k):
    try:return 'eligible',certify(g,k)
    except Refusal as e:return str(e),{}
    except (IndexError,ValueError,AssertionError,TypeError,KeyError):return 'unexpected shape',{}
def examine(keys):
    count=Counter()
    with (out/'guards.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('hash site result duplicate union broadcast source remaining guard bit clear last header body loads roots exit'.split())
        for h in keys:
            g=GraphSSA(h)
            for k in g.orsites():
                why,v=decision(g,k)
                w.writerow([h,k,why,*v.values()])
                count[why]+=1
    print(count)
if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1]!='all':
        for prefix in sys.argv[1:]:
            g=GraphSSA(identify(prefix))
            for k in g.orsites():print(k,decision(g,k))
    else:examine(rows)

