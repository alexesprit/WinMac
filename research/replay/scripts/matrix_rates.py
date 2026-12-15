"""Shape weights mean a serial equivalent over these counts, not seconds in game."""
from matrix_device import *
def stats(task,label):
    freq,_=workload(task)
    dest=raw/label
    times=defaultdict(dict)
    for row in rows(dest/'measure.csv'):
        t=int(row['trial'])
        if t<0:continue
        key=tuple(int(row[k])for k in 'shader m k n slice'.split())
        assert key in freq and row['mode']=='0'and int(row['reps'])==16
        samples=times[key,row['kernel']]
        assert t not in samples
        samples[t]=float(row['us'])
    keys=json.loads((dest/'manifest.json').read_text())['variants']
    N=len(keys)
    assert len(times)==len(freq)*N and all(sorted(s)==list(range(N))for s in times.values())
    wrong={(int(v['h']),int(v['m']),int(v['k']),int(v['n']),int(v['slice']),v['variant']):int(v['changed'])for v in rows(dest/'differences.csv')}
    table=[];summary=[]
    for q,num in sorted(freq.items()):
        for name in keys:
            v,ref=[times[q,x]for x in (name,'fp16')]
            ratios=[v[t]/ref[t]for t in range(N)]
            table.append([*q,num,name,median(v.values()),median(ratios),sum(r<1 for r in ratios),wrong[(*q,name)]])
    save(dest/'rates.csv','h m k n s calls variant us ratio wins different',table,task)
    for h in [0,1,2,'all']:
        items=[q for q in freq if h=='all'or q[0]==h]
        total=lambda v:math.fsum(freq[q]*median(times[q,v].values())for q in items)/1000
        base=total('fp16')
        line=[]
        for name in keys:
            t=total(name);wins=sum(r[8]<1 for r in table if r[6]==name and tuple(r[:5])in items)
            bad=sum(wrong[(*q,name)]for q in items)
            summary.append([h,name,len(items),wins,bad,t,100*(t/base-1)])
            line.append(f'{name} {t:.2f}({wins})')
        print(h,*line)
    save(dest/'weights.csv','h variant sizes wins different ms delta',summary,task)
    for r in table:
        if r[:4]==[0,200,128,128]:print('largest',r[6],round(r[7],2),r[-1])
if __name__=='__main__':
    task,label=sys.argv[1:];locations(task);stats(task,label)
