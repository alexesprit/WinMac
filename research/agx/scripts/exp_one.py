"""Independent perturbations reveal omitted and replicated site sets."""
from exp_score import *
from distance import offsets
def key(prefix):
    q,=[r for r in candidates() if r['hash'].startswith(prefix)]
    return q
def original(q):
    h=q['hash']
    for mode in ['runtime','offline']:
        p=rawdir/(mode+'.csv')
        if p.exists():
            for t in read(p):
                if h==t['hash']:
                    assert t['status']=='ok' and q['code']==t['control']
                    return mode
    raise ValueError(h)
def run_one(prefix,stage):
    q=key(prefix);h=q['hash'];mode=original(q)
    lib,s,b=reference(q)
    ops=[p for p in matcher.finditer(s) if p[2]!='rsqrt']
    assert 0<len(ops)<=16
    folder=files/h
    def call(name,t):return build(folder,q,lib,t,name,mode,stage)
    assert call('baseline',s)==b
    status,obs=classify(b,call('all',edits(s,ops,lambda _:True)))
    assert status=='ok'
    info=[];by=Counter()
    backward=[(src,dst) for src,dst in offsets(b) if dst<src]
    for j,p in enumerate(ops,1):
        t=edits(s,ops,lambda k:k==j)
        out=call('single'+str(j),t)
        status,diff=classify(b,out)
        if status=='ok' and not diff.items()<=obs.items():status='outside'
        if status=='ok':
            assert all(x==p[2] for x in diff.values())
            by.update(diff.keys())
        pcs=sorted(diff)
        depth=[sum(dst<=x<src for src,dst in backward) for x in pcs]
        ln=1+s[:p.start()].count('\n')
        info.append([h,j,p[1],ln,p[2],status,len(out)-len(b),len(pcs),' '.join(map(str,pcs)),' '.join(map(str,depth)),digest(out)])
    path=folder/'individual.csv'
    if stage=='audit':
        assert [list(t.values()) for t in read(path)]==[list(map(str,row)) for row in info]
    else:
        with path.open('w') as f:
            w=csv.writer(f);w.writerow('hash id name line op outcome bytes_delta sites pcs backward_spans altered'.split());w.writerows(info)
    print(h,len(ops),len(obs),len(by),max(by.values(),default=0),[(r[2],r[5],r[8]) for r in info if r[7]!=1],flush=True)
if __name__=='__main__':
    version()
    for p in sys.argv[2:]:run_one(p,sys.argv[1])

