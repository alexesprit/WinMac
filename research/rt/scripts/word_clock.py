"""Check encoder, sampleTimestamp, mach_absolute_time and whole-CB clocks separately."""
from word_forecast import *
def verify():
    table=records(store/'predictions.csv')
    by=defaultdict(list)
    with (store/'clocks.csv').open('w') as f:
        w=csv.writer(f);w.writerow('case order sample_us cpu_us mach_us command_us interval_us computed_us stock_min stock_med stock_max'.split())
        for q in table:
            key=q['case']
            for order in ['a','b','third']:
                d=store/(f'series-9a6e-{key}-256-{order}' if order!='third' else f'third-{key}')
                lines=(d/'device.log').read_text().splitlines()
                sync,=[t.split() for t in lines if t.startswith('sync ')]
                c0,c1,g0,g1,m0,m1,a,b=map(int,sync[1:9])
                cmd,scale=[float(x.split('=')[1]) for x in sync[9:]]
                gpu=(g1-g0)*scale;cpu=(c1-c0)*1e-3;mach=(m1-m0)*a/b*1e-3
                assert .98<gpu/mach<1.02 and .98<cpu/mach<1.02
                meta=json.loads((d/'run.json').read_text())
                t=records(d/'device.csv');assert len(t)==48
                total=0;prev=g0;v=[];med=defaultdict(list)
                for i,r in enumerate(t):
                    x,y=map(int,[r['begin'],r['end']])
                    assert prev<=x<y<=g1
                    prev=y;us=float(r['us']);total+=8*us
                    assert abs((y-x)*scale/8-us)<1e-5
                    name=meta['libs'][int(r['index'])]
                    med[name].append(us)
                    if name=='msc-stock':v.append(us)
                span=(int(t[-1]['end'])-int(t[0]['begin']))*scale
                assert total<=span+1e-3 and span<=cmd*1.01<=gpu*1.03 and len(v)==12
                for r in ('msc','direct'):
                    delta=median(med[r+'-stock'])-median(med[r+'-guard'])
                    by[order].append(abs(float(q['wave_prediction'])-delta))
                w.writerow([key,order,*[round(x,3) for x in [gpu,cpu,mach,cmd,span,total,min(v),median(v),max(v)]]])
    for name,nums in by.items():print(name,'mean absolute error across each route',round(mean(nums),3))
if __name__=='__main__':verify()

