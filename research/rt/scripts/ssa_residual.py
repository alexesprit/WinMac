"""Follow actual serialized live graphs after every eligible site changes."""
from ssa_tail import *
def residual():
    candidates=defaultdict(list)
    for r in csv.DictReader((out/'guards.csv').open()):
        if r['result']=='eligible':candidates[r['hash']].append(r)
    with (out/'remaining.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('hash header exit reachable distance block first name effects'.split())
        for h,rows in candidates.items():
            g=GraphSSA(code=(dest/f'{h}-local.ssa').read_text())
            for r in rows:
                assert r['duplicate'] not in g.at and g.d[r['union']][1:3]==['bin','Or'] and g.at[r['broadcast']]==r['header']
                seen,events=future(g,r['exit'])
                assert not any(k in {z['union'],z['duplicate'],z['broadcast']} for _,_,k,_ in events for z in rows)
                w.writerow([h,r['header'],r['exit'],len(seen),*(events[0] if events else ('','','','none')),json.dumps(dict(Counter(x[-1] for x in events)))])
def check():
    rows=list(csv.DictReader((out/'remaining.csv').open()))
    print('nearest',Counter(z['name'] for z in rows))
    print('reachable',Counter(k for z in rows for k in json.loads(z['effects'])))
    print('sets',Counter(tuple(sorted(json.loads(z['effects']))) for z in rows).most_common(4))
    print(rows[0])
    assert len(rows)==sum(z['result']=='eligible' for z in csv.DictReader((out/'guards.csv').open()))
if __name__=='__main__':
    if sys.argv[1]=='run':residual()
    check()
