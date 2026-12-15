"""Localize paired object differences. Do not treat opaque fields as counters."""
from fc_versions import *
def compare(task,ids):
    data=[]
    for h in mx.subset(ids):
        for diag in [0,1]:
            p=filename(h,'msc',diag)
            for b in keys4:
                a=pg.sections(case(p,b));z=pg.sections(case(variant(p),b))
                assert {k for k in a if a[k]!=z[k]}=={'obj','__GPU_STATS_MD'}
                u=a['__GPU_STATS_MD'];v=z['__GPU_STATS_MD']
                assert a['obj'].count(u)==1 and a['obj'].replace(u,v)==z['obj']
                at=[j for j,(x,y)in enumerate(zip(u,v,strict=True))if x!=y]
                base=a['obj'].index(u)
                data.append([h,diag,b,len(u),base,len(at),json.dumps(at),hashlib.sha256(u).hexdigest(),hashlib.sha256(v).hexdigest()])
    print(len(data),'stats-only object changes',sorted(set(row[3]for row in data)),
          sorted({i for r in data for i in json.loads(r[6])}))
    save(raw/'stats.csv','hash trace key bytes offset changes positions old new',data,task)
if __name__=='__main__':
    task,*ids=sys.argv[1:]
    assert task in ('audit','run')
    compare(task,ids)
