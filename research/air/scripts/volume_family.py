"""Compare the two hint placements vs a second dispatch with a dedicated writer.
Retain prior layout, CPU bounds validation, surfaces and stage timestamps."""
from volume import *
import family_device as f
from functools import lru_cache
if not __debug__:raise RuntimeError("checks required")
def driver():
    return f.model.replace(f.driver(),'bool split=![build isEqualToString:@"msc"] && ![build isEqualToString:@"direct"];',
                           'bool split=[build hasSuffix:@"-slot-voxel"];')
def compile_hosts():
    p=d/'hint.mm';p.write_text(driver())
    for priv in (0,1):
        sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17',f'-DSTUDY_PRIVATE={priv}','-I',f.fa,'-I',root/'rt/src','-framework','Foundation','-framework','Metal',p,'-o',d/f'hint{priv}'],check=True)
def config():
    for h,case,mask,priv in f.panels():
        for route in ['msc','direct']:
            yield h,case,mask,priv,route,0,1,'msc'
def setup(panels=config):
    if not (d/'hint1').is_file():compile_hosts()
    assert (d/'hint.mm').read_text()==driver()
    for h,route in sorted({(h,route) for h,_,_,_,route,*_ in panels()}):
        for k in ['01','11','10']:
            inputs(h,route,k,'build')
    for h,case,mask in sorted({(h,c,m) for h,c,m,*_ in panels()}):
        f.model.observe(h,case,mask,1024,'run')
        table,env=f.authorize(h,case,mask)
        print(h[:4],case,mask,len(table),sum(len(v) for v in table.values()),flush=True)
@lru_cache(None)
def get(h,k):
    route,_,name=k.partition('-')
    if name.startswith('vol'):return inputs(h,route,name[3:],'audit')
    return f.stage(h,k)
def builds(route):
    return ['msc']+([] if route=='msc' else [route])+[route+'-'+k for k in ['vol10','vol01','vol11','slot-voxel']]
@lru_cache(None)
def proof(h,case,mask):
    return f.authorize(h,case,mask)
def compare(h,case,mask,priv,route,rev,sets,order,mode,*,title,kinds,stage=get,rounds=10,host="hint"):
    tag=f'{title}-{h[:4]}-{route}-{case}-{mask}-{priv}-{rev}-{sets}-{order}'
    table,env=proof(h,case,mask)
    if rev:kinds=kinds[::-1]
    exe=d/f'{host}{priv}';layout=f.model.fm/(h+'.slots')
    if mode=='run' and not (r/tag).exists():
        adapted(f.invoke,fa=d,fr=r)(tag,h,case,kinds,exe,layout,1024,sets,rounds,priv,order,stage,env)
    dest,rec,meta,t,first,post=adapted(f.provenance,fa=d,fr=r)(tag)
    assert (meta['hash'],meta['groups'],meta['sets'],meta['trials'],meta['case'],meta['kinds'])==(h,1024,sets,rounds,case,kinds)
    assert meta['exe']==f.sha(exe) and meta['layout']==f.sha(layout) and meta['private']==priv
    assert all(meta['env'][k]==v for k,v in env.items()) and meta['env']['STUDY_LIST']==order
    assert f.sha(dest/(order+'.list'))==f.sha(f.out/'order0-776d-0'/(order+'.list'))
    j=kinds.index('msc')
    gpu=lambda i,l:dest/f'gpu-{i}-{l}.bin'
    old=f'grid-{h[:4]}-{case}-{mask}-{priv}'
    if order=='msc' and (f.fr/old).exists():
        meta0=json.loads((f.fr/old/'meta.json').read_text())
        assert meta0['hash']==h
        idx=meta0['kinds'].index('msc')
        for l in range(281,291):assert f.sha(gpu(j,l))==f.sha(f.fa/old/f'gpu-{idx}-{l}.bin')
    vol=[gpu(j,l).read_bytes() for l in [284,283]]
    hashes=[];results=[]
    for i,k in enumerate(kinds):
        p=dest/(k+'.metallib')
        assert f.sha(p)==f.sha(stage(h,k))
        n=Path(str(p)+'.archive.bin')
        assert n.read_bytes()==info(Path(str(p)+'.archive.obj'))['main']
        split=k.endswith('-slot-voxel')
        if k in ('msc','direct') or split:
            original=f.fa/'pso'/f'{h}-{k.split("-")[0]}-{int(split)}.metallib.archive.bin'
            assert f.sha(original)==f.sha(n)
        eq=0
        for l in range(281,291):
            image=gpu(i,l);same=f.sha(image)==f.sha(gpu(j,l))
            hashes.append([k,l,f.sha(image),image.stat().st_size,int(same)])
            eq+=same
        count=vox=0
        if split:count,vox,_=f.check_spans(dest,k,table,vol,'span6layers')
        else:assert not any(post[k])
        raw=n.read_bytes()
        sites=sum(q.dim=='3' for q in stores(raw))
        wins=sum(a<b for a,b in zip(t[k],t[route]))
        row=[tag,h[:4],case,mask,priv,route,rev,sets,order,k,eq,count,vox,f.med(t[k]),f.med(first[k]),f.med(post[k]),
             f.relative(t[k],t[route]),f.relative(first[k],first[route]),f.relative(t[k],t['msc']),wins,sites,len(raw),f.sha(n)]
        results.append(row)
    f.store_table(rec/'images.csv','build slot sha bytes equal',hashes,mode)
    f.store_table(rec/'scores.csv',cols,results,mode)
    print(tag,[(r[9],r[13],r[16],r[20]) for r in results],flush=True)
    assert all(x[10]==10 for x in results)
    return results
cols='tag h input mask private route rev copies order build exact ranges voxels us producer writer paired stage paired_msc wins sites bytes main'
def run_panels(mode,seq=config,title='grid',variants=builds,**opts):
    assert (d/'hint.mm').read_text()==driver()
    data=[]
    for row in seq():
        data.extend(compare(*row,mode,title=title,kinds=variants(row[4]),**opts))
    f.store_table(r/(title+'.csv'),cols,data,mode)
if __name__=='__main__':
    if sys.argv[1]=='build':setup()
    else:run_panels(sys.argv[1])
