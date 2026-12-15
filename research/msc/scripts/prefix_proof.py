"""Independent structural checks on the emitted (folded and numbered) graph."""
from prefix_host import *
import hashlib
from collections import Counter
from coeff_scan import candidates
def key(*fields):
    return hashlib.sha256(repr(fields).encode()).hexdigest()
def literal(g,v):
    if v.startswith('c') and v[1:].isdigit() and g.d[v][:2]==['i32','int']:
        return int(g.d[v][2])
    return v
def denotation(g,block,initial,arms=None):
    values=dict(initial)
    def ref(k):return values.get(k,literal(g,k))
    for v in block:
        ty,op,*args=g.d[v]
        if arms is not None and op=='select' and args[0] in arms:
            values[v]=ref(args[1] if arms[args[0]] else args[2])
        elif op=='bin' and args[0]=='Add' and ty=='i32' and all(type(ref(k)) is int for k in args[1:]):
            values[v]=(ref(args[1])+ref(args[2]))&0xffffffff
        else:values[v]=key(ty,op,*map(ref,args))
    return values
def prove(old,g,site,remap):
    b,index,start,reads,_=site
    pre,=old.pred[b]-{b}
    _,cond,ex,_=old.br[b]
    post=old.br[ex][1]
    phis=old.body[b][:3];iv=phis[1]
    assert iv==index
    head=remap[b];entry=remap[pre];merge=remap[ex]
    branch,done,bypass,via=g.br[entry]
    assert branch=='cond' and g.br[via]==['br',head] and not g.body[via]
    assert g.br[bypass]==['br',merge] and not g.body[bypass]
    _,term,last,back=g.br[head]
    assert term==cond and back==head and g.br[last]==['br',merge] and not g.body[last]
    assert g.pred[head]=={via,head} and g.pred[merge]=={last,bypass}
    assert g.br[merge]==['br',remap[post]]
    assert g.body[head][:3]==phis and len(g.body[merge])==1
    seeds=tuple(old.phi(k)[pre] for k in phis)
    updates=tuple(old.phi(k)[b] for k in phis)
    assert all(g.phi(k)[head]==old.phi(k)[b] for k in phis)
    # Evaluate the old *actual operands* with each test replaced by its known
    # truth value. Hash trees preserve all types, constants, operations and order
    # within the expression DAG. No reassociation of floating-point expressions.
    arms={v:old.lit(old.d[v][-1]) for v in old.body[b] if old.d[v][:4]==['i1','cmp','32',iv]}
    assert sorted(arms.values())==list(range(start,8))
    state=list(map(lambda v:literal(old,v),seeds))
    stopped=None;body=old.body[b][3:]
    assert state[:2]==[0,1]
    for i in range(1,8):
        env=dict(zip(phis,state))
        modeled=denotation(old,body,env,{v:n==i for v,n in arms.items()})
        step=[modeled[v] for v in updates]
        assert step[:2]==[i,i+1]
        stop=modeled[cond]
        if stopped is not None:
            step[2]=key('i32','select',stopped,state[2],step[2])
            if start==2:stop=key('i1','bin','Or',stopped,stop)
        stopped=stop;state=step
    actual=denotation(g,g.body[entry],{})
    assert [actual.get(g.phi(k)[via],literal(g,g.phi(k)[via])) for k in phis]==state
    assert actual[done]==stopped
    # Re-evaluate the old tail for an arbitrary post-prefix state. Here only
    # the row tests become constant. Steps, guard and state remain symbolic.
    expected=denotation(old,body,{},dict.fromkeys(arms,False))
    tail=denotation(g,g.body[head][3:],{})
    assert all(tail[v]==expected[v] for v in (*updates,cond))
    mergephi,=g.body[merge]
    assert g.phi(mergephi)=={last:updates[2],bypass:g.phi(phis[2])[via]}
    user,=[k for k in old.body[post] if old.d[k][1]=='phi' and old.phi(k).get(ex)==updates[2]]
    assert g.phi(user)=={remap[u]:(mergephi if u==ex else val) for u,val in old.phi(user).items()}
    def calls(graph,block):return Counter(graph.d[k][2] for k in block if graph.d[k][1]=='call')
    original=calls(old,body)
    assert calls(g,g.body[head])==original
    assert calls(g,g.body[entry])==Counter({k:(v if 'rawBuffer' in k else 7*v) for k,v in original.items()})
    return {pre,b,ex},user,{via,last,bypass}
def compare(a,b,sites):
    labels=lambda s:[f'b{i}' for i in range(len(s))]
    assert list(b.br)==labels(b.br) and list(a.br)==labels(a.br)
    skip=set()
    for s in sites:
        head=b.at[s[1]]
        _,_,last,_=b.br[head]
        via,=b.pred[head]-{head};merge=b.br[last][1]
        bypass,=b.pred[merge]-{last}
        skip.update([last,via,bypass])
    remap=dict(zip(a.br,[k for k in b.br if k not in skip]))
    assert len(skip)==3*len(sites) and len(b.br)==len(a.br)+len(skip)
    changed=set();special=set()
    for site in sites:
        blocks,user,edges=prove(a,b,site,remap)
        assert not changed&blocks and edges<=skip
        changed.update(blocks);special.add(user)
    for k,line in a.br.items():
        if k in changed:continue
        q=remap[k]
        assert b.br[q]==[remap.get(x,x) for x in line] and a.body[k]==b.body[q],(k,q)
        for v in a.body[k]:
            if v not in special:assert [remap.get(x,x) for x in a.d[v]]==b.d[v],(k,v)
    assert a.header==b.header
    for k,t in a.d.items():
        if k[0]!='v':assert b.d[k]==t
    return len(a.br)-len(changed)
def audit(h,owner,mode,pick=None):
    k=names(h,mode,owner)[0].stem
    before=ne.tools(h)[0].with_suffix('.ssa') if owner else direct/(h+'.ssa')
    a=GraphSSA(code=before.read_text());b=GraphSSA(code=(art/(k+'.ssa')).read_text())
    original=list(candidates('ssa',a.code))
    chosen=[site for site in original if mode=='all' or (site[2]==2 and mode=='eq') or (site[2]==1 and mode=='uge')]
    if pick is not None:
        chosen=[site for site in original if int(site[0][1:]) in pick]
        assert len(chosen)==len(pick)
    got=re.findall(r'^transform (\d+) (\d+)$',(log/(k+'.log')).read_text(),re.M)
    assert got==[(s[0][1:],str(8-s[2])) for s in chosen]
    n=compare(a,b,chosen)
    return [k,len(original),len(chosen),len(b.br),n,sha(art/(k+'.ssa'))]
if __name__=='__main__':
    for mode in sys.argv[1:] or ['off','eq','uge','all']:
        for own in (False,True):print(*audit(focus,own,mode),flush=True)
