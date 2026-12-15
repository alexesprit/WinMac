"""Exact queued classifier host with its two program banks repurposed for paired layouts.

In the old host only, "msc" means reference bank and "direct" means alternate bank.
The real frontend is an explicit command-line parameter and manifest field.
"""
from indirect_place import *
import many_queue as mq
import place_split
import shutil
def folders(arm):
    assert arm in ['msc','direct']
    return (dest/('queue-'+arm),raw/('queue-'+arm))
def paths(task,arm):
    work,ledger=folders(arm);bank=work/'pso'
    if task=='run':
        bank.mkdir(exist_ok=True,parents=True);ledger.mkdir(exist_ok=True)
    src=mq.ba/'multi.mm'
    assert src.read_text()==mq.queue_source()
    if task=='run' and not (work/'multi.mm').exists():shutil.copyfile(src,work/'multi.mm')
    assert sha(work/'multi.mm')==sha(src)
    evidence=[];hashes={}
    for h in ci.family:
        for label,kind in [('msc','base'),('direct','heap')]:
            for split in (0,1):
                p=place_split.program(h,arm,kind) if split else library(h,arm,kind)
                q=bank/f'{h}-{label}-{split}.metallib'
                files=[]
                for suffix in ['', '.archive','.archive.bin','.archive.obj']:
                    actual=Path(str(p)+suffix);local=Path(str(q)+suffix)
                    if task=='run' and not local.exists():shutil.copyfile(actual,local)
                    assert sha(actual)==sha(local)
                    files.append(sha(local))
                assert sections(q)['main']==Path(str(q)+'.archive.bin').read_bytes()
                hashes[str(q)]=files[:3]
                evidence.append([h,arm,label,kind,split,*files])
    save(ledger/'inputs.csv','hash frontend bank layout split library archive main obj',evidence,task)
    return hashes
def launch(task,arm,case,hashes):
    work,log=folders(arm)
    if task=='run':
        (work/case).mkdir(exist_ok=True);(log/case).mkdir(exist_ok=True)
    def recipe(name):
        assert name==case
        desc,spec=mq.queue_recipe(name)
        args=spec['cmd']
        assert args[9]==str(ci.fa/'pso')
        args[1]=str(work/case/'device')
        args[9]=str(work/'pso')
        spec['libs']={path:spec['libs'][path] for path in args[3:6]}
        spec['libs'].update(hashes)
        spec['frontend']=arm
        spec['banks']={'msc':'base','direct':'heap'}
        return desc,spec
    start=bind(mq.single.launch,ma=work,mr=log,recipe=recipe,driver_text=mq.queue_source)
    original=bind(mq.single.review,launch=start)(case,task)
    d=log/case/'device'
    samples=read(d/'times.csv')
    data=[]
    for method in mq.methods:
        values=[]
        for label in ('msc','direct'):
            v=[q for q in samples if int(q['trial']) and q['build']==label+'-'+method]
            assert [int(m['trial']) for m in v]==list(range(1,13))
            values.append([[float(q['us']) for q in v]]+[
                [(int(q[name+'1'])-int(q[name+'0']))*1e-3 for q in v] for name in ('gather','cls','rank','post')])
        x,y=values
        row=[case,arm,method]
        for a,b in zip(x,y):
            if min(a)>0:row.extend([ci.med(a),ci.med(b),ci.relative(b,a)])
            else:
                assert max(a+b)==min(a+b)==0
                row.extend([0,0,''])
        row.extend([sum(a>b for a,b in zip(x[0],y[0])),sha(d/'times.csv'),original[0][-1]])
        data.append(row)
    save(d/'comparison.csv',fields,data,task)
    print(case,arm,[(r[2],r[5],r[8]) for r in data],flush=True)
    return data
fields='case arm method before after change gather0 gather1 consumer_change class0 class1 classifier_change rank0 rank1 rank_change post0 post1 writer_change wins timing stream'
def batch_many(task,arm,names):
    work,ledger=folders(arm)
    hashes=paths(task,arm)
    data=[]
    for case in names or mq.patterns:
        assert case in mq.patterns
        data+=launch(task,arm,case,hashes)
    if not names:save(ledger/'paired.csv',fields,data,task)
if __name__=='__main__':
    task,arm,*names=sys.argv[1:]
    assert task in ('run','audit')
    if names==['prepare']:print('ready',len(paths(task,arm)))
    else:batch_many(task,arm,names)
