"""Check the pre-serializer path on the exact prior fixtures and clocks."""
from typed_balance import *
import ssa_air as study
sources={s+'-'+k:study.dest/(focus+'-'+k+('-rt' if s=='direct' else '')+'.metallib')
         for s in ['msc','direct'] for k in study.modes}
def reference(k):
    if k.startswith('max'):return proof(k,256)
    return prior(k,256)
def hostcheck(k,n):
    assert n==256
    return reference(k)
def tests(way):
    d='emit-verify'
    if way=='run' and not (save/d).exists():
        run7(d,'fan8',256,admission=hostcheck,pool=sources)
    with redirect_stdout(io.StringIO()):rows=check7(d)
    prior={r['kind']:r for r in csv.DictReader((save/'full-fan8/results.csv').open())}
    assert set(row[1] for row in rows)==set(sources)
    with (study.out/'native.csv').open('w') as f:
        w=csv.writer(f);w.writerow('kind library bytes native equivalent'.split())
        for row in rows:
            k=row[1]
            assert sha(sources[k])==sha(save/d/(k+'.metallib'))
            assert row[10]==prior['msc']['sha292']
            if k.endswith('-off'):assert row[12]==prior[k.split('-')[0]]['native']
            matched=[a for a,v in prior.items() if v['native']==row[12]]
            w.writerow([k,sha(sources[k]),row[11],row[12],' '.join(matched)])
            print(k,row[11],matched)
    return {r[1]:r[12] for r in rows}
workloads=['triple','fan1','variable','max4','max24']
def timing(way,keys):
    expected=tests('audit')
    result=[]
    for side in ['a','b']:
        for key in (keys or workloads)[::1 if side=='a' else -1]:
            for stage in ['msc','direct']:
                t='emit-'+stage+'-'+key+'-'+side
                jobs=[stage+'-'+k for k in study.modes][::1 if side=='a' else -1]
                if way=='run' and not (save/t).exists():
                    with redirect_stdout(io.StringIO()):run7(t,key,256,jobs,8,True,hostcheck,sources)
                with redirect_stdout(io.StringIO()):rows=check7(t)
                assert [r[1] for r in rows]==jobs
                assert all(r[12]==expected[r[1]] and r[14]==9 for r in rows)
                result.extend(rows)
                print(t,*[f'{r[1]}={r[16]:.2f}' for r in rows],flush=True)
    if not keys:
        with (study.out/'time.csv').open('w') as f:
            w=csv.writer(f);w.writerow(fields);w.writerows(result)
if __name__=='__main__':
    if sys.argv[1]=='probe':tests(sys.argv[2])
    else:timing(sys.argv[1],sys.argv[2:])
