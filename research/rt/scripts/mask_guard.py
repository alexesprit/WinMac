"""An opt-in research rule for read-only fixed-view mask loops.
Requires immutable input data and descriptors, structured entry and no
downstream dependence on reconvergence. Runtime conditions are NOT proven here.
"""
from mask_shape import *
from collections import deque
class Reject(Exception):pass
def need(ok,why):
    if not ok:raise Reject(why)
def pairs(g,v):
    text=g.s[v]
    m=re.fullmatch(r'phi (i32|float) (.*)',text)
    need(m,'state type')
    args=re.findall(r'\[ ([-.%$\w]+), ('+var+r') \]',m[2])
    need(len(args)==2 and args[0][1]!=args[1][1],'state sources')
    return {b:t for t,b in args}
def want(g,v,rhs):
    need(g.s.get(v)==rhs,'expected '+rhs.split()[0])
def incoming(g,b):
    return [v for v in g.lines[b] if g.s[v].startswith('phi ')]
def validate(g,x):
    phi=x['state'];red=x['reduce'];own=x['own']
    pre=g.block[red];head=g.block[phi]
    blocks=g.loops(phi,red)
    need(head in blocks,'natural loop')
    edges=branch(g,pre)
    need(len(edges)==3,'entry edge')
    guard,exit,front=edges
    want(g,red,f'call i32 @air.simd_or.u.i32(i32 {own})')
    want(g,guard,f'icmp eq i32 {red}, 0')
    need(g.lines[pre][-3:-1]==[red,guard] and g.users[red]=={guard,phi},'entry uses')
    need(g.users[guard]=={g.lines[pre][-1]},'entry control')
    if front==head:prior=pre
    else:
        prior=front
        need(g.pred[front]=={pre} and branch(g,front)==[head],'preheader')
        need(all(g.s[u].split()[0] in {'shl','add','lshr','and','or','mul'} for u in g.lines[front][:-1]),'preheader effects')
        need(all(g.block[v] in blocks or g.block[v]==front for u in g.lines[front] for v in g.users[u]),'preheader escape')
    back=g.pred[head]-{prior}
    need(len(back)==1 and prior in g.pred[head],'header entry')
    latch,=back
    need(latch in blocks,'latch')
    states=incoming(g,head)
    need(3<=len(states)<=10 and states[-1]==phi,'phis')
    counter=states[0];payloads=states[1:-1]
    need(pairs(g,phi).get(prior)==red and pairs(g,counter).get(prior)=='0','initial state')
    item=g.lines[head]
    need(item[:len(states)]==states and len(item)==len(states)+9,'header size')
    bc,zero,low,pos,masked,flag,meet,test,term=item[len(states):]
    want(g,bc,f'call i32 @air.simd_broadcast_first.u.i32(i32 {phi})')
    want(g,zero,f'icmp eq i32 {bc}, 0')
    want(g,low,f'call i32 @air.ctz.i32(i32 {bc}, i1 false)')
    want(g,pos,f'select i1 {zero}, i32 -1, i32 {low}')
    want(g,masked,f'and i32 {pos}, 31')
    want(g,flag,f'shl i32 1, {masked}')
    need(g.s[meet] in [f'and i32 {flag}, {own}',f'and i32 {own}, {flag}'],'ownership')
    c,yes,no=branch(g,head)
    need(c==test,'test branch')
    if g.s[test]==f'icmp ne i32 {meet}, 0':body,join=yes,no
    else:
        want(g,test,f'icmp eq i32 {meet}, 0')
        body,join=no,yes
    need(body in blocks and join in blocks and head in g.pred[join] and len(g.pred[join])==2,'join')
    joins=incoming(g,join)
    need(len(joins)==len(payloads) and g.lines[join][:len(joins)]==joins,'join phis')
    tail=g.lines[join][len(joins):]
    # Both representations remove exactly one bit and cannot reach the safety exit.
    if join==latch:
        need(len(tail)==6,'single latch')
        update,last,step,limit,done,end=tail
        want(g,limit,f'icmp ugt i32 {step}, 16383')
        want(g,done,f'or i1 {last}, {limit}')
        need(branch(g,latch)==[done,exit,head],'latch edge')
    else:
        need(len(tail)==2 and len(g.lines[latch])==4 and g.pred[latch]=={join},'split latch')
        last,end=tail
        update,step,limit,_=g.lines[latch]
        want(g,limit,f'icmp ult i32 {step}, 16384')
        need(branch(g,join)==[last,exit,latch] and branch(g,latch)[:2]==[limit,head],'latch edge')
    want(g,last,f'icmp eq i32 {bc}, {flag}')
    want(g,step,f'add i32 {counter}, 1')
    need(g.s[update] in [f'xor i32 {flag}, {bc}',f'xor i32 {bc}, {flag}'],'clear lowest')
    need(pairs(g,counter).get(latch)==step and pairs(g,phi).get(latch)==update,'backedge')
    need(g.pred[exit]=={pre,join} and len(incoming(g,exit))==len(joins),'exit shape')
    paths={pairs(g,e)[join]:pairs(g,e)[pre] for e in incoming(g,exit)}
    for value in payloads:
        src=pairs(g,value)
        carried=src[latch]
        need(carried in joins and pairs(g,carried).get(head)==value,'pass through')
        need(paths.get(carried)==src[prior],'zero iterations')
    need(outputs(g,blocks)==set(joins),'extra escapes')
    need(all(g.block[u] in blocks or u in incoming(g,exit) for j in joins for u in g.users[j]),'other state uses')
    core=blocks-{head,latch,join}
    need(all(g.block[u] in {head,join,latch} for v in [counter,phi,bc,step,zero,limit,update,last] for u in g.users[v]),'iteration dependence')
    need(all(g.block[u] in blocks for v in core for line in g.lines[v] for u in g.users[line]),'body escapes')
    audit_core(g,core,head,body,join)
    return red,bc,own,phi

allowed={'air.convert.f.f32.f.f16','air.fast_fabs.f32','air.fast_fmax.f32','air.fast_rsqrt.f32',
         'air.fast_saturate.f32','air.fast_sqrt.f32','air.fma.f32','air.saturate.f32','air.rsqrt.f32','air.fmax.f32','air.dot.v3f32'}
primitives=set('add and bitcast br fadd fcmp fdiv fmul fneg fsub getelementptr icmp lshr or phi select shl switch trunc uitofp xor zext mul insertelement extractelement'.split())
def audit_load(g,line,core):
    p=re.fullmatch(r'load (float|i32), (?:float|i32) addrspace\(1\)\* ('+var+'), align (4|8|16)',line)
    need(p,'load')
    ptr=p[2];seen=set()
    while g.block.get(ptr) in core:
        need(ptr not in seen,'pointer cycle')
        seen.add(ptr)
        rhs=g.s[ptr]
        m=re.match(r'(?:bitcast |getelementptr (?:inbounds )?[^,]+, )(?:i8|i32|float) addrspace\(1\)\* ('+var+r')(?=,| )',rhs)
        need(m,'pointer provenance')
        ptr=m[1]
    need(re.fullmatch(r'load (i8|i32|float) addrspace\(1\)\*, \1 addrspace\(1\)\* addrspace\(2\)\* '+var+r', align 8',g.s.get(ptr,'')),'not an outside view')
    return ptr
def bounded(g,b):
    # A single self-edge is allowed only with an independent reset and limit.
    args=branch(g,b)
    if len(args)!=3 or args[1:].count(b)!=1:return False
    cond=g.s.get(args[0],'')
    exit_true=args[2]==b
    if not cond.startswith('or i1 ' if exit_true else 'and i1 '):return False
    condition='icmp ugt i32 ('+var+'), 16383' if exit_true else 'icmp ult i32 ('+var+'), 16384'
    for test in names.findall(cond):
        cmp=re.fullmatch(condition,g.s.get(test,''))
        if not cmp:continue
        inc=re.fullmatch(r'add i32 ('+var+'), 1',g.s.get(cmp[1],''))
        if not inc or g.block[cmp[1]]!=b or g.block[inc[1]]!=b:continue
        edges=pairs(g,inc[1])
        if set(edges)==g.pred[b] and edges.get(b)==cmp[1] and '0' in edges.values():return True
    return False

def audit_core(g,core,head,body,join):
    succ=defaultdict(set)
    degrees={b:0 for b in core}
    for b in core:
        for pred in g.pred[b]:
            need(pred in core or pred==head and b==body,'external entry')
            if pred==b:need(bounded(g,b),'unbounded self-loop')
            elif pred in core:degrees[b]+=1
        for key in g.lines[b]:
            line=g.s[key];op=line.split()[0]
            if op=='load':
                audit_load(g,line,core)
            elif op=='call':
                m=re.match(r'call [^@]*@([.a-z0-9_]+)\(',line)
                need(m and m[1] in allowed,'call')
            elif op in primitives or op in (']','i32'):
                if op=='i32':need(re.fullmatch('i32 -?[0-9]+, label '+var,line),'case')
                if op in ['br','switch','i32']:
                    for dst in re.findall(r'label ('+var+')',line):
                        need(dst in core or dst==join,'external exit')
                        succ[b].add(dst)
            else:raise Reject('instruction '+op)
        need(succ[b],'terminator')
    need([k for k in degrees if not degrees[k]]==[body],'entry')
    pending=[body];seen=set()
    while pending:
        b=pending.pop()
        seen.add(b)
        for v in succ[b]-{join,b}:
            degrees[v]-=1
            if degrees[v]==0:pending.append(v)
    need(seen==core,'cycle')
def decision(g,x):
    try:
        return 'candidate',validate(g,x)
    except Reject as e:return str(e),None
    except (ValueError,KeyError,IndexError,TypeError):return 'unexpected form',None
def analyze():
    counts=Counter()
    with (r/'mask-guard.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('hash site decision broadcast own phi'.split())
        for h,items in accepted().items():
            g=Graph(file(h,'-typed.original.ll').read_text(),True)
            for x in items:
                why,values=decision(g,x);counts[why]+=1
                w.writerow([h,x['reduce'],why,*(values[1:] if values else ('','',''))])
    print(counts)
if __name__=='__main__':analyze()
