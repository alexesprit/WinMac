"""Run verified, newly active row paths on unchanged archived libraries."""
from loop_admit import *
import loop_device as prior,loop_causal as causal
def proof(task,h,label,n):
    refs,hits=prove('audit',h,label,n)
    tag='first' if not (folder/f'all-{label}-{n}.csv').exists() else 'all'
    row,=[r for r in rows(folder/f'{tag}-{label}-{n}.csv') if r['hash']==h]
    assert list(row.values())==[h,*map(str,refs),json.dumps(hits),str(sum(hits))]
    return refs
def replay(task,label,stage):
    env=dict(vars(prior),raw=folder,proof=proof)
    for fn in (prior.launch,prior.run):env[fn.__name__]=FunctionType(fn.__code__,env,argdefs=fn.__defaults__)
    env['run'](task,label,stage)
def cut_panel(task,label):
    dst=folder/'slice'
    if task=='run':dst.mkdir(exist_ok=True)
    env=dict(vars(causal),raw=folder,locus=dst)
    # The function needs the base module namespace when constructing the launch environment.
    import types
    proxy=types.ModuleType('probe')
    vars(proxy).update(vars(prior));proxy.proof=proof
    env['device']=proxy
    fn=FunctionType(causal.run.__code__,env)
    fn(task,label)
if __name__=='__main__':
    task,mode,*labels=sys.argv[1:]
    assert task in ('run','audit') and labels
    for k in labels:
        if mode=='cuts':cut_panel(task,k)
        else:replay(task,k,mode)
