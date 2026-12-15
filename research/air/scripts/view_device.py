"""Use the existing four-way Resolve panel, check untouched bytes as well as active outputs."""
from view_native import *
import fcntl
def compare(h,case,order,p,keys,names):
    manifest=json.loads((p/'run.json').read_text())
    raw=rows(p/'device.csv')
    point={tag:{int(v['trial']):float(v['us'])for v in raw if int(v['trial']) and manifest['libs'][int(v['index'])]==tag} for tag in keys}
    for a,b,name in names:
        x,y=point[a],point[b]
        assert len(x)==11 and x.keys()==y.keys()
        trials=[100*(y[i]/x[i]-1) for i in x]
        left,right=median(x.values()),median(y.values())
        yield [h,case,order,name,a,b,left,right,median(trials),100*(right/left-1),sum(z<0 for z in trials),min(trials),max(trials),sha(p/'device.csv')]
def cohort(task,h,case,pool,label,names):
    base,raw=stems(h)
    work=base/label;ledger=raw/label
    for d in (work,ledger):
        if task=='run':d.mkdir(exist_ok=True)
    records=[];effects=[]
    proof0=rows(raw/'commands.csv')
    for n in [1,256]:
        refs=ed.fetch(task,h,case,n,ledger)
        certified,=[x for x in proof0 if x['case']==case and int(x['groups'])==n]
        assert certified['source']==refs[0]
        assert certified['config']==sha(ledger/refs[0]/'input.cfg')
        assert certified['slots']==sha(inputs/(h+'.slots'))
        for order in (['check'] if n==1 else ['a','b']):
            result=ed.submit(task,h,case,n,order,pool,refs,work,ledger)
            records.extend([[h,order,*v,*(['']*4 if n==1 else [])]for v in result])
            if n==256:effects.extend(compare(h,case,order,ledger/result[0][0],pool,names))
    write(ledger/(case+'-device.csv'),'hash order '+' '.join(ed.pd.replay.typed_device.fields),records,task)
    write(ledger/(case+'-pairs.csv'),'hash case order contrast src dst src_us dst_us paired ratio wins min max sha',effects,task)
    for z in effects:
        print(h[:4],case,z[2],z[3],*[round(x,3) for x in z[6:10]],z[10],flush=True)
def pair(way,h,case,a,b):
    pool={stage+'-'+mode:file(h,stage,mode)for stage in compilers for mode in (a,b)}
    names=[(stage+'-'+a,stage+'-'+b,stage)for stage in compilers]
    names.extend([('msc-'+m,'direct-'+m,'route-'+m)for m in (a,b)])
    cohort(way,h,case,pool,a+'-'+b,names)
def lock():
    guard=(dest/'device.lock').open('a')
    fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    for proc in ['four-6','four-8','reuse','reuse8','frame-replay']:
        r=sp.run(['pgrep','-x',proc],capture_output=True)
        assert r.returncode==1,(proc,r.stdout,r.stderr)
    return guard
if __name__=='__main__':
    task,subset,a,b,*labels=sys.argv[1:];assert task in ('run','audit') and labels
    if task=='run':guard0=lock()
    for h in target_set(subset):
        guard('audit',h)
        for case in labels:pair(task,h,case,a,b)
