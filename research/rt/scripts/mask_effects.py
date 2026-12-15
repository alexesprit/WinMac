"""Expose the runtime assumptions left after the structural traversal test."""
from mask_guard import *
def dependencies(g,x):
    phi=x['state'];head=g.block[phi];pre=g.block[x['reduce']]
    region=g.loops(phi,x['reduce']);exit=branch(g,pre)[1]
    succ=defaultdict(set)
    for node,parents in g.pred.items():
        for p in parents:succ[p].add(node)
    reachable={exit};todo=[exit]
    while todo:
        k=todo.pop()
        for v in succ[k]-reachable:reachable.add(v);todo.append(v)
    ptrs=Counter()
    for b in region:
        for k in g.lines[b]:
            rhs=g.s[k]
            if rhs.startswith('load '):ptrs[audit_load(g,rhs,region)]+=1
    external=[g.s[k] for b in reachable-region for k in g.lines[b]]
    ops=Counter(m[1] for s in external if (m:=re.search(r'@air\.((?:simd_|quad_|write_|sample_|atomic_|wg\.)[\w.]+)',s)))
    count=lambda pred:sum(v for k,v in ops.items() if k.startswith(pred))
    first=g.s[x['own']].split()[0]
    return [x['hash'],x['reduce'],first,len(region),sum(ptrs.values()),len(ptrs),
            sum(g.block[p]=='entry' for p in ptrs),int(head in reachable),
            count('simd_'),count('quad_'),count('write_'),count('sample_'),count(('wg.','atomic_')),
            sum(s.startswith(('store ','atomicrmw ','cmpxchg ')) for s in external)]
if __name__=='__main__':
    with (r/'mask-effects.csv').open('w',buffering=1) as f:
        w=csv.writer(f)
        w.writerow('hash site origin blocks loads roots entry_roots can_reenter other_simd quad texture_writes samples sync memory_writes'.split())
        for h,xs in accepted().items():
            g=Graph(file(h,'-typed.original.ll').read_text(),True)
            for x in xs:w.writerow(dependencies(g,x))
