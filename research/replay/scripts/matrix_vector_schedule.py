"""Matched schedule and full-sequence readback with alternate vector kernels."""
from matrix_vector_guard import *
from itertools import groupby
names=['fp16','duplicate','mxtex','mxquad','sgsafe','mpsafe','sgdiag','mpdiag',
       'mxsource','sgoriginal','mporiginal','current']
def make_source():
    f=mirrored()
    before,rest=f.split('static void experiment(')
    config='static void experiment('+rest.split('    struct {uint32_t w[8];uint64_t srv;} top=')[0]
    args=f[f.index('    struct {uint32_t w[8];uint64_t srv;} top='):].split('    H expected[')[0]
    bindings=f[f.index('        [enc setBuffer:heap'):].split('        for(int rep=')[0]
    bindings=once(once(bindings,'useResource:res[a]','useResource:q->res[a]'),'useResource:tex[a]','useResource:q->tex[a]')
    s=(src/'matrix_vector_schedule.inc').read_text()
    return before+once(once(s,'@CONFIGURE@',config),'@ENCODE@',args+bindings)
def grid(k,cohort,only=-1):
    size,frame=[('lo','42'),('hi','45')][cohort]
    grid=[]
    x=scale/(size+'-grids.csv')
    for r in rows(x):
        if r['frame']!=frame or r['hash'] not in vectors:continue
        h=vectors.index(r['hash'])
        if only>=0 and h!=only:continue
        grid.append([h,k,int(r['x'])*16,0,0,7+(len(grid)*19)%271,0])
    assert len(grid)==([74,14,1][only] if only>=0 else 89)
    return grid
def summarize(task,tag,keys,cases,trials):
    d=data/tag;log=raw/tag
    stream=(d/'actual.bin').open('rb')
    table=[];words=sum(r[2]for r in cases)
    with stream:
        for key in keys:
            result=memoryview(stream.read(words*2)).cast('H')
            assert len(result)==words
            if key=='fp16':reference=result
            if key=='mxsource':tree=result
            target=tree if key in ('sgoriginal','mporiginal','mxsource')else reference
            offset=0;diff=[0,0,0]
            for h,k,n,*_ in cases:
                a=result[offset:offset+n];b=target[offset:offset+n]
                diff[h]+=sum(x!=y for x,y in zip(a,b,strict=True))
                offset+=n
            table.append([key,words,*diff,sum(x!=y for x,y in zip(reference,result,strict=True)),hashlib.sha256(result).hexdigest()])
        assert not stream.read(1)
    sample=rows(log/'timing.csv')
    assert len(sample)==(trials+2)*len(keys)
    stats=[]
    for i,key in enumerate(keys):
        ts=[float(r['us']) for r in sample if r['name']==key and int(r['t'])>=0]
        assert len(ts)==trials and min(ts)>0
        stats.append([key,len(ts),median(ts),min(ts),max(ts),sum(table[i][2:5])])
        print(key,round(median(ts),3),stats[-1][-1])
    for j in range(0,trials,len(keys)):
        seq=[[q['name']for q in sample if int(q['t'])==trial]for trial in range(j,j+len(keys))]
        assert all(sorted(col)==sorted(keys)for col in seq)
        assert all(sorted(col)==sorted(keys)for col in zip(*seq))
    save(log/'diff.csv','name words err0 err1 err2 host digest',table,task)
    save(log/'summary.csv','name samples us min max errors',stats,task)
    save(log/'hashes.csv','path sha',[[f.name,sha(f)]for f in sorted(d.iterdir())if f.is_file()],task)
    assert (log/'load.log').read_text().startswith('Apple M5 Pro')
    assert all(not q[-1] for q in stats)
    return stats
def schedule(task,tag,k,policy,cohort,only,cycles=2,build=False,keys=names,
             driver='vectorSeq1',source_fn=make_source,metal=None):
    assert k in (32,64,128,256)and policy in(0,1)
    cases=grid(k,cohort,only)
    f,exe=host(task,driver,source_fn())
    if metal is None:
        loc,_=version(task,'vg2','26.2','matrix_vector_guard.metal',('matrix_vector_diag.metal','matrix_vector.metal'))
        metal=loc/'shader.metallib'
    out=data/tag;log=raw/tag
    if task=='run':
        for x in out,log:x.mkdir(exist_ok=True)
    libs=[]
    for h in range(3):
        for key in keys:
            source='fp16' if key=='duplicate'else key
            lib=data/'cases1'/f'{vectors[h]}-{source}.metallib'if source in ('current','fp16')else metal
            if isinstance(lib,dict):lib=lib[h,key]
            path=out/f'h{h}-{key}.metallib'
            # Each alias names an immutable input. Preserve a separate native archive per pipeline.
            if task=='run'and not path.exists():os.link(lib,path)
            assert sha(path)==sha(lib)
            libs.append([path.name,sha(path)])
    assign(task,log/'plan.txt',''.join(' '.join(map(str,c))+'\n'for c in cases))
    trials=cycles*len(keys)
    cmd=[str(exe),*map(str,(trials,policy,cohort)),*keys]
    assign(task,log/'inputs.json',json.dumps(dict(cmd=cmd,source=sha(f),exe=sha(exe),libraries=libs,plan=sha(log/'plan.txt')),indent=2))
    if build:return
    if task=='run'and not (log/'timing.csv').exists():
        held=view_combo.lock()
        with (log/'timing.csv').open('x')as a,(log/'load.log').open('x')as b,(log/'plan.txt').open()as c:
            sp.run(cmd,cwd=out,stdin=c,stdout=a,stderr=b,timeout=180,check=True)
    return summarize(task,tag,keys,cases,trials)
if __name__=='__main__':
    task,tag,*args=sys.argv[1:];locations(task)
    schedule(task,tag,*map(int,args[:5]),build=len(args)>5)
