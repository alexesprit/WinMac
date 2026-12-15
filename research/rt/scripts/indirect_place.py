"""Run fresh classifier -> optional X-major order -> indirect Gather on the same tile set."""
from pathlib import Path
import sys,struct,re,json,hashlib
from types import FunctionType
from statistics import median
import class_indirect as ci
sys.path.insert(1,str(ci.root/'air/scripts'))
from place_panel import library,sections
raw=ci.root/'rt/raw/placement';dest=ci.root/'rt/artifacts/placement'
for p in (dest,raw):p.mkdir(exist_ok=True)
sha,read,save=ci.sha,ci.read,ci.store_table
def bind(fn,**kwargs):
    return FunctionType(fn.__code__,dict(fn.__globals__,**kwargs),argdefs=fn.__defaults__)
submit=bind(ci.invoke,fa=dest,fr=raw,prepare=ci.setup)
inspect=bind(ci.provenance,fa=dest,fr=raw)
def family():
    for h,_,mask,priv in ci.panels():
        i=ci.allclasses.index(h)
        yield ('only'+str(i),i,280,mask,priv,'msc')
def source(h,tag):
    arm,k,*_=tag.split('-')
    return library(h,arm,'heap' if k=='clone' else k)
def baseline(job):
    case,i,slot,mask,priv,producer=job
    h=ci.allclasses[i];assert h in ci.family
    env,extent=ci.config(h,case,i,slot,producer)
    ref=list(ci.c.lists(ci.c.ca/case,extent,slot))[i][1]
    n=len(ref)
    assert 0<n<=1024 and len(set(x&65535 for x in ref))==n
    assert all((v&255)<32 and (v>>8&255)<32 for v in ref)
    if case.startswith('only'):
        assert sorted(v&65535 for v in ref)==[x+256*y for y in range(32) for x in range(32)]
    _,values,_=ci.sources(h,mask)
    env.update(values)
    return h,env,extent,ref
def listed(task,jobs,name):
    assert (ci.fa/'indirect.mm').read_text()==ci.dynamic()
    records=[]
    for job in jobs:
        h,env,e,ref=baseline(job)
        f=Path(env['CL_PSO'])
        records.append([h,*job,e,len(ref),sha(f),sha(ci.fa/('indirect'+str(job[4]))),sha(ci.model.fm/(h+'.slots')),
                        hashlib.sha256(struct.pack('<%dI'%len(ref),*sorted(ref))).hexdigest()])
    save(raw/(name+'-check.csv'),'hash case ordinal slot mask private classify extent entries classifier exe layout membership',records,task)
def labels(arm,rev):
    tags=[arm+'-'+k for k in ['stock','heap','base-xmajor','clone-xmajor','base','clone','stock-xmajor','heap-xmajor']]
    return tags[::-1] if rev else tags
def verify_stream(folder,log,tags,exp,extent,ordinal,task):
    times=read(log/'times.csv')
    headers=re.findall(r'^appended (\d+) (\d+) (\d+) (\d+)$',(log/'run.log').read_text(),re.M)
    stream=(folder/'stream.bin').read_bytes()
    n=len(exp)
    assert len(headers)==len(times)==9*len(tags) and len(stream)==4*n*len(times)
    expected=sorted(exp)
    metrics=[]
    for pos,(line,t) in enumerate(zip(headers,times)):
        tr,i,lo,hi=map(int,line)
        assert int(t['index'])==i and int(t['trial'])==tr
        tag=tags[i];sorted_keys=tag.endswith('-xmajor')
        assert int(t['g0'])<=lo<hi<=int(t['g1']) and lo<=int(t['first0']) and hi<=int(t['first1'])
        blob=stream[pos*n*4:(pos+1)*n*4]
        keys=struct.unpack(f'<{n}I',blob)
        assert sorted(keys)==expected
        order=sorted(keys,key=lambda v:ci.priority('xmajor',v&65535)) if sorted_keys else keys
        if tr==0 and sorted_keys:
            prefix=256+4*extent*ordinal
            assert (folder/(tag+'.keys')).read_bytes()==b'\xa3'*prefix+struct.pack(f'<{n}I',*order)+b'\xa3'*(512+128*extent-prefix-4*n)
        metrics.append([tr,tag,lo,hi,round((hi-lo)*1e-3,4),*ci.locality([v&65535 for v in keys]),
                        *ci.locality([v&65535 for v in order]),hashlib.sha256(blob).hexdigest()])
    save(log/'lists.csv','trial label begin end classify blocks rows used_blocks used_rows sha',metrics,task)
    return metrics
def run(task,job,arm,rev):
    case,ordinal,slot,mask,priv,producer=job
    h,env,e,ref=baseline(job)
    n=len(ref)
    label=f'{case}-{ordinal}-{slot}-{mask}-{priv}-{producer}-{arm}-{rev}'
    exe=ci.fa/f'indirect{priv}'
    folder=dest/label;log=raw/label
    tags=labels(arm,rev)
    if task=='run' and not log.exists():
        submit(label,h,'short',tags,exe,ci.model.fm/(h+'.slots'),n,1,8,priv,'input',source,env)
    keys=ci.payload(case,e,slot,ordinal,folder)
    seq=tuple([x&65535 for x in keys]+[0]*(1024-n))
    _,fn=ci.lookup(seq)
    table,groups,vol,(_,_,meta,t,first,post)=bind(fn,provenance=inspect)(label,h,mask,task)
    assert (n,priv,sha(exe),tags,8,1)==tuple(meta[k] for k in ['groups','private','exe','kinds','trials','sets'])
    assert all(meta['env'][k]==v for k,v in env.items())
    metrics=verify_stream(folder,log,tags,ref,e,ordinal,task)
    evidence=[]
    for tag in tags:
        p=folder/(tag+'.metallib');q=source(h,tag)
        assert sha(p)==sha(q)
        one=sections(p);two=sections(q)
        assert all(one[k]==two[k] for k in ['main','prefix','__GPU_METADATA','relocs'])
        assert (min(post[tag])>0)==tag.endswith('-xmajor')
        evidence.append([tag,sha(q),hashlib.sha256(two['main']).hexdigest(),sha(Path(str(p)+'.archive')),len(set(v[-1] for v in metrics if v[1]==tag and v[0]))])
    assert sha(folder/'xmajor.metallib')==sha(ci.samples/'order_xmajor.metallib')
    save(log/'native.csv','tag lib main archive permutations',evidence,task)
    data=score(job,arm,rev,n,t,first,post,metrics,log)
    save(log/'pairs.csv',fields,data,task)
    print(label,n,*[(r[10],r[11],r[14]) for r in data if r[11]=='heap-change'],flush=True)
    return data
fields='hash case ordinal slot mask private classifier arm rev groups order test before after change wins before_main after_main main_change classify helper abs_low abs_high elapsed lists'
def mean2(x,y):return [(a+b)/2 for a,b in zip(x,y,strict=True)]
def score(job,arm,rev,n,t,first,post,metrics,log):
    data=[]
    for label in ['atomic','xmajor']:
        suffix='' if label=='atomic' else '-xmajor'
        tags=[arm+'-'+k+suffix for k in ['stock','base','heap','clone']]
        total,main,cost,helper={},{},{},{}
        for k,z in zip(['a','b','c','d'],tags):
            total[k]=t[z]
            cost[k]=[v[4] for v in metrics if v[0]>0 and v[1]==z]
            main[k]=first[z] if not suffix else post[z]
            helper[k]=[0]*8 if not suffix else first[z]
            assert len(total[k])==len(main[k])==len(cost[k])==len(helper[k])==8
        for m in (total,main,cost,helper):
            m['org']=mean2(m['a'],m['b']);m['alt']=mean2(m['c'],m['d'])
        for name,l,r in [('same-original','a','b'),('same-heap','c','d'),('heap-change','org','alt')]:
            v=[100*(y/x-1) for x,y in zip(total[l],total[r])]
            data.append([ci.allclasses[job[1]],*job,arm,rev,n,label,name,ci.med(total[l]),ci.med(total[r]),
                         ci.relative(total[r],total[l]),sum(x<0 for x in v),ci.med(main[l]),ci.med(main[r]),ci.relative(main[r],main[l]),
                         ci.med(cost[r]),ci.med(helper[r]),min(v),max(v),sha(log/'times.csv'),sha(dest/log.name/'stream.bin')])
    return data
def jobs_for(name):
    if name=='full':return list(family())
    if name=='part':return [job[:6] for job in ci.jobs[4:]]
    raise ValueError(name)
def batch(task,name,arm,rev,include):
    jobs=jobs_for(name)
    listed('audit',jobs,name)
    data=[]
    for j,job in enumerate(jobs):
        if include and str(j) not in include:continue
        data+=run(task,job,arm,rev)
    assert data
    if not include:save(raw/f'{name}-{arm}-{rev}.csv',fields,data,task)
if __name__=='__main__':
    mode,name,arm,*opts=sys.argv[1:]
    assert mode in ('run','audit')
    if arm=='prepare':listed(mode,jobs_for(name),name)
    else:
        assert arm in ('msc','direct') and opts[0] in ('0','1')
        batch(mode,name,arm,int(opts[0]),opts[1:])
