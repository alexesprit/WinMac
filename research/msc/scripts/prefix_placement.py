"""Measure the collateral cost from editing only unvisited sites."""
import prefix_controls as ctrl
import prefix_gpu as gpu
import coeff_rollup as base
from prefix_build import *
from prefix_routes import library
from types import FunctionType
from statistics import median
p=log/'placement';p.mkdir(exist_ok=True)
cases=['uneven',*[x for x in ctrl.old.legal if x!='uneven']]
choices={'parent':'off','dormant':'dormant','visited':'visited','joint':'all'}
def names_all():
    return [names(focus,k,o)[0].stem for k in choices.values() for o in (False,True)]
def variants(stage):
    return {f'{stage}-{owner}-{key}':library(focus+'-'+mode+suffix,stage)
        for owner,suffix in [('stock',''),('both','-own')] for key,mode in choices.items()}
admit=FunctionType(gpu.admit.__code__,dict(vars(gpu),gpu=p,stems=names_all))
def trial(mode,n,labels):
    # Keep the same eight-library replay and forward / reverse order. Always
    # pair each recipe with the exact off and full builds from the first run.
    FunctionType(gpu.panel.__code__,dict(vars(gpu),gpu=p,variants=variants,admit=admit))(mode,n,labels)
def report(mode):
    raw=ctrl.table(log/'combined.csv')
    earlier={(q['case'],q['kernel']):q for q in raw}
    previous={q['kernel']:q for q in ctrl.table(log/'native.csv')}
    native=[];data=[];delta=[]
    for stage in gpu.study.nd.stages:
        for k in variants(stage):
            f=p/f'{stage}-uneven-1-check'/(k+'.metallib.archive')
            body=Path(str(f)+'.bin');obj=Path(str(f)+'.obj')
            assert base.info(obj)['main']==body.read_bytes()
            fields=base.fields(obj)
            if k in previous:assert sha(body)==previous[k]['sha']
            native.append([k,body.stat().st_size,fields[0],fields[3],sha(body)])
    hashes={q[0]:q[-1] for q in native}
    assert len(hashes)==16
    for case in cases:
        t=ctrl.table(p/f'summary-{case}-256.csv')
        a=ctrl.table(p/f'summary-{case}-1.csv')
        assert len(t)==32 and len(a)==16
        for z in t+a:assert hashes[z['kernel']]==z['hash'] and z['err290']==z['err292']=='0'
        for stage in gpu.study.nd.stages:
            for own in ('stock','both'):
                prefix=stage+'-'+own+'-'
                def pair(arm):
                    q=[r for r in t if r['kernel']==prefix+arm]
                    assert [r['order'] for r in q]==['a','b']
                    return q
                for key in choices:
                    q=pair(key)
                    vals=[float(r['vs_owner']) for r in q]
                    us=median(float(r['us']) for r in q)
                    data.append([case,prefix+key,round(us,4),round(median(vals),4),*vals])
                first=earlier[case,prefix+'joint']
                four=[float(first['order_a']),float(first['order_b']),*[float(r['vs_owner']) for r in pair('joint')]]
                change=[]
                for order in ['a','b']:
                    d=p/f'{stage}-{case}-256-{order}'
                    pools=json.loads((d/'run.json').read_text())['libs']
                    samples=ctrl.table(d/'device.csv')
                    def arr(arm):
                        return {r['trial']:float(r['us']) for r in samples if r['trial']!='0' and pools[int(r['index'])]==prefix+arm}
                    x=arr('visited');y=arr('joint')
                    assert len(x)==5 and x.keys()==y.keys()
                    change.append(round(median(100*(y[i]/x[i]-1) for i in x),4))
                delta.append([case,prefix[:-1],*four,round(median(four),4),*change,round(median(change),4)])
    for name,cols,items in [('bodies','kernel bytes f0 f14 sha',native),
             ('comparison','case kernel us vs_owner a b',data),
             ('repeat','case owner old_a old_b a b joint_vs_parent joint_vs_visited_a joint_vs_visited_b joint_vs_visited',delta)]:
        ctrl.record(mode,'placement-'+name,cols,items)
    for key in ('msc-stock','msc-both','direct-stock','direct-both'):
        for var in choices:
            s=[row[3] for row in data if row[1]==key+'-'+var]
            print(key,var,min(s),median(s),max(s))
        for row in delta:
            if row[0] in ('five','uneven') and row[1]==key:print(*row)
if __name__=='__main__':
    if sys.argv[2]=='results':report(sys.argv[1])
    else:trial(sys.argv[1],int(sys.argv[2]),sys.argv[3:] or cases)
