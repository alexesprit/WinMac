"""Progressive host-only tests of the unvisited coefficient region."""
import prefix_transfer as tr
from prefix_observe import *
from ssa_masks import GraphSSA
from collections import deque
mid=dest/'middle';mid.mkdir(exist_ok=True)
a_hash=next(h for h in hashes() if h.startswith('ad87'))
def boundary(g,seen,k):
    q=deque([('b'+str(k),0)]);past=set();border=[]
    while q:
        b,n=q.popleft()
        if b in past:continue
        past.add(b)
        if seen[int(b[1:])]:
            assert g.br[b][0]=='cond'
            border.append([n,b,seen[int(b[1:])],g.br[b][1]])
        else:
            for p in sorted(g.pred[b]):q.append((p,n+1))
    return border
def targets(h):return [k for k in sites(h) if 700<k<900]
def census(mode):
    out=[]
    for h in hashes():
        if not targets(h):continue
        g=GraphSSA(h)
        d=split('audit',h,'lit-uneven',1,'stock');seen=visits(d)
        for k in targets(h):
            assert not seen[k]
            v=boundary(g,seen,k)
            out.append([h,k,json.dumps(v)])
    print('middle',len(out),'programs',len({q[0] for q in out}))
    summary(mode,'middle/census','hash block predecessors',out)
def config(h,case):
    cfg,*rest=tr.scenario(h,'lit-uneven')
    probes={'different':[(0,73,26,1<<16,1)],'class':[(0,18,13,8190,1)],
            'inside':[(0,18,13,8189,1),(0,73,26,1<<16,1)]}
    if case in probes:return config(h,'sentinel')[0]+probes[case],*rest
    if case in ('visibility','visibility0','visibility1'):
        cfg=config(h,'mask')[0]
        cfg.extend([(0,73,26,1<<16,1),(0,16,0,1<<7,1),(0,73,24,255<<24,1)])
        if case=='visibility0':cfg.append(fixtures.buf(73,172,0.))
        if case=='visibility1':cfg.append(fixtures.buf(73,204,0.))
        return cfg,*rest
    table={'positive':[fixtures.buf(65,1788,1.)]}
    if case in ('mask','lower','layer','sentinel','bit15','triple'):
        assert h==a_hash
        coords=tr.table(mid/'ad87-positive-view.csv')
        positions={int(q['pos']) for q in coords if not int(q['word'])}
        assert len(positions)==4
        bits={'bit15':1<<15,'triple':7<<13}.get(case,1<<8)
        table[case]=([] if case=='lower' else table['positive'])+[(1,89,i,bits,1) for i in sorted(positions)]
        if case=='layer':table[case].append((0,16,1,119,1))
        if case in ('sentinel','bit15','triple'):
            table[case].extend((0,73,i*128+4,0x78000000|(511<<9),1)
                               for i in range(24) if bits>>(i+8)&1)
    return cfg+table[case],*rest
def folder(h,case,n,version):return mid/f'{h[:4]}-{case}-{n}-{version}'
def explore(mode,h,case,n=1,version='stock'):
    env=dict(vars(tr),scenario=config,location=folder)
    return FunctionType(tr.source.__code__,env)(mode,h,case,n,version,View)
def inspect(mode,h,case):
    d,status=explore(mode,h,case)
    print(h,case,'status',status)
    if status:
        print((d/'cpu.log').read_text().splitlines()[-2:]);return
    g=GraphSSA(h);observed=visits(d)
    for k in targets(h):
        print(k,observed[k],boundary(g,observed,k))
    print(sha(d/'ref-292.bin')[:14])
if __name__=='__main__':
    for key in sys.argv[2:]:
        if key=='census':census(sys.argv[1])
        else:inspect(sys.argv[1],a_hash,key)
