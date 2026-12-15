"""Strict execution of actual compiler products and re-audit of screen results."""
from water_runs import *
import water_archive as archives
from statistics import median
def emitted(way):
    expected=verify('audit')
    table=[]
    for key in ('u1','u32','masked32','wide32','odd32'):
        pool={r+'-'+name:archives.lib(focus+'-'+what,r) for r in routes for name,what in [('width','width'),('combined','width-local')]}
        t='compiler-'+key
        with redirect_stdout(io.StringIO()):rows=submission(way,t,key,256,pool)
        for row in rows:
            p=pool[row[1]]
            assert sha(Path(str(p)+'.archive.bin'))==expected[row[1]]==row[12]
            assert row[5]==row[8]==0
        table.extend(rows);print(t,len(rows),'exact',flush=True)
    with (l/'compiler.csv').open('w') as f:
        w=csv.writer(f);w.writerow(typed_device.fields[:14]);w.writerows(table)
def times():
    table=list(csv.DictReader((l/'time.csv').open()))
    assert len(table)==176
    by=defaultdict(dict)
    for x in table:
        k=x['case'];s,v=x['kind'].split('-');d=x['name'][-1]
        assert x['err290']==x['err292']==x['overlaps']=='0' and x['samples']=='9'
        by[(k,s,d)][v]=float(x['med'])
    with (l/'deltas.csv').open('w') as log:
        writer=csv.writer(log);writer.writerow('key route order stock width local both width_us width_after_local_us both_pct'.split())
        for (k,s,d),q in by.items():
            a,c,m,j=[q[x] for x in ('stock','width','local','combined')]
            writer.writerow([k,s,d,*[round(x,5) for x in [a,c,m,j,a-c,m-j,100*(1-j/a)]]])
    print('cases',len(by),'combined med pct by route at 32')
    for s in routes:
        print(s,[round(100*(1-q['combined']/q['stock']),2) for (k,r,d),q in by.items() if s==r and k=='u32'])
    # Check one-word differences from metamorphic controls at every invocation.
    for key in ('wide32','plain32'):
        for s in routes:
            for j in range(4):
                a,c=[struct.unpack('<32768I',(l/f'measure-{k}-{s}-a'/f'gpu-{j}-292.bin').read_bytes()) for k in ('u32',key)]
                assert sum(x!=y for x,y in zip(a,c))==(7680 if key=='wide32' else 0)
if __name__=='__main__':
    if sys.argv[1]=='report':times()
    else:emitted(sys.argv[1])
