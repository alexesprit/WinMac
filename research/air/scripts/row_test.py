"""Compare two pairs of main-identical compiler controls on the existing four-library host."""
from row_case import *
def prepare(task,label,n,which,ledger):
    if which=='probe':
        assert n==1
        proof,digest=check('audit',first,label)
        rec,=[r for r in rows(obs/'cpu.csv') if r['label']==label]
        assert list(rec.values())==[first,label,*map(str,proof),digest]
        parent=obs
    else:
        proof,hits=prove(task,first,label,n)
        assert sum(hits)>0 or label=='lit.fade.1'
        proof=proof[:-1]  # Full details remain in the host admission tables.
        parent=folder
    a=parent/proof[0];b=ledger/proof[0]
    if task=='run':b.mkdir(exist_ok=True)
    for f in ['ref-290.bin','ref-292.bin','ref-294.bin','input.cfg']:
        if task=='run' and not (b/f).exists():shutil.copyfile(a/f,b/f)
        assert sha(a/f)==sha(b/f)
    assert proof[-3:]==[sha(b/key) for key in ('ref-290.bin','ref-292.bin','input.cfg')]
    return proof
def submit(task,label,n,order,proof,which,pool,ledger,base):
    class Cache:
        def __truediv__(self,k):
            return base/k if k.startswith('libraries-') else pd.replay.atlas/k
    env=dict(vars(pd),Archives=Cache,pool=lambda _:pool,dest=ledger)
    fn=FunctionType(pd.submit.__code__,env)
    d=ledger/f'series-{first[:4]}-{label}-{n}-{order}'
    mode='audit' if (d/'run.json').exists() else task
    runs=fn(mode,first,label,n,order,proof)
    for r in runs:assert r[5]==r[8]==r[13]==0 and r[7]==proof[-3] and r[10]==proof[-2]
    return runs
def compare(d,label,order,tags):
    rows0=rows(d/'device.csv')
    libs=json.loads((d/'run.json').read_text())['libs']
    points={k:{int(z['trial']):float(z['us']) for z in rows0 if int(z['trial']) and libs[int(z['index'])]==k} for k in tags}
    a,b,c,e=tags
    def middle(u,v):return {i:(points[u][i]+points[v][i])/2 for i in points[u]}
    points['pair0']=middle(a,b);points['pair1']=middle(c,e)
    for j,k in [(a,b),(c,e),(a,c),(b,e),('pair0','pair1')]:
        x,y=points[j],points[k]
        assert x.keys()==y.keys() and len(x)==11
        vals=[100*(y[i]/x[i]-1) for i in x]
        yield [label,order,j,k,median(x.values()),median(y.values()),round(median(vals),5),sum(z<0 for z in vals),min(vals),max(vals),sha(d/'device.csv')]
def run(task,which,cases,batch='compare'):
    base=out/(which+'-'+batch);ledger=notes/base.name
    if task=='run':
        for d in (base,ledger):d.mkdir(exist_ok=True)
    native={r['variant']:r for r in rows(notes/'plans-native.csv') if r['which']==which}
    records={1:[],256:[]};effects=[]
    for i,label in enumerate(cases):
        tags=['control','wide','hoist','flat' if i%2 else 'joint']
        for key in ('main','prefix','bytes','f0','f14','relocs'):
            assert native['control'][key]==native['wide'][key]
            assert native['hoist'][key]==native['flat'][key]==native['joint'][key]
        pool={tag:destination(which,tag) for tag in tags}
        for n in ([1] if which=='probe' else [1,256]):
            proof=prepare(task,label,n,which,ledger)
            for order in (['check'] if n==1 else ['a','b']):
                data=submit(task,label,n,order,proof,which,pool,ledger,base)
                records[n].extend([[order,*r] for r in data])
                if n==256:
                    effects.extend(compare(ledger/data[0][0],label,order,tags))
                    print(label,order,*[r[6] for r in effects[-5:]],flush=True)
        if which=='probe':print(label,proof[2],proof[3][:8],flush=True)
    for n,data in records.items():
        if data:save(ledger/f'gpu-{n}.csv','order '+' '.join(pd.replay.typed_device.fields[:14 if n==1 else None]),data,task)
    if effects:save(ledger/'pairs.csv','label order src dst old new change wins min max sha',effects,task)
if __name__=='__main__':
    mode,which=sys.argv[1:]
    run(mode,which,labels if which=='probe' else ['lit.fade.4','lit.fade.1','early.fade.4','late.fade.4','lit.tag.4','lit.fade.6'])

