"""Exercise out-of-order and overlapping writes on known-bounded synthetic
resources. Intentionally expand the final range to [0,68) in every build.
"""
from queue_promote import *
from depth_replay import timing
from layer_build import prepare
from depth_spans import check_spans
def edit(c,text):
    m=one(text,r'^  '+c.initial+r' = select i1 %\w+, i32 0, i32 %\w+$')
    return text.replace(m,'  '+c.initial+' = add i32 0, 0')
def names(n):
    if n==1:return ['msc','msc-all','msc-broken','direct-all','direct-broken']
    return ['msc','msc-all','msc-voxel','direct-voxel','msc-walk','msc-pick']
def artifact(k,n,mode):
    route,_,kind=k.partition('-')
    stage='original' if not kind else 'ignore' if kind=='broken' else 'guard'
    c=Column(source(g,route))
    s=c.s if not kind else rewrite(c,route,n)
    s=edit(c,s)
    if stage=='ignore':
        s,count=re.subn(r'^  store i32 %(before|after)\.update, .*\n','',s,flags=re.M)
        assert count==2
    return encode(g,route,f'overwrite-{n}-{stage}',s,mode)
def run(n):
    allintervals,_=events(g,'high')
    assert all(r[-1][0] and r[-1][1]>0 for r in allintervals.values())
    name='overlap'+str(n);folder=qdir/name;log=qlog/name
    folder.mkdir();log.mkdir()
    exe=samples/('span1_host0' if n==1 else 'span6layers_host0')
    prepare(folder,names(n));shutil.copy2(samples/'spans.metallib',folder/'post.metallib')
    paths=[]
    for k in names(n):
        p=folder/(k+'.metallib');shutil.copy2(artifact(k,n,'audit'),p);paths.append(p)
    config=allcases['high']
    cmd=list(map(str,[exe,folder,a/(g+'.slots'),config[0],1024,1,*paths]))
    env=dict(STUDY_SETS='1',STUDY_LIST='msc',STUDY_DISTANCE=str(config[1]),STUDY_SCALE=str(config[2]),STUDY_SLOPE=str(config[3]))
    meta=dict(cmd=cmd,exe=sha(exe),env=env,kinds=names(n),sets=1,trials=1,private=0,config=list(config[1:]))
    (log/'meta.json').write_text(json.dumps(meta,indent=2))
    with (log/'run.log').open('w') as e,(log/'times.csv').open('w') as f:
        sp.run(cmd,stdout=f,stderr=e,env=dict(os.environ,**env),check=True,timeout=60)
    with (log/'archive.log').open('w') as f:
        sp.run([root/'agx/scripts/extract',*sorted(folder.glob('*.archive'))],stdout=f,check=True)
def old():
    meta=json.loads((stats/'t-high/meta.json').read_text())
    assert meta['case']=='high' and meta['hash']==g
    i=meta['kinds'].index('msc')
    return [(samples/'t-high'/f'gpu-{i}-{slot}.bin').read_bytes() for slot in (284,283)]
def check(n,mode):
    name='overlap'+str(n);folder=qdir/name;log=qlog/name
    meta=json.loads((log/'meta.json').read_text())
    assert meta['exe']==sha(Path(meta['cmd'][0]))
    timing(meta,log)
    ref=old();table,_=events(g,'high')
    stamp=sum(x[-1][1] for x in table.values())
    assert stamp==172105
    expect=[bytearray(x) for x in ref]
    for (x,y),events_ in table.items():
        loop,lo,hi,cut=events_[-1];i=86*y+x
        assert loop and lo>0 and hi==68
        for j,s in enumerate(ref):
            off=16*(86*43*lo+i)
            rgb=s[off:off+12]
            for z in range(68):
                p=16*(i+z*86*43)
                expect[j][p:p+16]=rgb+struct.pack('f',float(j and z<=cut))
    results=[]
    orig,order=prev(g,3)
    for i,k in enumerate(names(n)):
        assert sha(artifact(k,n,'audit'))==sha(folder/(k+'.metallib'))
        for slot in [281,282,285,286,287,288,289,290]:
            assert sha(folder/f'gpu-{i}-{slot}.bin')==sha(orig/f'gpu-{order}-{slot}.bin')
        raw=[(folder/f'gpu-{i}-{slot}.bin').read_bytes() for slot in (284,283)]
        diff=[sum(v!=w for v,w in zip(x,y)) for x,y in zip(expect,raw)]
        delta=[sum(v!=w for v,w in zip(x,y)) for x,y in zip(ref,raw)]
        assert all(len(x)==86*43*72*16 for x in raw)
        assert any(delta)
        if k.endswith('broken'):assert any(diff)
        else:assert not any(diff),(k,diff)
        if k!='msc':
            records=(folder/(k+'.records')).read_bytes()
            assert len(records)==16*stride*(2*n+1)
            for (x,y),ev in table.items():
                u=struct.unpack_from('<4I',records,16*(86*y+x))
                if n==1:
                    assert u[0]==0x80000001
                    assert u[1:]==((0,0,0) if k.endswith('broken') else (0xffffffff,0xffffffff,15))
                else:assert u==(len(ev),0,0,0)
        results.append([n,k,*diff,*delta])
    hdr='capacity variant mismatch284 mismatch283 changed284 changed283'
    from depth_replay import store_table
    store_table(log/'delta.csv',hdr,results,mode)
    print(results)
if __name__=='__main__':
    for n in (1,6):
        mode=sys.argv[1]
        if mode=='build':
            for k in dict.fromkeys(names(n)):artifact(k,n,'build')
        else:
            if mode=='run':run(n)
            check(n,mode)
