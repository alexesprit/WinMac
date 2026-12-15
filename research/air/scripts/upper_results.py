"""Measure within each four-encoder rotation. Equal weight to each pair of identities."""
from upper_time import *
from statistics import median
from math import log,exp
sizes=[32,64,96,124,128,144,192,224,248,256,320,416,512]
groups=['vol','plain','free']
def structure(mode):
    out_rows=[]
    for c in sizes:
        hashes=set()
        for g in groups:
            tab=rows(raw/f'{g}-{c}-device.csv')
            assert len(tab)==len(variants(g))
            assert {r['variant'] for r in tab}==set(variants(g))
            libs={q['variant']:q for q in tab}
            native={k:v['native'] for k,v in libs.items()}
            assert len({q['f14'] for q in tab})==1
            assert native['stock']==native['repack']==native['split']
            if g=='vol':assert native['stock']==sha(base(c).with_suffix('.bin'))
            else:
                assert native['stock']==native['pair']==native['late']
                assert native['cast']==native['lastcast']==native['load16']!=native['stock']
                assert libs['stock']['f14']=='0' and int(libs['stock']['f0'])>int(libs['cast']['f0'])
            hashes.update(q[k] for q in tab for k in ('first','result'))
            out_rows.append([g,c,len(tab),len(set(native.values())),libs['stock']['f14'],
                             *[libs[v][k] for k in ('f0','bytes','native') for v in ('stock','cast')]])
        assert len(hashes)==1
    save(raw/'structure.csv','group count runs mains frame f0_shift f0_cast bytes_shift bytes_cast shift cast',out_rows,mode)
def compute(c,g,N,rev):
    names=members(c,g)[::(-1 if rev else 1)]
    file=raw/f'{g}-{c}-{N}-{rev}.csv'
    obs=rows(file)
    assert len(obs)==48 and all(int(q['begin'])>=int(prev['end']) for prev,q in zip(obs,obs[1:]))
    data=[]
    for i in range(1,12):
        sample=obs[4*i:4*i+4]
        vals={names[int(q['index'])]:float(q['us']) for q in sample}
        assert len(vals)==4 and min(vals.values())>0
        a,b,s,t=[log(vals[k]) for k in members(c,g)]
        data.append([(b+t-a-s)*.5,s-a,t-b,b-a,t-s])
    combine=lambda X:round(100*(exp(median(X))-1),3)
    return [N,c,g,rev,*[combine(list(x)) for x in zip(*data)],sum(z[0]<0 for z in data),sha(file)]
def result(mode):
    structure(mode)
    metrics=[]
    for N in (512,2048,1536):
        for c in ([320] if N==512 else sizes):
            for g in (groups[1:] if N==1536 else groups):
                expected=rows(raw/f'{g}-{c}-{N}-times.csv')
                assert len(expected)==8 and all(q['overlaps']=='0' for q in expected)
                for rev in (0,1):
                    metrics.append(compute(c,g,N,rev))
    save(raw/'effects.csv','groups words panel reverse pooled shift_control cast_control early late wins samples',metrics,mode)
    summary=[]
    for N in (2048,1536):
        for large in (False,True):
            for panel in ('vol','plain','free','immutable'):
                z=[q for q in metrics if N==q[0] and (q[1]>=224)==large and
                   (q[2]!='vol' if panel=='immutable' else panel==q[2])]
                if not z:continue
                d=[N,'224+' if large else '32-192',panel,len(z),sum(q[4]<0 for q in z),
                   *[round(median(q[k] for q in z),3) for k in (4,7,8)],
                   *[round(median(abs(q[k]) for q in z),3) for k in (5,6)]]
                print(*d)
                summary.append(d)
    save(raw/'effects-grouped.csv','groups words panel trials wins pooled early late median_abs_shift median_abs_cast',summary,mode)
if __name__=='__main__':result(sys.argv[1])
