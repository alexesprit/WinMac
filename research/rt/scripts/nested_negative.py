"""Perturb original live graph strings only. No malformed graph is compiled."""
from nested_guard import *
import ssa_negative
def twists(g,k):
    z,ind,pairs,_,_=proof(g,k)
    _,core,_=context(g,k)
    env=dict(vars(ssa_negative),certify=lambda *_:z,inspect_core=lambda *_:(core,0,None))
    yield from FunctionType(ssa_negative.corrupt.__code__,env)(g,k)
    def swap(v,j,val):
        old=[v,*g.d[v]];new=old.copy();new[j]=val
        return ' '.join(old),' '.join(new)
    one=next(v for v in g.d if const(g,v,'i32',1))
    own=z['source']
    for i,(v,a) in enumerate(pairs):
        yield f'lane mask {i}',*swap(v,-1,own)
        yield f'counter escape {i}',*swap(v,-1,g.body[z['header']][0])
        yield f'other wave {i}',*swap(v,3,'dx.op.waveReadLaneAt.i32')
        yield f'opcode {i}',*swap(v,4,one)
    yield 'dependent first',*swap(pairs[-1][0],-1,pairs[0][0])
    pre=g.br[g.at[k]][3]
    step=g.phi(ind)[z['exit']]
    yield 'word stride',*swap(step,-1,g.d[step][3])
    yield 'word seed',*swap(ind,3,one)
    c=g.br[z['exit']][1]
    yield 'word latch',*swap(c,3,'Xor')
    for v in g.d[c][3:]:yield 'limit '+v,*swap(v,-1,one)
    for b in sorted(core|{pre}):
        for u in g.body[b]:
            if ind in g.d[u][2:]:
                yield 'lane record '+u,*swap(u,g.d[u].index(ind)+1,own)
    arg=pairs[0][1];q=g.d[arg]
    assert q[1:3]==['cast','Bitcast']
    yield 'external float',*swap(arg,-1,'v99999999')
    yield 'unknown cast',*swap(arg,3,'SExt')
    yield 'input with no roots',*swap(arg,-1,next(v for v in g.d if g.d[v]==['float','float','0']))
def targets():
    keys={};shapes=set()
    for r in csv.DictReader((ledger/'guard.csv').open()):
        if r['result']!='conditional':continue
        h=r['program'];k=r['site'];g=GraphSSA(h)
        z,ind,pairs,*_=proof(g,k)
        lab=(len(pairs),bool(g.body[g.br[g.at[k]][3]]),g.d[g.br[z['exit']][1]][2])
        if lab not in shapes:keys[h]=k
        shapes.add(lab)
    return keys
def check():
    panel=targets();n=0
    with (ledger/'negative.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('hash site mutation result'.split())
        for h,k in panel.items():
            g=GraphSSA(h);assert len(select(g.code))==1
            for label,x,y in twists(g,k):
                old=x+'\n';new=y+'\n'
                assert old!=new and g.code.count(old)==1,(label,old,new)
                assert not select(g.code.replace(old,new)),(h,label,x,y)
                w.writerow([h,k,label,'rejected']);n+=1
            print(n,h,k,flush=True)
if __name__=='__main__':check()

