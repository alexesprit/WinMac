"""Archive already specialized PSOs and look them up by descriptor in a second process."""
from fc_archive import *
from statistics import median
out4=fc/'metal4';log4=logs/'metal4'
runner4=fc/'four4'
keys4=list(range(-1,4))
paired=[(k,k) for k in keys4]
def build4(task):
    if task=='run':
        for p in [out4,log4]:p.mkdir(exist_ok=True)
        if not runner4.exists():
            sp.run(['xcrun','clang','-mmacosx-version-min=26.0','-Wall','-Wextra','-O2','-fobjc-arc',
                    src/'fc_four.m','-framework','Metal','-framework','Foundation','-o',runner4],check=True)
    save(log4/'host.csv','source header host',[[sha(p)for p in [src/'fc_four.m',src/'fc_four.h',runner4]]],task)
def assets4(task,name,paths):
    save(log4/(name+'.assets.csv'),'name sha',[[p.relative_to(root),sha(p)]for p in paths],task)
def record(task,name,cmd,expected=0):
    cmd=[str(v)for v in cmd]
    info=log4/(name+'.json')
    meta={'command':cmd,'exe':sha(Path(cmd[0])),'result':expected}
    path=log4/(name+'.csv');log=log4/(name+'.log')
    if task=='run' and not info.exists():
        with path.open('x')as f,log.open('x')as e:
            ret=sp.run(cmd,stdout=f,stderr=e,timeout=150)
        if ret.returncode!=expected:print(log.read_text()[-480:])
        assert ret.returncode==expected
        assign(task,info,json.dumps(meta))
    assign('audit',info,json.dumps(meta))
    return path
def desc(task,name,operation,p,prefix,shape,requests,hits,output=None):
    folder=output or out4/name
    if task=='run':folder.mkdir(exist_ok=True)
    cmd=[runner4,operation,p,prefix,folder,*shape,*['%d:%d'%pair for pair in requests]]
    path=record(task,name,cmd)
    data=rows(path)
    assert [(int(row['key']),int(row['slot'])) for row in data]==requests
    assert len(hits)==len(data)
    files=[path,p]
    for i,((k,j),r,hit) in enumerate(zip(requests,data,hits,strict=True)):
        archive=Path(str(prefix)+str(j)+'.archive')
        if operation=='script':
            fn=Path(str(archive)+'.script')
            files.append(fn)
            check_script(p,fn,shape,[idx for idx,_ in requests[:i+1]])
        else:files.append(archive)
        assert int(r['index'])==i and int(r['hit'])==int(hit),(name,k,j,r)
        if hit:
            assert (r['simd'],r['tg'],r['error'])==('32','0','0')
            if not shape[0]:
                q=folder/f'test{i}.out';ref=fc/'init'/f'case{k}.out'
                assert r['bad']=='0' and q.read_bytes()==ref.read_bytes()
                files.extend([q,ref])
        else:assert int(r['error'])==5 and r['bad']=='-1'
    assets4(task,name,sorted(set(files)))
    trial=[int(r['create_ns']) for r in data if r['hit']=='1']
    print(name,len(trial),'of',len(hits),'first us',round(trial[0]/1000,2),
          'next us',round(median(trial[1:])/1000,2),flush=True)
    return data
def check_script(p,fn,shape,requested):
    x=json.loads(fn.read_text())
    label,=x['libraries']
    assert Path(label['path']).resolve()==p.resolve()
    desc=x['function_descriptors']
    base,=desc['library_function_descriptors']
    assert base['library']==label['label']
    nums={}
    for f in desc['specialized_function_descriptors']:
        assert f['function_descriptor']=='fnd:'+base['label']
        b=-1
        if 'constant_values' in f:
            v,=f['constant_values']
            assert v['id_type']=='FunctionConstantIndex' and v['id']['data']==42 and v['value_type']=='ConstantUInt'
            b=int(v['value']['data'])
        nums['fnd:'+f['label']]=b
    entries=x['pipeline_descriptors']['compute_pipeline_descriptors']
    for item in entries:
        assert item['required_threads_per_threadgroup']==shape
        if shape[0]:assert item['max_total_threads_per_threadgroup']==shape[0]*shape[1]*shape[2]
    assert sorted(nums[d['compute_function_descriptor']] for d in entries)==sorted(requested)
def offline(task,name,p,scr,q):
    target=q.with_suffix('.mtl4-json')
    assign(task,target,scr.read_bytes())
    cmd=[lp.metal().with_name('metal-tt'),'-target','air64-apple-macosx26.6','-arch','applegpu_g17s',
         '-pack-metallibs','-pack-scripts','-disable-disk-cache','-verbose',target,p,'-o',q]
    record(task,name,cmd)
    assets4(task,name,[p,scr,target,q])
    print(name,q.stat().st_size,flush=True)
def directory(task,p):
    d=out4/p.stem
    if task=='run':d.mkdir(exist_ok=True)
    return d
def issue(task,phase,p,shape,keys=keys4):
    d=directory(task,p);name=p.stem+'-'+phase
    pairs=[(b,b)for b in keys]
    ok=[True]*len(keys)
    if phase in ('binary','script'):
        return desc(task,name,phase,p,d/'case',shape,pairs,ok)
    if phase=='load':
        cross=[(j,k)for j in keys for k in keys if j!=k]
        return desc(task,name,'read',p,d/'case',shape,pairs+cross,ok+[False]*len(cross))
    if phase=='offline':
        return offline(task,name,p,d/('case'+str(keys[-1])+'.archive.script'),d/'pack0.archive')
    if phase=='deploy':
        high=max(keys)+1
        return desc(task,name,'read',p,d/'pack',shape,[(k,0)for k in keys+[high,high+1]],ok+[False,False])
    raise ValueError(phase)
if __name__=='__main__':
    task,phase,*ids=sys.argv[1:]
    assert task in ('audit','run')
    if task=='run' and phase!='offline':held=mx.combo.lock()
    build4(task)
    if ids==['init']:
        issue(task,phase,fc/'init.metallib',[0,0,0])
    else:
        for h in mx.subset(ids):
            for st in mx.compilers:
                issue(task,phase,filename(h,st,0),[8,4,1])
