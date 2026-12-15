"""Four intact libraries, two ABIs. Same fixtures, resources and times as writer_rt."""
from attr_capture import *
import writer_rt as wr
keys={wr.g.wd.g:'gather',wr.r.focus:'resolve',wr.r.sibling:'sibling'}
def library(h,arm):
    k=keys[h]
    return {'msc':path(k+'-msc','apple-closed-anon'),
            'msc-llvm':path(k+'-msc','apple-lsr-anon'),
            'direct':path(k,'loop-nolsr'),
            'direct-llvm':path(k,'right')}[arm]
def submit(task,group,cases):
    series='loop-rt'
    if task=='run':
        for d in (study/series,logs/series):d.mkdir(exist_ok=True)
    env=dict(vars(wr),out=study,raw=logs,writer=series,library=library)
    for f in [wr.pair,wr.gather,wr.resolve]:
        env[f.__name__]=wr.bind(f,env)
    h,=[x for x,g in keys.items() if g==group]
    if not cases:cases=range(2,6) if group=='gather' else wr.r.labels[h]
    for case in cases:
        data=(env['gather'](task,int(case),0)+env['gather'](task,int(case),1)
              if group=='gather' else env['resolve'](task,h,case))
        u.save(logs/series/(group+'-'+str(case)+'.csv'),'hash profile order stage original_us writer_us change wins timehash',data,task)
        print(group,case,[v[-3] for v in data],flush=True)
if __name__=='__main__':
    task,*spec=sys.argv[1:]
    if spec:submit(task,spec[0],spec[1:])
    else:
        for k in keys.values():submit(task,k,[])
