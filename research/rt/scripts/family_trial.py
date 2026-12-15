"""Bind new producer buffer 3 in a copy of the checked two-stage host."""
from family_reflect import *
from layer_build import prepare, postfile
from depth_replay import timing
from depth_spans import check_spans
def host():
    text=(samples/'span6layers_host.mm').read_text()
    before='h[319]={rows.gpuAddress+guard,0,nbytes};'
    after='assert(!h[319].address && !h[319].resource);'
    old='if(split)[e useResource:lists[l] usage:MTLResourceUsageRead|MTLResourceUsageWrite];'
    assert text.count(old)==text.count(before)==1
    return text.replace(before,after).replace(old,'if(split)[e setBuffer:lists[l] offset:guard atIndex:3];')
def compile_host(label,body):
    p=fa/(label+'.mm');p.write_text(body)
    for private in (0,1):
        sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17',f'-DSTUDY_PRIVATE={private}','-I',fa,'-I',root/'rt/src','-framework','Foundation','-framework','Metal',p,'-o',fa/(label+str(private))],check=True)
def stage(h,kind):
    route,_,sub=kind.partition('-')
    assert sub in ('','slot-voxel')
    if not sub:return lib(h,route)
    return library(h,route,'audit')
def order(reverse):
    result=['msc','msc-slot-voxel','direct','direct-slot-voxel']
    return result[::-1] if reverse else result
def invoke(tag,h,case,kinds,exe,layout,groups,sets,trials,private,listorder='msc',stagefn=stage,env_add=None):
    dest=fa/tag;rec=fr/tag
    assert len(kinds)==len(set(kinds)) and sets in (1,8)
    dest.mkdir();rec.mkdir()
    paths=[]
    for k in kinds:
        p=dest/(k+'.metallib')
        shutil.copyfile(stagefn(h,k),p);paths.append(p)
    prepare(dest,kinds)
    shutil.copyfile(samples/'spans.metallib',dest/'post.metallib')
    m,distance,scale,slope=allcases[case]
    env=dict(STUDY_SETS=str(sets),STUDY_LIST=listorder,STUDY_DISTANCE=str(distance),STUDY_SCALE=str(scale),STUDY_SLOPE=str(slope))
    env.update(env_add or {})
    cmd=list(map(str,[exe,dest,layout,m,groups,trials,*paths]))
    meta=dict(tag=tag,hash=h,case=case,groups=groups,sets=sets,trials=trials,private=private,kinds=kinds,
              config=[distance,scale,slope],cmd=cmd,env=env,exe=sha(exe),layout=sha(layout))
    (rec/'meta.json').write_text(json.dumps(meta,indent=2))
    with (rec/'times.csv').open('w') as f,(rec/'run.log').open('w') as log:
        u=sp.run(cmd,env=dict(os.environ,**env),stdout=f,stderr=log,timeout=120)
    if u.returncode:
        print((rec/'run.log').read_text()[-500:]);u.check_returncode()
    with (rec/'archive.log').open('w') as f:sp.run([root/'agx/scripts/extract',*sorted(dest.glob('*.archive'))],stdout=f,check=True)
def provenance(tag):
    dest=fa/tag;rec=fr/tag
    meta=json.loads((rec/'meta.json').read_text())
    assert meta['exe']==sha(Path(meta['cmd'][0])) and meta['layout']==sha(Path(meta['cmd'][2]))
    assert meta['tag']==tag and tuple(meta['config'])==allcases[meta['case']][1:]
    t=timing(meta,rec)
    first=defaultdict(list);post=defaultdict(list)
    for r in read(rec/'times.csv'):
        a,b,u,v,x,y,z,w=map(int,(r[k] for k in 'c0 c1 g0 g1 first0 first1 next0 next1'.split()))
        assert u==a<=x<y<=v==b and b-a<=int(r['wall'])
        if z:assert x<=z<w<=v and y<=w
        else:assert w==0
        cost=y-x+w-z-(max(0,y-z) if z else 0)
        assert cost<=1010*float(r['us'])*meta['sets']
        if int(r['trial']):
            k=meta['kinds'][int(r['index'])]
            first[k].append((y-x)*1e-3/meta['sets'])
            post[k].append((w-z)*1e-3/meta['sets'])
    return dest,rec,meta,t,first,post
def relative(x,y):return round(statistics.median(100*(a/b-1) for a,b in zip(x,y,strict=True)),3)
def med(x):return round(statistics.median(x),4)
def check(tag,table,mode,old=None):
    dest,rec,meta,t,first,post=provenance(tag)
    kinds=meta['kinds'];h=meta['hash'];j=kinds.index('msc')
    gpu=lambda i,l:dest/f'gpu-{i}-{l}.bin'
    if old:
        older=json.loads((stats/old/'meta.json').read_text())
        assert older['hash']==h and older['case']==meta['case']
        assert older['private']==meta['private'] and older['env']==meta['env']
        idx=older['kinds'].index('msc')
        for l in range(281,291):assert sha(gpu(j,l))==sha(samples/old/f'gpu-{idx}-{l}.bin')
    vol=[gpu(j,l).read_bytes() for l in [284,283]]
    hashes=[];results=[]
    for i,k in enumerate(kinds):
        route=k.split('-')[0]
        p=dest/(k+'.metallib')
        assert sha(p)==sha(stage(h,k))
        n=Path(str(p)+'.archive.bin')
        original=fa/'pso'/f'{h}-{route}-{int("-" in k)}.metallib.archive.bin'
        assert sha(original)==sha(n)
        eq=0
        for l in range(281,291):
            image=gpu(i,l);same=sha(image)==sha(gpu(j,l))
            hashes.append([k,l,sha(image),image.stat().st_size,int(same)])
            eq+=same
        count=vox=0
        if '-' in k:
            if old:assert sha(dest/(k+'.records'))==sha(samples/old/(route+'-reg-voxel.records'))
            count,vox,_=check_spans(dest,k,table,vol,'span6layers')
        results.append([tag,h,meta['case'],meta['private'],k,eq,count,vox,med(t[k]),med(first[k]),med(post[k]),
                        relative(t[k],t[route]),relative(t[k],t['msc']),sha(n),sha(postfile(dest,k))])
    store_table(rec/'images.csv','build slot sha bytes equal',hashes,mode)
    store_table(rec/'scores.csv','tag hash case private build equal ranges voxels us producer consumer paired_path paired_msc native post',results,mode)
    print(tag,[(r[4],r[5],r[6],r[8],r[11]) for r in results],flush=True)
    assert all(x[5]==10 for x in results)
    return results
def repeat(mode):
    assert (fa/'slot.mm').read_text()==host()
    for h,case,priv in ((g,'curve',0),(other,'mix',1)):
        tag='abi-'+case
        table,_=events(h,case)
        if mode=='run' and not (fr/tag).exists():
            invoke(tag,h,case,order(priv),fa/f'slot{priv}',a/(h+'.slots'),1024,1,8,priv)
        check(tag,table,mode,'once-'+case)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':compile_host('slot',host())
        else:repeat(arg)
