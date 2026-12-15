"""Reachable participation hazards after structural loop exits, using unedited CFGs."""
from ssa_guard import *
def effects(g,b):
    for k in g.body[b]:
        q=g.d[k]
        if q[1]!='call':continue
        name=q[2].split('.')[2]
        if name.startswith(('wave','quad','barrier','deriv','interlocked','atomic')) or name in ('sample','sampleBias','sampleCmp','textureGather','textureGatherCmp'):
            yield k,name
def future(g,b):
    seen=set();queue=deque([(b,0)]);events=[]
    while queue:
        k,n=queue.popleft()
        if k in seen:continue
        seen.add(k)
        events.extend((n,k,v,x) for v,x in effects(g,k))
        queue.extend((t,n+1) for t in g.edges(k))
    return seen,events
def run():
    candidates=defaultdict(list)
    for r in csv.DictReader((out/'guards.csv').open()):
        if r['result']=='eligible':candidates[r['hash']].append(r)
    with (out/'future.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('hash header exit reachable cycles distance block first name effects'.split())
        for h,rows in candidates.items():
            g=GraphSSA(h)
            for r in rows:
                seen,events=future(g,r['exit'])
                w.writerow([h,r['header'],r['exit'],len(seen),r['header'] in seen,
                    *(events[0] if events else ('','','','none')),json.dumps(dict(Counter(x[-1] for x in events)))])
def check():
    rows=list(csv.DictReader((out/'future.csv').open()))
    print('total',len(rows),'cycles',Counter(z['cycles'] for z in rows),'nearest',Counter(z['name'] for z in rows))
    print('reachable',Counter(k for z in rows for k in json.loads(z['effects'])))
    print(rows[0])
    assert len(rows)==sum(z['result']=='eligible' for z in csv.DictReader((out/'guards.csv').open()))
if __name__=='__main__':
    if sys.argv[1]=='run':run()
    check()
