"""All four immutable table layouts for both routes on the same one-grid commands."""
from place_device import *
import family_device as fd
space=home/'grids';ledger=out/'grids'
for p in [space,ledger]:p.mkdir(exist_ok=True)
tags=[a+'-'+t for a in arms for t in modes]
def build(task):
    src=fd.driver()
    assert (fd.fa/'grid.mm').read_text()==src
    gate='bool split=![build isEqualToString:@"msc"] && ![build isEqualToString:@"direct"];'
    assert src.count(gate)==1
    src=src.replace(gate,'bool split=false;')
    path=space/'grid.mm'
    hashes=[]
    for private in (0,1):
        f=space/('grid'+str(private))
        if task=='run' and not f.exists():
            path.write_text(src)
            subprocess.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17',f'-DSTUDY_PRIVATE={private}',
                            '-I',fd.fa,'-I',root/'rt/src','-framework','Foundation','-framework','Metal',path,'-o',f],check=True)
        assert path.read_text()==src
        hashes.append([private,sha(path),sha(f),sha(fd.fa/'model/wide.hpp'),sha(root/'replay/src/archive.h')])
    save(ledger/'build.csv','private source executable inputs archive_header',hashes,task)
def stage(h,name):
    return library(h,*name.split('-'))
def bind(f):return FunctionType(f.__code__,dict(f.__globals__,fa=space,fr=ledger),argdefs=f.__defaults__)
invoke=bind(fd.invoke);validate=bind(fd.provenance)
def identity(h,case,mask,private):return f'grid-{h[:4]}-{case}-{mask}-{private}'
def checked(h,case,mask,private,task,rev,trials,sets,variant,labels,select):
    assert (h,case,mask,private) in list(fd.panels())
    _,env=fd.authorize(h,case,mask)
    prior=identity(h,case,mask,private)
    tag=f'{prior}-{rev}'+variant
    exe=space/f'grid{private}'
    layout=fd.model.fm/(h+'.slots')
    order=labels[::1-2*rev]
    rec=ledger/tag
    if task=='run' and not rec.exists():
        invoke(tag,h,case,order,exe,layout,1024,sets,trials,private,stagefn=select,env_add=env)
    folder,d,meta,t,first,post=validate(tag)
    assert d==rec and meta['sets']==sets and meta['trials']==trials and meta['groups']==1024
    assert (meta['kinds'],meta['hash'],meta['private'],meta['case'])==(order,h,private,case)
    assert meta['layout']==sha(layout) and meta['exe']==sha(exe)
    orig=json.loads((fd.fr/prior/'meta.json').read_text())
    assert meta['env']==dict(orig['env'],STUDY_SETS=str(sets))
    assert sha(folder/'msc.list')==sha(fd.fa/prior/'msc.list')
    msg=f'family sampler={env["STUDY_COMPARE"]} payload={4096 if fd.model.layout(h)[1] else 0} mask={mask:08x}'
    assert msg in (rec/'run.log').read_text()
    old={int(v['slot']):v['sha'] for v in rows(fd.fr/prior/'images.csv') if v['build']=='msc'}
    assert len(old)==10
    checks=[]
    for i,k in enumerate(order):
        p=folder/(k+'.metallib');q=select(h,k)
        assert sha(p)==sha(q)
        z=sections(p);r=sections(q)
        assert all(z[s]==r[s] for s in ('main','prefix','__GPU_METADATA','relocs'))
        assert len(t[k])==trials and not any(post[k]) and min(first[k])>0
        for x,digest in old.items():
            s=folder/f'gpu-{i}-{x}.bin'
            assert sha(s)==digest==sha(fd.fa/prior/f'gpu-{orig["kinds"].index("msc")}-{x}.bin')
            checks.append([k,x,sha(s),s.stat().st_size,sha(p),sha(ac.u.native_path(p))])
    save(rec/'checked.csv','name slot output length lib main',checks,task)
    return t,first,rec,tag
def results(h,case,mask,private,task,rev,trials=8,sets=1,variant=''):
    t,first,rec,tag=checked(h,case,mask,private,task,rev,trials,sets,variant,tags,stage)
    comparisons=[]
    for a in arms:
        for i,j in [('base','heap'),('base','root'),('base','both'),('root','both'),('heap','both')]:
            u=a+'-'+i;v=a+'-'+j
            changes=[100*(y/x-1) for x,y in zip(t[u],t[v],strict=True)]
            comparisons.append([h,mask,private,rev,sets,a,i,j,fd.med(t[u]),fd.med(t[v]),fd.relative(t[v],t[u]),
                                fd.relative(first[v],first[u]),sum(s<0 for s in changes),min(changes),max(changes),sha(rec/'times.csv')])
    save(rec/'pairs.csv',fields,comparisons,task)
    print(tag,*[r[10] for r in comparisons if r[6]=='base'],flush=True)
    return comparisons
fields='hash mask private reverse copies arm before after us_before us_after change stage wins worst_low worst_high trace'
def panel(task,keys,sets=1):
    build('audit');fd.model.build('audit')
    data=[]
    variant='' if sets==1 else '-x'+str(sets)
    for h,case,mask,private in fd.panels():
        if keys and h[:4] not in keys:continue
        for rev in [0,1]:data+=results(h,case,mask,private,task,rev,sets=sets,variant=variant)
    assert data
    if not keys:save(ledger/('pairs'+variant+'.csv'),fields,data,task)
if __name__=='__main__':
    task,step,*keys=sys.argv[1:]
    if step=='build':build(task)
    else:panel(task,keys,int(step))
