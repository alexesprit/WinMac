"""Independent comparison of all saved answers and timing schedules."""
from shapes import *
from collections import defaultdict
from statistics import median
def nan(x):return (x&32767)>31744
def audit(label):
    d=raw/label
    info=json.loads((d/'manifest.json').read_text())
    for name,value in info['libs'].items():assert sha(work/name)==value,name
    for name,value in json.loads((d/'archive-hashes.json').read_text()).items():
        assert sha(work/(name+'.archive.bin'))==value,name
    plan=[line.split() for line in (d/'plan.txt').read_text().splitlines()]
    assert len(plan)==info['rows']
    rows=list(csv.DictReader((d/'measure.csv').open()))
    active=[q for q in plan if q[-2]!='-2']
    assert len(rows)==len(active)
    host={};stock={};sizes=Counter()
    summary=defaultdict(dict)
    with (d/'outputs.bin').open('rb') as f:
        for q,r in zip(active,rows):
            assert q[1]==r['kernel'] and info['variants'][int(q[0])]==q[1]
            h,m,k,n,s,mode,trial,reps=map(int,q[2:])
            assert list(map(int,q[2:]))==[int(r[j]) for j in 'shader m k n slice mode trial reps'.split()]
            assert r['guard']=='0' and r['batch']=='1'
            name=q[1];dims=h,m,k,n,s
            if trial>=0:
                assert float(r['us'])>0 and trial not in summary[dims,name]
                summary[dims,name][trial]=float(r['us'])
                continue
            key=(*dims,mode,reps)
            got=f.read(m*n*2);expect=f.read(m*n*2)
            assert len(got)==len(expect)==m*n*2
            if name=='current':
                host[key]=expect;stock[key]=got
            assert host[key]==expect
            assert stock[key]==got and r['vs_capture']=='0',(label,key,name,r)
            sizes['buffers']+=1;sizes['halves']+=m*n
            if got!=expect:
                mismatch=[(x,y) for x,y in zip(memoryview(got).cast('H'),memoryview(expect).cast('H')) if x!=y]
                assert len(mismatch)==int(r['diff'])
                assert all(nan(x) and nan(y) for x,y in mismatch),(label,key,name,mismatch[:2])
                sizes['cpu_nan_bits']+=len(mismatch)
            else:assert r['diff']=='0'
        assert not f.read(1)
    print(label,dict(sizes))
    with (d/'checked.json').open('w') as f:
        json.dump(dict(**sizes,sha256=sha(d/'outputs.bin'),stock_errors=0,guard_errors=0),f,indent=2)
    if summary:report(d,summary,info)
def report(d,summary,info):
    freq={tuple(map(int,list(r.values())[:-1])):int(r['count']) for r in csv.DictReader((raw/'counts.csv').open())}
    keys=sorted(set(q for q,v in summary));vs=info['variants']
    assert all(set(row)==set(range(info['trials'])) for row in summary.values())
    totals=defaultdict(Counter);weight=Counter()
    with (d/'medians.csv').open('w') as f:
        log=csv.writer(f);log.writerow(['h','m','k','n','slice','count',*vs])
        for q in keys:
            trials=[summary[q,v] for v in vs]
            medians=[median(t.values()) for t in trials]
            count=freq.get(q,0)
            log.writerow([*q,count,*medians])
            for h in [str(q[0]),'all']:
                for v,u in zip(vs,medians):totals[h][v]+=count*u
                weight[h]+=count
    print('weighted sums of medians on measured shapes only',vs)
    with (d/'weighted.csv').open('w') as f:
        log=csv.writer(f);log.writerow(['id','count',*vs])
        for h,t in sorted(totals.items()):
            row=[h,weight[h],*[round(t[v]/1000,3) for v in vs]]
            log.writerow(row);print(*row)
if __name__=='__main__':
    for label in sys.argv[1:]:audit(label)
