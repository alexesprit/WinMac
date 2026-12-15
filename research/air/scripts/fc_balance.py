"""Same two hosts as fc_time, changing only the order of the ten arms."""
from fc_time import *
import fc_time as tm
import inspect
from collections import Counter
area=out4/'balanced';ledger=log4/'balanced'
def balanced():
    return once(tm.driver(),'U i=(j+trial)%count;',
                'U i=(trial+(j%2?(j+1)/2:count-j/2))%count;')
def checker(meta,rec):
    # Duplicate the previous verifier, replacing only the expected order.
    verify=mx.fd.timing
    source=once(inspect.getsource(verify),'u=(i//n+i%n)%n',
                'u=(i//n+[0,1,9,2,8,3,7,4,6,5][i%n])%n')
    ctx=dict(verify.__globals__)
    exec(compile(source,'<balanced times>','exec'),ctx)
    values=ctx[verify.__name__](meta,rec)
    a=rows(rec/'times.csv')[10:]
    grid=[[int(u['index'])for u in a[t:t+10]]for t in range(0,100,10)]
    assert all(sorted(v)==list(range(10))for v in grid+list(zip(*grid)))
    counts=Counter((i,j)for row in grid for i,j in zip(row,row[1:]))
    assert len(counts)==90 and set(counts.values())=={1}
    return values
def run(task,phase,ids):
    build_new=md.bind(tm.build,work=area,raw=ledger,driver=balanced)
    build_new(task if phase=='build'else 'audit')
    if phase=='build':return
    old=inspect.getsource(tm.execute)
    ctx=dict(vars(tm),work=area,raw=ledger,checker=checker)
    exec(compile(once(old,'mx.fd.provenance,fa=work','mx.fd.provenance,timing=checker,fa=work'),
                 '<paired panel>','exec'),ctx)
    if task=='run':held=mx.combo.lock()
    data=[];stats=[]
    for h in mx.subset(ids):
        ref=f'rt/artifacts/family/model/wide-{h[:4]}-short-1-1024'
        with derived.window([ref]) if derived.PATH.exists() else nullcontext():
            for b in range(4):data+=ctx['execute'](task,h,b,0)
        for stage in mx.compilers:
            for arm in ['duplicate','early','late','empty','inside','placement']:
                selected=[row for row in data if row[0]==h and row[3:5]==[stage,arm]]
                assert len(selected)==4
                vals=[row[7]for row in selected]
                stats.append([h,stage,arm,median(vals),median(map(abs,vals)),sum(x<0 for x in vals),
                              min(vals),max(vals),sum(v[9] for v in selected)])
                print(h[:4],stage,arm,*stats[-1][3:],flush=True)
    assert len(data)==96
    save(ledger/'pairs.csv',fields,data,task)
    save(ledger/'summary.csv','hash stage arm encoder magnitude wins min max trials',stats,task)
if __name__=='__main__':
    task,phase,*ids=sys.argv[1:]
    assert task in ('run','audit')and phase in ('build','panel')
    run(task,phase,ids)
