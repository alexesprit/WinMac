"""Fourth panel separates aggregate skip counts from maximum lane work."""
from typed_time import *
layouts={4:[4]*8,8:[8,8,4,4,2,2,2,2],16:[16,4,3,3,2,2,1,1],24:[24,2,1,1,1,1,1,1]}
names=[]
for m,cnts in layouts.items():
    assert max(cnts)==m and sum(cnts)==32
    ids=itertools.cycle(range(24))
    k='max'+str(m);names.append(k)
    rules[k]=[sum(1<<next(ids) for _ in range(x)) for x in cnts]
def proof(key,n):
    v=verify_both(key,n)
    assert v[2:6]==[24,24*32*n,4*32*n,20*32*n]
    return v
def host(way):
    with (save/'balance-controls.csv').open('w') as f:
        w=csv.writer(f);w.writerow('key peak counts name n bits visits useful skips blocks unique290 sha290 unique292 sha292'.split())
        for k in names:
            if way=='cpu':
                for own in [False,True]:
                    t=world(k,256,own)
                    if not (save/t).exists():assert trial(t,parts(k),256,own)==0
            v=proof(k,256)
            w.writerow([k,k[3:],layouts[int(k[3:])],*v])
            print(k,v[:7],flush=True)
def measure(way,keys):
    baseline={z['kind']:z for z in csv.DictReader((save/'full-fan1/results.csv').open())}
    summary=[]
    for side in ['a','b']:
        for k in (keys or names)[::(1 if side=='a' else -1)]:
            order=['msc','lane','direct','own'][::(1 if side=='a' else -1)]
            t='balance-'+k+'-'+side
            if way=='run' and not (save/t).exists():
                run7(t,k,256,order,11,True,proof,variants)
            with redirect_stdout(io.StringIO()):rows=check7(t)
            assert [r[1] for r in rows]==order
            assert all(r[14]==12 and r[12]==baseline[r[1]]['native'] for r in rows)
            meds={r[1]:r[16] for r in rows}
            line=[k,side,24-int(k[3:]),*(meds[z] for z in ['msc','lane','direct','own']),meds['msc']-meds['lane'],meds['direct']-meds['own']]
            print(*line,flush=True)
            summary.append(line)
    if not keys:
        with (save/'balance.csv').open('w') as f:
            w=csv.writer(f);w.writerow('case order excess msc lane direct own msc_saved direct_saved'.split());w.writerows(summary)
if __name__=='__main__':
    if sys.argv[1] in ('cpu','control'):host(sys.argv[1])
    else:measure(sys.argv[1],sys.argv[2:])
