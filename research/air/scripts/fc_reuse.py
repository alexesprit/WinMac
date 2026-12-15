"""Warm function requests, matching strict lookups, and key identity controls."""
from fc_archive import *
from statistics import median
def build_reuse(task):
    exe=fc/'reuse'
    if task=='run' and not exe.exists():
        sp.run(['xcrun','clang','-O2','-fobjc-arc',src/'fc_reuse.m','-framework','Metal','-framework','Foundation','-o',exe],check=True)
    save(logs/'reuse-host.csv','source header exe',[[sha(src/'fc_reuse.m'),sha(src/'fc_loading.h'),sha(exe)]],task)
def request(task,h,stage):
    p=filename(h,stage,False)
    dest,rec=folder(p)
    fixed=[mx.member(h,stage,b) for b in range(-1,4)]
    command=[fc/'reuse',p,dest,*fixed]
    inputs=[fc/'reuse',p,*fixed,*[f.with_suffix('.archive') for f in [case(p,b) for b in range(-1,4)]],
            *[Path(str(f)+'.archive')for f in fixed]]
    name=rec/'reuse.csv'
    if task=='run'and not name.exists():
        with name.open('x')as f,(rec/'reuse-errors.log').open('x')as e:
            sp.run(command,stdout=f,stderr=e,check=True,timeout=120)
    save(rec/'reuse-assets.csv','path sha',[[x.relative_to(root),sha(x)]for x in inputs],task)
    matrix=rows(name)
    assert len(matrix)==69
    def pick(kind,i=0):return [v for v in matrix if v['kind']==kind and int(v['round'])==i]
    result=[]
    for kind in ('fixed','keyed','cross','alias'):
        for r in range(4 if kind in ('fixed','keyed')else 1):
            group=pick(kind,r)
            if kind in ('fixed','keyed'):
                assert [int(v['key']) for v in group]==[(j+r)%5-1 for j in range(5)]
                assert all(v['key']==v['archive'] and v['hit']=='1' for v in group),group[0]
            elif kind=='cross':
                assert {(int(v['key']),int(v['archive']))for v in group}=={(a,b)for a in range(-1,4)for b in range(-1,4)}
                assert all(v['hit']=='1'for v in group if v['key']==v['archive'])
            else:assert [(int(v['key']),int(v['archive']))for v in group]==[(j+4,j)for j in range(4)]
            def col(k):return [int(v[k])for v in group]
            assert all((v['hit']=='1')==(v['code']=='0') for v in group)
            z=[h,stage,kind,r,len(group),sum(col('hit')),sum(col('same_object')),
               *[round(median(col(k))/1000,3) for k in ('function_ns','pso_ns')],sha(name)]
            print(h[:4],*z[1:-1],flush=True)
            result.append(z)
    return result
if __name__=='__main__':
    task,*ids=sys.argv[1:]
    assert task in ('run','audit')
    if task=='run':held=mx.combo.lock()
    build_reuse(task)
    for h in mx.subset(ids):
        archive('audit',h)
        data=[]
        for s in mx.compilers:data+=request(task,h,s)
        save(logs/(h+'-reuse.csv'),'hash stage kind round n hits same_object function_us pso_us trace',data,task)
