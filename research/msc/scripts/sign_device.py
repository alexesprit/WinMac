"""Exact compiler-only controls with the same issued snapshots as the AIR experiment."""
from sign_routes import *
import view_device as vd
import view_summary as vs
from view_interaction import strata

def folder(h):return art/h,logs/h
def bindings(task,h):
    for d in folder(h):
        if task=='run':d.mkdir(exist_ok=True)
    for prefix in ['off','all']:
        variants('audit',h,prefix)
        verify('audit',h,prefix,'both')
        archive('audit',h,prefix,'both')
    old=stems(h)[1]/'commands.csv';new=folder(h)[1]/'commands.csv'
    if task=='run' and not new.exists():new.write_bytes(old.read_bytes())
    assert old.read_bytes()==new.read_bytes()
def options(h,stage,kind):
    if kind=='factor':
        options={'base':original(h,stage,'off'),'view':library(h,stage,'off'),
                 'prefix':original(h,stage,'all'),'both':library(h,stage,'all')}
        pairs=[('base','view','view'),('base','prefix','prefix'),('prefix','both','more-view'),
               ('view','both','more-prefix'),('base','both','combined')]
    else:
        assert kind=='location'
        options={'early':library(h,stage,'off'),'air':air_edit(h,stage,'off'),
                 'prefix':library(h,stage,'all'),'late':air_edit(h,stage,'all')}
        pairs=[('air','early','stock'),('late','prefix','prefix'),('early','prefix','early-change'),
               ('air','late','late-change')]
    return options,pairs
def panel(task,h,kind,labels):
    bindings(task,h)
    fn=FunctionType(vd.cohort.__code__,dict(vars(vd),stems=folder))
    for label in labels:
        for stage in compilers:
            pool,pairs=options(h,stage,kind)
            fn(task,h,label,pool,kind+'-'+stage,pairs)
def summary(task,subset,kind,labels):
    data=[]
    for stage in compilers:
        name=kind+'-'+stage
        matrix=vs.timing(target_set(subset),name,labels,folder)
        data.extend(vs.group(name,matrix,labels))
        for k in [0,1,2]:
            cells=[r for r in matrix if strata(r['hash'],r['case'])[0]==k]
            if not cells:continue
            data.extend(vs.group(name+'-'+str(k),cells,[v for v in labels if any(x['case']==v for x in cells)]))
    write(logs/('summary-'+kind+'-'+subset+'-'+'-'.join(labels)+'.csv'),vs.fields,data,task)
if __name__=='__main__':
    task,action,kind,subset,*labels=sys.argv[1:]
    assert task in ('run','audit') and action in ('device','summary') and kind in ('factor','location')
    assert labels and set(labels)<=set(vd.labels0[:2])
    if action=='device':
        if task=='run':held=vd.lock()
        for h in target_set(subset):panel(task,h,kind,labels)
    else:summary(task,subset,kind,labels)
