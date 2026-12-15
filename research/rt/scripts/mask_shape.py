"""Characterize candidate subgraphs before choosing any rewrites."""
from traversal import *
def accepted():
    groups=defaultdict(list)
    for x in csv.DictReader((r/'traversal.csv').open()):
        if x['ir']=='air' and x['kind']=='broadcast' and x['direct_gate']=='1' and x['extra_collectives']==x['samples']=='0':
            groups[x['hash']].append(x)
    return groups
def branch(g,b):
    term=g.s[g.lines[b][-1]]
    return names.findall(term) if term.startswith('br ') else []
def outputs(g,blocks):
    return {x for b in blocks for x in g.lines[b] if any(g.block[u] not in blocks for u in g.users[x])}
def gather(g,x):
    phi=x['state'];red=x['reduce'];pre=g.block[red];header=g.block[phi]
    blocks=g.loops(phi,red)
    latch,=g.pred[header]&blocks
    join=latch if header in g.pred[latch] else next(iter(g.pred[latch]))
    outside=next(v for v in branch(g,pre)[1:] if v!=header)
    core=blocks-{latch,join,header}
    ops=[g.s[t] for b in core for t in g.lines[b]]
    calls=Counter(re.search('@([.a-z0-9_]+)',op)[1] for op in ops if 'call ' in op)
    loads=Counter(v.split(',')[0].split()[1] for v in ops if 'load ' in v)
    escapes=outputs(g,blocks)
    returns=[g.s[t].split()[0] for t in escapes]
    inst=Counter(v.split()[0] for v in ops if v.split()[0] not in ['load','call'])
    return [x['hash'],red,len(blocks),len(g.lines[header]),len(g.lines[join]),len(g.lines[latch]),len(g.pred[outside]),len(escapes),
        '+'.join(sorted(set(returns))),' '.join(sorted(calls)),' '.join(sorted(loads)),' '.join(sorted(inst))]
def inspect():
    with (r/'mask-shapes.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('hash reduce blocks head join latch exits escapes out calls loads inst'.split())
        for h,items in accepted().items():
            g=Graph(file(h,'-typed.original.ll').read_text(),True)
            for x in items:w.writerow(gather(g,x))
if __name__=='__main__':inspect()
