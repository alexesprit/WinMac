"""Cross the verified local ownership variant with the selector schedules."""
from coeff_time import *
def groups(stage):
    paths=pool();local=stage+'-local'
    order=[stage,stage+'-middle',stage+'-pred',local,local+'-middle',local+'-pred']
    paths[local]=td.libraries['lane'] if stage=='msc' else space/'own.metallib'
    for key in order[4:]:paths[key]=directory/(key+'.metallib')
    return order,{k:paths[k] for k in order}
def build_join(mode):
    for stage in host.stages:
        order,paths=groups(stage)
        text=paths[order[3]].with_suffix('.ll').read_text()
        original=list(cp.candidates(stage,host.code(stage)))[-1]
        site=list(cp.candidates(stage,text))[-1]
        assert original==site and site[0] in ('%53749','%b1134')
        plan=cp.Plan(cp.graph(text),site)
        for k in order[4:]:
            alt=plan.apply(text,k.split('-')[-1])
            if mode=='run':host.emit(stage,alt,directory/k)
            assert alt==paths[k].with_suffix('.ll').read_text()
            print(k,sha(paths[k])[:14])
def checks(mode):
    batch={}
    for stage in host.stages:batch.update(groups(stage)[1])
    data=device(mode,'pilot-join','spread',1,list(batch),altdict=batch)
    old={q['kind']:q for q in table(results/'pilot-eight/results.csv')}
    for v in data:
        if v[1] in old:assert v[12]==old[v[1]]['native']
def joined(mode,key):
    for stage in host.stages:
        order,paths=groups(stage)
        compare(mode,key,stage,results/'pilot-join',order,paths,'joint',7)
if __name__=='__main__':
    if sys.argv[1]=='build':build_join(sys.argv[2])
    elif sys.argv[1]=='check':checks(sys.argv[2])
    else:
        for k in sys.argv[2:] or profiles:joined(sys.argv[1],k)
