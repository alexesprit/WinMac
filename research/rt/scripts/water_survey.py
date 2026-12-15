"""Find the texture dimension calls and their retry, if any, from live SSA."""
from ssa_guard import *
import water_build as bind
def locations(h):
    g=GraphSSA(h)
    for k,q in g.d.items():
        if q[1:3]!=['call','dx.op.getDimensions']:continue
        where=g.at[k];ref=q[4];src,slot,kind,prop,addr=g.ann[ref]
        # Walk only the descriptor computation. Stop at wave and loop boundaries.
        pending=[addr];seen=set();first=[];opset=set()
        while pending:
            v=pending.pop()
            if not v or v in seen or v.startswith('c'):continue
            seen.add(v)
            t=g.d[v]
            if t[1]=='call':
                if t[2]=='dx.op.waveReadLaneFirst.i32':first.append(v)
                continue
            if t[1]=='phi':continue
            if g.at[v]!=where:continue
            opset.add(t[1]);pending.extend(x for x in t[2:] if x.startswith('v') and x[1:].isdigit())
        fields=sorted(u[3] for n in g.use[k] if (u:=g.d[n])[1]=='extract')
        loop=where in g.edges(where)
        ids=[x for x in first if g.at[x]==where]
        label='single' if loop and len(ids)==1 else 'outside' if len(first)>0 else 'none'
        own=ids[0] if len(ids)==1 else ''
        yield [h,where,k,kind,prop,src,len(g.body[where]),loop,label,own,g.d[own][-1] if own else '',''.join(fields),len(fields)==len(g.use[k])]
def census():
    with (bind.l/'shapes.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('hash block result kind prop origin body retry form first selector fields extracts_only'.split())
        for h in rows:w.writerows(locations(h))
def check():
    data=list(csv.DictReader((bind.l/'shapes.csv').open()))
    print('total',len(data),'shapes',Counter((x['form'],x['kind']) for x in data))
    retry=[x for x in data if x['form']=='single']
    grouped=defaultdict(list)
    for x in retry:grouped[x['hash'],x['selector']].append(x)
    print('single',len(retry),'programs',len({z['hash'] for z in retry}),Counter(tuple(q['fields'] for q in r) for r in grouped.values()))
    print('bodies',Counter(z['body'] for z in retry))
if __name__=='__main__':
    if sys.argv[1]=='run':census()
    check()
