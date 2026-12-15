"""Change the CPU admission and fixture set only. Use the measured compiler PSOs."""
from word_check import *
import nested_replay as rp
bench=['gap','eight','shared8','skew']
def sweep(way,order):
    env=dict(vars(rp),ledger=models,admit_multi=admission)
    if order=='check':env.update(study=cases)
    else:env.update(study=bench,qualified=lambda:[focus])
    for name in ('submit','sweep'):
        fn=env[name]
        env[name]=FunctionType(fn.__code__,env)
    env['sweep'](way,order)
def summary():
    data={}
    for order in ('check','a','b'):
        table=records(models/f'series-{order}.csv')
        keys=qualified() if order=='check' else [focus]
        n=1 if order=='check' else 256
        t=cases if n==1 else bench
        assert len(table)==len(t)*len(keys)*4
        for h in keys:
            for key in t:
                rows=[q for q in table if q['hash']==h and q['case']==key]
                proof=admission(h,key,n)[0]
                assert len(rows)==4
                for q in rows:
                    assert [q['err290'],q['err292'],q['overlaps']]==['0']*3
                    assert [q['sha290'],q['sha292']]==proof[-3:-1]
                    if n==256:
                        assert q['samples']=='12' and 0<float(q['min'])<=float(q['med'])<=float(q['max'])
                        data[key,order,q['kind']]=float(q['med'])
    cpu=records(models/'host-focus-256.csv')
    with (models/'gain.csv').open('w') as f:
        w=csv.writer(f);w.writerow('case route order before after body baseline optimized delta percent'.split())
        for key in bench:
            a,c=[q for q in cpu if q['label']==key]
            assert a['inner']==c['inner']
            hits=[int(x)//256 for x in [a['visits'],c['visits'],a['inner']]]
            for route in ['msc','direct']:
                for order in ['a','b']:
                    x=data[key,order,route+'-stock']
                    y=data[key,order,route+'-guard']
                    v=[key,route,order,*hits,*[round(n,3) for n in [x,y,x-y,100*(1-y/x)]]]
                    print(*v);w.writerow(v)
if __name__=='__main__':
    if sys.argv[1]=='summary':summary()
    else:sweep(*sys.argv[1:])

