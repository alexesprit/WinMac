"""Perturb the live graph text without submitting malformed modules to compilers."""
from ssa_plugin import *
from collections import Counter
def corrupt(g,k):
    shape=certify(g,k)
    h=shape['header'];bc=shape['broadcast'];own=shape['source'];state=shape['remaining']
    b=g.at[k];pre=g.br[b];skip=g.br[h][3]
    join=g.br[skip][1];latch,=g.pred[h]-{pre[3]}
    cap=g.body[latch][-2 if latch==join else -1]
    def line(key):return ' '.join([key,*g.d[key]])
    def swap(key,index,value):
        x=line(key).split();x[index]=value
        return line(key),' '.join(x)
    one=next(t for t in g.d if const(g,t,'i32',1))
    zero=next(t for t in g.d if const(g,t,'i32',0))
    false=next(t for t in g.d if const(g,t,'i1',0))
    yield 'group',g.header,g.header.replace('compute 32','compute 16')
    yield 'reduce',*swap(k,3,'dx.op.waveReadLaneAt.i32')
    yield 'dead partner',*swap(shape['duplicate'],3,'dx.op.waveReadLaneAt.i32')
    yield 'masked',*swap(g.d[k][4],3,false)
    yield 'entry',*swap(pre[1],3,'33')
    yield 'read from source',*swap(bc,5,own)
    yield 'other call',*swap(bc,3,'dx.op.waveReadLaneAt.i32')
    yield 'bit width',*swap(g.body[h][-5],5,one)
    yield 'shift',*swap(shape['bit'],3,'LShr')
    yield 'membership',*swap(g.body[h][-2],-1,state)
    yield 'skip nonowners reversed',*swap(shape['guard'],3,'32')
    yield 'clear',*swap(shape['clear'],3,'Or')
    yield 'last',*swap(shape['last'],3,'33')
    yield 'cap',*swap(cap,-1,one)
    carry=g.body[join][0];p=g.d[carry]
    idx=next(i for i in range(3,len(p),2) if p[i]==skip)
    yield 'bypass writes constant',*swap(carry,idx,zero)
    first=g.body[shape['exit']][0]
    yield 'escape',*swap(first,3,state)
    new='v'+str(1+max(int(z[1:]) for z in g.d if z.startswith('v')))
    for what,key in [('iteration',g.body[h][0]),('remaining',state),('first',bc),('empty',shape['guard'])]:
        where=g.body[shape['exit']][0]
        ty=g.d[key][0]
        yield 'extra user of '+what,line(where),line(where)+'\n'+f'{new} {ty} bin Or {key} {key}'
    start=g.br[h][2]
    # A live region includes both nested cycles and calls.
    visited,_,_=inspect_core(g,start,join,h)
    cycle=next((z for z in sorted(visited) if z in g.edges(z)),None)
    if cycle:
        bound=g.br[cycle][1]
        yield 'nested loop polarity',*swap(bound,3,'And' if g.d[bound][2]=='Or' else 'Or')
    read=next(x for z in sorted(visited) for x in g.body[z] if 'dx.op.rawBufferLoad.f32' in g.d[x])
    for call in ['dx.op.bufferStore.i32','dx.op.waveReadLaneFirst.i32','dx.op.barrier','dx.op.atomicBinOp.i32','dx.op.sample.f32']:
        yield call,*swap(read,3,call)
    yield 'root alias',*swap(read,5,own)
def check():
    panel=list(csv.DictReader((out/'guards.csv').open()))
    entries=[x for x in panel if x['result']=='eligible']
    expected=Counter((q['hash'],q['loads'],q['roots']) for q in entries)
    other=Counter((q['hash'],q['loads'],q['roots']) for q in csv.DictReader((root/'rt/raw/mask-effects.csv').open()))
    assert expected==other
    seen=set();n=0
    with (out/'negative.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('hash site condition result'.split())
        for e in entries:
            if len(seen)==3:break
            h=e['hash'];k=e['site'];g=GraphSSA(h)
            skip=g.br[e['header']][3];join=g.br[skip][1]
            m='combined' if join in g.pred[e['header']] else ('single' if len(expected) and sum(q['hash']==h for q in entries)==1 else 'multi')
            if m in seen:continue
            seen.add(m)
            baseline=select(g.code)
            assert baseline==list(plans(g)) and any(a[1]==int(k[1:]) for a in baseline)
            for reason,old,new in corrupt(g,k):
                old+='\n';new+='\n'
                assert old!=new and g.code.count(old)==1,(k,reason,old,new)
                changed=select(g.code.replace(old,new))
                assert not any(a[1]==int(k[1:]) for a in changed),reason
                assert set(changed)<=set(baseline)
                w.writerow([h,k,reason,'rejected']);n+=1
    print(n,sorted(seen))
    assert len(seen)==3
if __name__=='__main__':check()
