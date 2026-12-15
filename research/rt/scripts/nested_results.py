"""Recheck negative controls and summarize per-shader ratios for the compiler run."""
from nested_replay import *
from statistics import median
def check(all_files):
    keys=qualified()
    checks=records(ledger/'negative.csv')
    assert len(checks)==237 and {r['result'] for r in checks}=={'rejected'}
    had=records(ledger/'guard.csv')
    assert len(had)==457 and sum(r['result']=='ordinary' for r in had)==85
    assert [sum(r['result']=='conditional' for r in records(ledger/f'{v}.csv')) for v in ('empty','preheader','guard')]==[12,12,19]
    emitted=records(ledger/'emit.csv')
    assert len(emitted)==131 and Counter(int(z['inner']) for z in emitted)=={0:112,2:8,3:11}
    for n in (1,256):
        cpu=records(ledger/f'host-series-{n}.csv')
        assert len(cpu)==84
        for q in cpu:
            j={'lit-shift':12,'lit-plus':20,'shared':0}[q['label']]
            assert int(q['delta'])==(n*j if q['mode']=='naive' else 0)
            if q['mode']=='stock':assert all(q['diff'+i]=='0' for i in '123')
    tables={}
    for order in ('check','a','b'):
        table=records(ledger/f'series-{order}.csv')
        assert len(table)==84
        n=1 if order=='check' else 256
        for h in keys:
            for label in study:
                data=[q for q in table if q['hash']==h and q['case']==label]
                assert len(data)==4
                proof=admit_multi(h,label,n)[0]
                if all_files:
                    rr=submit('audit',h,label,n,order)
                    assert [[h,*map(str,r)] for r in rr]==[list(q.values()) for q in data]
                for v in data:
                    assert [v['err290'],v['err292'],v['overlaps']]==['0']*3
                    assert [v['sha290'],v['sha292']]==proof[-3:-1]
                    if order!='check':
                        assert v['samples']=='12' and 0<float(v['min'])<=float(v['med'])<=float(v['max'])
                        tables[order,h,label,v['kind']]=float(v['med'])
    print('checked 84+168 rows with 2016 timed intervals')
    with (ledger/'timings.csv').open('w') as f:
        w=csv.writer(f);w.writerow('case route order hashes baseline optimized saved lower_pct median_pct upper_pct wins'.split())
        for lab in study:
            for route in ['msc','direct']:
                for order in ['a','b']:
                    a=[tables[order,h,lab,route+'-stock'] for h in keys]
                    c=[tables[order,h,lab,route+'-guard'] for h in keys]
                    diff=[x-y for x,y in zip(a,c)]
                    pct=[100*d/x for d,x in zip(diff,a)]
                    nums=median(a),median(c),median(diff),min(pct),median(pct),max(pct)
                    data=[lab,route,order,len(a),*[round(r,3) for r in nums],sum(d>0 for d in diff)]
                    w.writerow(data);print(*data)
if __name__=='__main__':check('audit' in sys.argv)

