"""Freeze one actual producer permutation per panel. Cross helper/component and heap class."""
from indirect_place import *
def frozen(task,job,arm,rev):
    case,ordinal,slot,mask,priv,producer=job
    h,env,e,ref=baseline(job)
    n=len(ref)
    name=f'frozen-{case}-{ordinal}-{slot}-{mask}-{priv}-{producer}-{arm}-{rev}'
    exe=ci.fa/f'linked{priv}'
    folder=dest/name;log=raw/name
    tags=[arm+'-'+m for m in ['base','heap-ymajor','base-copy','heap-xmajor','heap','base-ymajor','heap-copy','base-xmajor']]
    if rev:tags.reverse()
    if task=='run' and not log.exists():
        submit(name,h,'short',tags,exe,ci.model.fm/(h+'.slots'),n,1,8,priv,'input',source,env)
    keys=ci.payload(case,e,slot,ordinal,folder)
    seq=tuple([x&65535 for x in keys]+[0]*(1024-n))
    _,fn=ci.lookup(seq)
    table,groups,vol,(_,_,meta,t,first,post)=bind(fn,provenance=inspect)(name,h,mask,task)
    assert (n,priv,sha(exe),tags,8,1)==tuple(meta[k] for k in ['groups','private','exe','kinds','trials','sets'])
    assert all(meta['env'][k]==v for k,v in env.items())
    data=[];curves={}
    for order in ['atomic','copy','ymajor','xmajor']:
        sorted_keys=order in ['xmajor','ymajor']
        ordered=sorted(keys,key=lambda v:ci.priority(order,v&65535)) if sorted_keys else keys
        result=[]
        for mode in ('base','heap'):
            k=arm+'-'+mode+('' if order=='atomic' else '-'+order)
            p=folder/(k+'.metallib');q=source(h,k)
            assert sha(p)==sha(q)
            a=sections(p);b=sections(q)
            assert all(a[v]==b[v] for v in ('main','prefix','__GPU_METADATA','relocs'))
            if order=='atomic':
                main=first[k];helper=post[k];assert not any(helper)
            else:
                want=struct.pack(f'<{n}I',*ordered)
                prefix=256+4*e*ordinal
                assert (folder/(k+'.keys')).read_bytes()==b'\xa3'*prefix+want+b'\xa3'*(512+128*e-prefix-4*n)
                assert sha(folder/(order+'.metallib'))==sha(ci.samples/(('' if order=='copy' else 'order_')+order+'.metallib'))
                main=post[k];helper=first[k];assert min(helper)>0
            result.append([t[k],main,helper,sha(p),sha(Path(str(p)+'.archive.bin'))])
            curves[order,mode]=[t[k],main,helper]
        a,b=result
        data.append([h,case,ordinal,mask,priv,arm,rev,n,order,*ci.locality([x&65535 for x in ordered]),
                     ci.med(a[0]),ci.med(b[0]),ci.relative(b[0],a[0]),ci.med(a[1]),ci.med(b[1]),ci.relative(b[1],a[1]),
                     ci.med(a[2]),ci.med(b[2]),sum(y<x for x,y in zip(a[0],b[0],strict=True)),
                     ci.relative(a[0],curves['atomic','base'][0]),ci.relative(b[0],curves['atomic','heap'][0]),
                     sha(folder/f'produced-{slot}.bin'),sha(log/'times.csv'),*a[3:],*b[3:]])
    save(log/'pairs.csv',fields,data,task)
    print(name,n,[(r[8],r[13],r[16],r[20]) for r in data],flush=True)
    return data
fields='hash case ordinal mask private arm rev groups order blocks rows before after change main0 main1 main_change helper0 helper1 wins orig_order edit_order input timing lib0 native0 lib1 native1'
def evaluate(task,name,arm,rev,include):
    assert (ci.fa/'linked.mm').read_text()==ci.linked()
    jobs=jobs_for(name);listed('audit',jobs,name)
    data=[]
    for i,job in enumerate(jobs):
        if include and str(i) not in include:continue
        data+=frozen(task,job,arm,rev)
    assert data
    if not include:save(raw/f'frozen-{name}-{arm}-{rev}.csv',fields,data,task)
if __name__=='__main__':
    task,name,arm,rev,*include=sys.argv[1:]
    assert task in ('run','audit') and arm in ('msc','direct') and rev in ['0','1']
    evaluate(task,name,arm,int(rev),include)
