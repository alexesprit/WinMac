"""Hint-only replay. Use the four-way balanced host and existing unmodified references."""
from mark_shapes import *
samples=['lit.fade.4','lit.fade.1','early.fade.4','late.fade.4','lit.tag.4','lit.fade.6']
def panel(task,which):
    base=rootmark/('hints-'+which);ledger=logmark/base.name
    if task=='run':
        for d in (base,ledger):d.mkdir(exist_ok=True)
    original=program(which,'control');quad=program(which,'quad')
    assert all(original[k]==quad[k] for k in ['main','prefix','relocs','__GPU_METADATA'])
    pool={k:path(which,k) for k in hints}
    tests=[];timings=[]
    for label in (labels if which=='probe' else samples):
        for n in ([1] if which=='probe' else [1,256]):
            proof=rt.prepare(task,label,n,which,ledger)
            for order in (['check'] if n==1 else ['a','b']):
                data=rt.submit(task,label,n,order,proof,which,pool,ledger,base)
                tests.extend([[order,*row[:14]] for row in data])
                if n==256:
                    directory=ledger/data[0][0]
                    values=rows(directory/'device.csv')
                    libs=json.loads((directory/'run.json').read_text())['libs']
                    points={k:{int(z['trial']):float(z['us']) for z in values if int(z['trial']) and libs[int(z['index'])]==k} for k in pool}
                    x=points['quad']
                    for k,y in points.items():
                        assert x.keys()==y.keys() and len(x)==11
                        change=[100*(y[i]/x[i]-1) for i in x]
                        timings.append([label,order,k,median(x.values()),median(y.values()),round(median(change),4),sum(z<0 for z in change),sha(directory/'device.csv')])
                    print(label,order,[v[5] for v in timings[-4:]],flush=True)
    save(ledger/'gpu.csv','order '+' '.join(pd.replay.typed_device.fields[:14]),tests,task)
    if timings:
        save(ledger/'changes.csv','label order tag stock new median wins sha',timings,task)
        for tag in hints:print(tag,median(q[5] for q in timings if q[2]==tag))
if __name__=='__main__':
    task,*arms=sys.argv[1:]
    for w in arms:panel(task,w)
