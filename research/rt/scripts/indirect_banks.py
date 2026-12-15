"""Cross over the old CLI names and isolate which active classes respond to the edit."""
from indirect_many import *
from functools import lru_cache
import copy
@lru_cache(None)
def template(case):
    return mq.queue_recipe(case)
def sets(case):
    counts={k:len(v) for k,v in mq.membership(case).items()}
    assert sum(counts.values())==1024
    active={k for k,v in counts.items() if v}
    assert active=={'four':{2,16,18,19},'single':{18}}[case]
    return {'same':set(),'idle':set(mq.ordinals)-active,'all':set(mq.ordinals),
            **({str(i):{i} for i in active} if case=='four' else {})}
def run_banks(task,arm,case,option):
    chosen=sets(case)[option]
    path=Path('isolate-'+arm)/(case+'-'+option)
    work=dest/path;bank=work/'pso';log=raw/path
    if task=='run':
        (work/case).mkdir(parents=True,exist_ok=True)
        (log/case).mkdir(parents=True,exist_ok=True)
        bank.mkdir(exist_ok=True)
        if not (work/'multi.mm').exists():shutil.copyfile(mq.ba/'multi.mm',work/'multi.mm')
    desc,spec=copy.deepcopy(template(case))
    spec['libs']={k:v for k,v in spec['libs'].items() if k in spec['cmd'][3:6]}
    inputs=[];change=0
    for i in mq.ordinals:
        h=ci.allclasses[i]
        for label in ['msc','direct']:
            use_heap=label=='msc' and i in chosen
            k='heap' if use_heap else 'base'
            for split in (0,1):
                src=(place_split.program if split else library)(h,arm,k)
                p=bank/f'{h}-{label}-{split}.metallib'
                files=[]
                for part in ['', '.archive','.archive.bin']:
                    a=Path(str(src)+part);b=Path(str(p)+part)
                    if task=='run' and not b.exists():shutil.copyfile(a,b)
                    assert sha(a)==sha(b)
                    files.append(sha(b))
                base=(place_split.program if split else library)(h,arm,'base')
                assert use_heap==(files[-1]!=sha(Path(str(base)+'.archive.bin')))
                spec['libs'][str(p)]=files;change+=int(use_heap)
                inputs.append([arm,h,i,label,k,split,*files])
    assert change==2*len(chosen)
    save(log/'libraries.csv','arm hash ordinal label kind split library archive native',inputs,task)
    kinds=['msc-stock','direct-col','msc-split','direct-both','direct-stock','msc-col','direct-split','msc-both']
    cmd=spec['cmd'];cmd[1]=str(work/case/'device');cmd[7]='8';cmd[9]=str(bank);cmd[10:]=kinds
    spec.update(frontend=arm,banks={'direct':'base','msc':'edited-subset'},trials=8,kinds=kinds,heap_classes=sorted(chosen))
    start=bind(mq.single.launch,ma=work,mr=log,recipe=lambda _: (desc,spec),driver_text=mq.queue_source)
    results=bind(mq.single.review,launch=start)(case,task)
    r=log/case/'device'
    z=read(r/'times.csv')
    data=[]
    for m in ['stock','col','split','both']:
        def series(prefix):
            trials=[row for row in z if row['build']==prefix+'-'+m and int(row['trial'])]
            assert [int(q['trial']) for q in trials]==list(range(1,9))
            return [float(q['us']) for q in trials],[(int(q['gather1'])-int(q['gather0']))*.001 for q in trials]
        a,c=series('direct');b,d=series('msc')
        data.append([arm,case,option,m,ci.med(a),ci.med(b),ci.relative(b,a),ci.med(c),ci.med(d),ci.relative(d,c),
                     sum(x>y for x,y in zip(a,b)),sha(r/'times.csv'),results[0][-1]])
    save(log/'compare.csv',fields,data,task)
    print('subset',arm,case,option,*[v[6] for v in data],flush=True)
    return data
fields='arm case option method us0 us1 change consumer0 consumer1 gather_change wins timing stream'
def study(task,arm,include):
    assert arm in ('msc','direct')
    data=[]
    for case in ('four','single'):
        for name in sets(case):
            if include and case+'-'+name not in include:continue
            data.extend(run_banks(task,arm,case,name))
    assert data
    if not include:save(raw/('isolated-'+arm+'.csv'),fields,data,task)
if __name__=='__main__':
    task,arm,*opts=sys.argv[1:]
    assert task in ('run','audit')
    study(task,arm,opts)
