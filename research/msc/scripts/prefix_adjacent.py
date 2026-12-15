"""Short held-archive control, including duplicate-library A/A and B/B pairs."""
from prefix_placement import *
from contextlib import redirect_stdout
import io
nd=gpu.study.nd
region=log/'adjacent';region.mkdir(exist_ok=True)
def measure(mode,case,stage,owner,style):
    pilot=p/f'{stage}-uneven-1-check'
    tag=f'{case}-{stage}-{owner}-{style}'
    d=region/tag
    scripts=nd.hostenv()
    for name in ['run7','check7']:scripts[name].__globals__['save']=region
    proof=admit(case,256)
    mirror=region/Path(proof[0]).name
    mirror.mkdir(exist_ok=True)
    for k in [290,292,294]:
        src=Path(proof[0])/f'ref-{k}.bin'
        if not (mirror/src.name).exists():shutil.copyfile(src,mirror/src.name)
        assert sha(mirror/src.name)==sha(src)
    cache=region/f'cache-{stage}-{owner}-{style}'
    cache.mkdir(exist_ok=True)
    arms=(['parent','joint','parent','joint'] if style=='double' else ['parent','joint','visited','dormant'])
    pool={};sources={}
    for j,arm in enumerate(arms):
        key=f'{arm}-{j}'
        name=f'{stage}-{owner}-{arm}'
        lib=variants(stage)[name]
        pool[key]=lib
        src=pilot/(name+'.metallib')
        sources[key]=src
        assert sha(src)==sha(lib)
        for ext in ['','.archive']:
            f=Path(str(src)+ext);dest=cache/(key+'.metallib'+ext)
            if not dest.exists():shutil.copyfile(f,dest)
            assert sha(f)==sha(dest)
    os.environ['SIBLING_ARCHIVES']=str(cache)
    exe=nd.atlas/'four-6'
    with redirect_stdout(io.StringIO()):
        if mode=='gpu' and not d.exists():
            scripts['run7'](tag,case,256,reps=11,timer=True,admission=lambda k,n:proof,pool=pool,exe=exe,strict=True)
        stats=scripts['check7'](tag,True)
    meta=json.loads((d/'run.json').read_text())
    assert meta['args'][0]==str(exe) and meta['libs']==list(pool) and meta['proof']==proof and meta['key']==case
    for q in stats:
        lib=sources[q[1]]
        assert q[12]==sha(Path(str(lib)+'.archive.bin')) and q[14]==12
        assert sha(d/(q[1]+'.metallib.archive'))==sha(Path(str(lib)+'.archive'))
    raw=ctrl.table(d/'device.csv')
    times=[[float(q['us']) for q in raw if int(q['index'])==j and int(q['trial'])] for j in range(4)]
    assert all(len(a)==11 for a in times)
    def ratio(a,b):return round(median(100*(x/y-1) for x,y in zip(a,b)),3)
    x,y,z,w=times
    def mean(a,b):return [(v+t)/2 for v,t in zip(a,b)]
    if style=='double':values=[ratio(mean(y,w),mean(x,z)),ratio(z,x),ratio(w,y),ratio(w,z)]
    else:values=[ratio(y,x),ratio(z,x),ratio(w,x),ratio(y,z)]
    val=[case,stage,owner,style,*[round(median(a),3) for a in times],*values]
    print(*val,flush=True)
    return val
if __name__=='__main__':
    mode=sys.argv[1]
    out=[measure(mode,case,s,owner,style) for case in ('uneven','five') for s in ('msc','direct')
         for owner in ('stock','both') for style in ('double','split')]
    ctrl.record('run' if mode=='gpu' else 'audit','adjacent','case stage owner style a b c d joint_vs_parent c_vs_a d_vs_b_or_parent last_pair',out)
