"""Measure and verify variable intervals without reusing zero-start references."""
from depth_tail import *
def stage(h,k,plan):
    route,_,kind=k.partition('-')
    if not kind or kind=='clear':return lib(h,route)
    if kind=='tail' and plan=='tail':return assemble(h,route,'audit')
    if kind=='emit' and plan=='tail':return path(h,route,kind)
    from depth_spans import source_for
    return source_for(h,route,kind,plan,'audit')
def devices(plan,priv):
    return samples/f'{plan}_host{priv}',samples/(plan+'.metallib')
def launch(tag,h,case,plan,priv,order,sets,trials,kinds):
    assert sets in (1,8) and trials>0 and 'msc' in kinds and len(kinds)==len(set(kinds))
    events(h,case)
    m,distance,scale,slope=allcases[case]
    dest=samples/tag;rec=stats/tag;dest.mkdir();rec.mkdir()
    exe,post=devices(plan,priv)
    shutil.copyfile(post,dest/'post.metallib')
    if plan.endswith("layers"):
        from layer_build import prepare
        prepare(dest,kinds)
    paths=[]
    for k in kinds:
        p=dest/(k+'.metallib')
        shutil.copyfile(stage(h,k,plan),p);paths.append(str(p))
    layout=a/(h+'.slots')
    cmd=list(map(str,[exe,dest,layout,m,1024,trials,*paths]))
    key='msc'+('' if order=='row' else '-'+order)
    env=dict(STUDY_SETS=str(sets),STUDY_DISTANCE=str(distance),STUDY_SCALE=str(scale),STUDY_SLOPE=str(slope),STUDY_LIST=key)
    obj=dict(tag=tag,hash=h,case=case,plan=plan,private=priv,order=order,sets=sets,trials=trials,kinds=kinds,
        mode=m,config=[distance,scale,slope],cmd=cmd,env=env,exe=sha(exe),post=sha(post),layout=sha(layout))
    (rec/'meta.json').write_text(json.dumps(obj,indent=2))
    with (rec/'times.csv').open('w') as f,(rec/'run.log').open('w') as log:
        u=sp.run(cmd,env=dict(os.environ,**env),stdout=f,stderr=log,timeout=120)
    if u.returncode:
        print((rec/'run.log').read_text()[-550:]);u.check_returncode()
    with (rec/'archive.log').open('w') as f:
        sp.run([root/'agx/scripts/extract',*sorted(dest.glob('*.archive'))],stdout=f,check=True)
def timing(meta,rec):
    msg=(rec/'run.log').read_text();clock=read(rec/'times.csv');kinds=meta['kinds']
    priv=meta['private'];sets=meta['sets'];trials=meta['trials'];n=len(kinds)
    assert msg.count('width=32 shared=0')==n and f'private {priv} copies {sets}' in msg
    bits=struct.unpack('3I',struct.pack('3f',*meta['config']))
    assert ('config %08x %08x %08x'%bits) in msg
    assert len(clock)==(trials+1)*n
    prevend=0;ts={k:[] for k in kinds}
    for i,v in enumerate(clock):
        u=(i//n+i%n)%n
        assert i//n==int(v['trial']) and int(v['index'])==u
        t0,t1,dur=map(float,[v['begin'],v['end'],v['us']])
        assert prevend<=t0<t1 and (t1-t0)*1e9<1.02*int(v['wall'])
        assert abs(dur-(t1-t0)*1e6/sets)<1e-4
        prevend=t1
        if i//n:ts[kinds[u]].append(dur)
    return ts
def tailcheck(dest,k,table,vol):
    raw=(dest/(k+'.records')).read_bytes()
    assert len(raw)==116*32*48
    sent=bad=vox=err=0
    for xy in range(116*32):
        u=raw[xy*48:(xy+1)*48]
        pos=xy%86,xy//86
        last=table.get(pos,[])
        if last and last[-1][0] and not k.endswith('-clear'):
            _,lo,hi,cut=last[-1]
            expected=cut>=0 and (k.endswith('-tail') or lo==0)
        else:expected=False
        if not any(u):
            bad+=int(expected)
            continue
        sent+=1
        x,y,z,first=struct.unpack_from('4I',u)
        assert (x,y)==pos and x<85 and y<42 and 1<=first<=68
        bad+=int(not expected or (first-1,z)!=(lo,cut))
        vox+=69-first
        for i in range(first-1,68):
            off=16*(xy+86*43*i)
            wantA=u[16:32]
            wantB=u[32:44]+struct.pack('<f',float(i<=z))
            err+=int(vol[0][off:off+16]!=wantA or vol[1][off:off+16]!=wantB)
    assert err==0,(k,err)
    return sent,vox,bad
def store_table(f,header,rows,mode):
    vals=[header.split()]+[list(map(str,q)) for q in rows]
    if mode=='audit':assert vals==list(csv.reader(f.open()))
    else:
        with f.open('w') as stream:csv.writer(stream).writerows(vals)
def score(tag,mode):
    rec=stats/tag;dest=samples/tag
    meta=json.loads((rec/'meta.json').read_text())
    h=meta['hash'];case=meta['case'];plan=meta['plan'];priv=meta['private'];sets=meta['sets']
    kinds=meta['kinds'];idx=kinds.index('msc');m=meta['mode']
    assert (m,*meta['config'])==allcases[case]
    table,counts=events(h,case)
    exe,post=devices(plan,priv)
    assert sha(exe)==meta['exe'] and sha(post)==meta['post']==sha(dest/'post.metallib')
    assert meta['layout']==sha(a/(h+'.slots'))
    key=meta['env']['STUDY_LIST']+'.list'
    assert (dest/key).read_bytes()==(out/'order0-776d-0'/key).read_bytes()
    ts=timing(meta,rec)
    original,j=prev(h,m)
    items=[];summary=[];med=statistics.median
    stock=[dest/f'gpu-{idx}-{i}.bin' for i in range(281,291)]
    for slot,f in enumerate(stock,281):
        if slot not in (283,284) or case=='base':assert sha(f)==sha(original/f'gpu-{j}-{slot}.bin'),(slot,case)
    vol=[stock[3].read_bytes(),stock[2].read_bytes()]
    for i,k in enumerate(kinds):
        route,_,kind=k.partition('-')
        p=dest/(k+'.metallib');main=Path(str(p)+'.archive.bin')
        assert sha(p)==sha(stage(h,k,plan))
        if not kind or kind=='clear':assert sha(main)==sha(Path(str(lib(h,route))+'.archive.bin'))
        eq=0
        for slot,f in enumerate(stock,281):
            u=dest/f'gpu-{i}-{slot}.bin'
            same=sha(f)==sha(u);eq+=same
            items.append([k,slot,u.stat().st_size,int(same),sha(u),sha(f)])
        if not kind:sent=vox=bad=0
        elif plan=='tail':sent,vox,bad=tailcheck(dest,k,table,vol)
        else:
            from depth_spans import check_spans
            sent,vox,bad=check_spans(dest,k,table,vol,plan)
        us=round(med(ts[k]),4)
        pair=round(med(100*(u/v-1) for u,v in zip(ts[k],ts['msc'])),3)
        postbin=dest/'post.metallib.archive.bin'
        if plan.endswith('layers'):
            from layer_build import postfile
            postbin=postfile(dest,k)
        summary.append([tag,h,case,m,priv,meta['order'],sets,plan,k,eq,sent,vox,bad,len(ts[k]),us,pair,sha(main),sha(postbin)])
    store_table(rec/'scores.csv','tag hash case mode private order sets plan build equal sent voxels host_diffs trials us paired_pct main post',summary,mode)
    store_table(rec/'images.csv','build slot bytes equal sha reference',items,mode)
    print(tag,[(r[8],*r[9:13],r[14],r[15]) for r in summary],flush=True)
    assert all(t[9]==10 for t in summary)
    return summary
def job(line):
    tag,short,case,plan,priv,order,sets,n,*kinds=line.split()
    launch(tag,{q[:4]:q for q in (g,other)}[short],case,plan,int(priv),order,int(sets),int(n),kinds)
    score(tag,'run')
if __name__=='__main__':
    if sys.argv[1]=='run':job(' '.join(sys.argv[2:]))
    else:
        for tag in sys.argv[2:]:score(tag,sys.argv[1])
