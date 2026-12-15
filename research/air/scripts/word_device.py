"""Use the original view-only control and split repeated-word, other-word, both tests."""
from word_build import *
import view_device as vd
import view_summary as vs

def panel(task,h,labels):
    guard('audit',h)
    original=stems(h)[1]/'commands.csv'
    commands=storage(h)[1]/'commands.csv'
    if task=='run' and not commands.exists():commands.write_bytes(original.read_bytes())
    assert sha(original)==sha(commands)
    fn=FunctionType(vd.cohort.__code__,dict(vars(vd),stems=storage))
    for label in labels:
        for stage in compilers:
            pool={m:variant(h,stage,m) for m in ('clean',*modes)}
            pairs=[('clean',mode,mode) for mode in modes]+[
                ('repeated','both','plus-other'),('other','both','plus-repeated')]
            fn(task,h,label,pool,stage,pairs)
def summarize(task,subset,labels):
    data=[]
    for stage in compilers:
        rec=vs.timing(target_set(subset),stage,labels,storage)
        data.extend(vs.group(stage,rec,labels))
    write(raw/('summary-'+subset+'-'+'-'.join(labels)+'.csv'),vs.fields,data,task)
if __name__=='__main__':
    task,action,subset,*labels=sys.argv[1:]
    assert task in ('run','audit') and action in ('device','summary')
    assert labels and set(labels)<=set(labels0)
    if action=='device':
        if task=='run':held=lock()
        for h in target_set(subset):panel(task,h,labels)
    else:summarize(task,subset,labels)
