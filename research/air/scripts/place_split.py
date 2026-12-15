"""Apply the placement test after the previous two-pass experiment and validate scratch."""
import place_grid as pg
from place_grid import fd,identity
from place_device import *
work=home/'split';data=out/'split'
for p in (work,data):p.mkdir(exist_ok=True)
def program(h,route,k):return work/h/(route+'-'+k+'.metallib')
def prepare(task):
    items=[]
    for h in fd.family:
        for route in arms:
            p=fd.library(h,route,'audit')
            if task=='run':(work/h).mkdir(exist_ok=True)
            scripts=root/'air/scripts'
            z=json.loads(subprocess.check_output([scripts/'py',scripts/'place_split_ir.py',task,route,p,work/h]))
            for k in modes:
                c,ir,bc=z[k]
                items.append([h,route,k,sha(p),sha(program(h,route,k)),ir,bc,*[c.get(i,{}).get('load',0) for i in ('0','2')]])
            print(h[:4],route,*items[-1][-2:],flush=True)
    save(data/'ir.csv','hash arm mode src lib ir bc heap root',items,task)
def reflect(task):
    provenance=rows(data/'ir.csv')
    files=[program(r['hash'],r['arm'],r['mode']) for r in provenance]
    assert all(sha(f)==r['lib'] for f,r in zip(files,provenance))
    dst=data/'reflection.csv'
    if task=='run' and not dst.exists():
        with dst.open('w') as log,(data/'reflection.log').open('w') as err:
            subprocess.run([fd.fa/'reflect',*files],check=True,stdout=log,stderr=err,timeout=150)
        with (data/'extraction.log').open('w') as log:
            subprocess.run([root/'agx/scripts/extract',*[str(p)+'.archive' for p in files]],stdout=log,check=True)
    items=[]
    for p,r,v in zip(files,provenance,rows(dst),strict=True):
        h,a,k=r['hash'],r['arm'],r['mode']
        assert list(v.values())==[p.name,'1','32','0','4','15','3','1','1','ranges']
        ref=fd.fa/'pso'/f'{h}-{a}-1.metallib'
        prop=examine(p,sections(ref))
        if k=='base':assert all(prop[:4])
        assert sections(p)['main']==ac.u.native_path(p).read_bytes()
        items.append([h,a,k,sha(p),sha(ac.u.native_path(p)),*prop])
    save(data/'native.csv','hash arm mode lib binary same_m same_p same_md same_r main prefix f0 f1 f3 f14 fives md records',items,task)
    print(len(items),'strict producer PSOs with active read-write slot 3')
def stage(h,tag):
    route,k,post=tag.split('-');assert post=='voxel'
    return program(h,route,k)
def bind(f):return FunctionType(f.__code__,dict(f.__globals__,fa=work,fr=data),argdefs=f.__defaults__)
invoke=bind(fd.invoke);validate=bind(fd.provenance)
fields='hash mask private rev copies arm mode base_us alt_us change producer_base producer_alt producer_change writer_base writer_alt writer_change wins source'
def evaluate(h,case,mask,private,task,rev,sets=1):
    assert (h,case,mask,private) in fd.panels()
    table,env=fd.authorize(h,case,mask)
    prior=identity(h,case,mask,private);old=fd.fa/prior
    tag=f'{prior}-{rev}-x{sets}'
    exe=fd.fa/f'grid{private}'
    layout=fd.model.fm/(h+'.slots')
    order=[k+'-voxel' for k in pg.tags][::1-2*rev]
    rec=data/tag
    if task=='run' and not rec.exists():
        invoke(tag,h,case,order,exe,layout,1024,sets,8,private,stagefn=stage,env_add=env)
    folder,d,meta,t,first,post=validate(tag)
    assert d==rec and meta['sets']==sets and meta['trials']==8 and meta['groups']==1024
    assert (meta['kinds'],meta['hash'],meta['private'],meta['case'])==(order,h,private,case)
    assert meta['layout']==sha(layout) and meta['exe']==sha(exe)
    orig=json.loads((fd.fr/prior/'meta.json').read_text())
    assert meta['env']==dict(orig['env'],STUDY_SETS=str(sets))
    assert sha(folder/'msc.list')==sha(old/'msc.list')
    msg=f'family sampler={env["STUDY_COMPARE"]} payload={4096 if fd.model.layout(h)[1] else 0} mask={mask:08x}'
    assert msg in (rec/'run.log').read_text()
    idx=orig['kinds'].index('msc')
    reference={i:sha(old/f'gpu-{idx}-{i}.bin') for i in range(281,291)}
    assert reference=={int(v['slot']):v['sha'] for v in rows(fd.fr/prior/'images.csv') if v['build']=='msc'}
    postref=fd.postfile(old,'msc-slot-voxel')
    expected=sha(old/'msc-slot-voxel.records')
    vol=[(old/f'gpu-{idx}-{i}.bin').read_bytes() for i in (284,283)]
    if rev==0:fd.check_spans(old,'msc-slot-voxel',table,vol,'span6layers')
    checks=[]
    for i,k in enumerate(order):
        p=folder/(k+'.metallib');q=stage(h,k)
        assert sha(p)==sha(q)
        z=sections(p);r=sections(q)
        assert all(z[s]==r[s] for s in ('main','prefix','__GPU_METADATA','relocs'))
        assert len(t[k])==8 and min(post[k])>0 and min(first[k])>0
        assert sha(fd.postfile(folder,k))==sha(postref)
        assert sha(folder/(k+'.records'))==expected
        for x,digest in reference.items():
            image=folder/f'gpu-{i}-{x}.bin'
            assert sha(image)==digest
            checks.append([k,x,digest,image.stat().st_size,sha(p),sha(ac.u.native_path(p)),expected,sha(postref)])
    save(rec/'checked.csv','name slot sha bytes lib main records writer',checks,task)
    comparisons=[]
    for a in arms:
        for k in modes[1:]:
            u=a+'-base-voxel';v=a+'-'+k+'-voxel'
            line=[h,mask,private,rev,sets,a,k]
            for m in [t,first,post]:line.extend([fd.med(m[u]),fd.med(m[v]),fd.relative(m[v],m[u])])
            line.extend([sum(y<x for x,y in zip(t[u],t[v])),sha(rec/'times.csv')])
            comparisons.append(line)
    save(rec/'pairs.csv',fields,comparisons,task)
    print(tag,*[r[9] for r in comparisons],flush=True)
    return comparisons
def screen(task,sets,names):
    assert (fd.fa/'grid.mm').read_text()==fd.driver()
    fd.model.build('audit');reflect('audit')
    results=[]
    for h,case,mask,private in fd.panels():
        if names and h[:4] not in names:continue
        for rev in [0,1]:results+=evaluate(h,case,mask,private,task,rev,sets)
    assert results
    if not names:save(data/f'pairs-x{sets}.csv',fields,results,task)
if __name__=='__main__':
    task,step,*keys=sys.argv[1:]
    if step=='build':prepare(task)
    elif step=='reflect':reflect(task)
    else:screen(task,int(step),keys)
