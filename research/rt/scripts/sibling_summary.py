"""Differences within a hash and a rotating panel. Summaries never weight by a scene."""
from sibling_device import *
from statistics import median
settings=('u32','early-u32','shared32')
def panel(kind,side,verify=False):
    ds=records(logs/f'device-all-{kind}-256-{side}.csv')
    assert len(ds)==176
    result=[]
    for h in targets():
        actual=lookup(h,ds)
        groups={v['kind']:v for v in actual}
        assert len(actual)==len(groups)==8 and set(groups)==set(library_pool(h))
        which=cohort(h)+kind
        if verify:
            checkrows=submit('audit',h,which,256,side)
            assert [list(map(str,row)) for row in checkrows]==[[z[k] for k in typed_device.fields] for z in actual]
        for row in actual:
            assert row['err290']==row['err292']==row['overlaps']=='0'
            assert row['samples']=='6' and row['groups']=='256' and row['case']==which
        assert len({z['sha290'] for z in actual})==len({z['sha292'] for z in actual})==1
        n=len(info[h][0]);site=n-1-int(kind=='early-u32')
        loads=int(info[h][0][site]['loads']) if site>=0 else 0
        status='bypass' if not loads else {'u32':'late','shared32':'shared','early-u32':'early'}[kind]
        for backend in ('msc','direct'):
            a,w,m,c=[float(groups[backend+'-'+q]['med']) for q in ('stock','width','local','both')]
            result.append([h,status,side,backend,n,loads,*[round(z,5) for z in [a,w,m,c,a-w,a-m,w-c,m-c,100*(1-c/a),a-w-m+c]]])
    return result
def summarize(rows,label):
    with (logs/(label+'-effects.csv')).open('w') as fp:
        w=csv.writer(fp);w.writerow('hash profile order route sites reads stock width local combined width_us local_us local_after_width width_after_local combined_pct interaction'.split())
        w.writerows(rows)
    with (logs/(label+'-summary.csv')).open('w') as fp:
        w=csv.writer(fp);w.writerow('profile route order programs stock width_us local_us local_after_width width_after_local combined_pct min_pct max_pct width_wins local_wins combined_wins'.split())
        for status,route,side in sorted(set((z[1],z[3],z[2]) for z in rows)):
            panel=[z for z in rows if (status,route,side)==(z[1],z[3],z[2])]
            values=lambda j:[z[j] for z in panel]
            cells=[status,route,side,len(panel),*[round(median(values(i)),3) for i in [6,10,11,12,13,14]],round(min(values(14)),2),round(max(values(14)),2),*[sum(v>0 for v in values(i)) for i in [10,11,14]]]
            w.writerow(cells);print(*cells,flush=True)
def integrity():
    # The same archived main and guards must survive every rerun, including reversal.
    known={}
    for kind in settings:
        for side in ['a','b']:
            for z in records(logs/f'device-all-{kind}-256-{side}.csv'):
                key=z['hash'],z['kind']
                assert known.setdefault(key,z['native'])==z['native']
    assert len(known)==176
    controls=Counter()
    for h in targets():
        d,e=[logs/tag(h,cohort(h)+k,256,'a') for k in ['u32','shared32']]
        for j in range(8):
            assert sha(d/f'gpu-{j}-290.bin')==sha(e/f'gpu-{j}-290.bin')
            load=lambda q:struct.unpack('<32768I',(q/f'gpu-{j}-292.bin').read_bytes())
            delta=sum(x!=y for x,y in zip(load(d),load(e)))
            controls[delta]+=1
    print(len(known),'unique keys, 292 deltas',controls,flush=True)
    assert controls=={7168:176}
if __name__=='__main__':
    tests=sys.argv[2:] or settings
    ds=[row for k in tests for order in ('a','b') for row in panel(k,order,sys.argv[1]=='audit')]
    summarize(ds,'complete' if tests==settings else '-'.join(tests))
    if tests==settings:integrity()
