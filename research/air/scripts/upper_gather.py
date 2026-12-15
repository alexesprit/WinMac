"""Use the serial Gather runner on the four saved profiles with current provenance."""
from upper_native import *
from types import FunctionType
from statistics import median
import whole_device as wd
import shutil
arms=['msc','msc-cast','direct','direct-cast']
def library(h,arm):
    route=arm.split('-')[0]
    return scene(h,route,'all') if arm.endswith('-cast') else lib(h,route)
def prepare(h,key,profile,n,reps,order):
    src=f'serial-776d-{profile}-0'
    d=screens/key;dst=work/key;prior=wd.a/src;ref=wd.r/src
    orig=json.loads((ref/'meta.json').read_text())
    assert orig['hash']==h and orig['n']==n==1024 and orig['mode']==profile
    assert all(sha(root/p)==digest for p,digest in orig['provenance'].items())
    assert 'bad=0 nonuniform=0' in (wd.r/(src+'.txt')).read_text()
    assert sorted(order)==sorted(arms)
    files=[prior/'layout',*[prior/f'ref-{i}.bin' for i in range(281,291)]]
    libs={k:sha(library(h,k)) for k in order}
    argv=list(map(str,[wd.a/'serial',d,dst/'layout',profile,n,reps,*[dst/(k+'.metallib') for k in order]]))
    info=dict(hash=h,name=key,mode=profile,n=n,reps=reps,order=order,libraries=libs,argv=argv,
              fixtures={str(p):sha(p) for p in files},driver=sha(wd.a/'serial'))
    if not d.exists():
        d.mkdir();dst.mkdir()
        for p in files:shutil.copyfile(p,dst/p.name)
        for k in order:shutil.copyfile(library(h,k),dst/(k+'.metallib'))
        (d/'meta.json').write_text(json.dumps(info,indent=1))
    assert json.loads((d/'meta.json').read_text())==info
    for p in files:assert sha(p)==sha(dst/p.name)
    return info
def panel(mode,profile,reverse):
    h=wd.g;key=f'serial-upper-{profile}-{reverse}'
    d=screens/key;dst=work/key
    order=arms[::1-2*reverse]
    args=(h,key,profile,1024,11,order)
    env=dict(vars(wd),r=screens,a=work,lib=library,prepare=prepare,kinds=arms)
    for f in [wd.audit,wd.run]:env[f.__name__]=FunctionType(f.__code__,env)
    if mode=='run' and not d.exists():env['run'](*args)
    else:
        assert (d/'meta.json').exists()
        prepare(*args)
        env['audit'](key)
    assert 'copies 8' in (d/'run.log').read_text()
    prior=wd.r/f'serial-776d-{profile}-0'
    prior_meta=json.loads((prior/'meta.json').read_text())
    expected=prior_meta['order'].index('msc')
    for i,arm in enumerate(order):
        assert identify(dst/(arm+'.metallib'))==identify(library(h,arm))
        for j in range(281,291):assert sha(d/f'gpu-{i}-{j}.bin')==sha(prior/f'gpu-{expected}-{j}.bin')
    log=rows(d/'times.csv')
    assert all(int(q['begin'])>=int(p['end']) for p,q in zip(log,log[1:]))
    samples={arm:[float(q['us']) for q in log if int(q['trial']) and order[int(q['index'])]==arm] for arm in arms}
    for stage in ['msc','direct']:
        a1=samples[stage];b1=samples[stage+'-cast']
        assert len(a1)==len(b1)==11
        rate=[100*(y/x-1) for x,y in zip(a1,b1)]
        yield [profile,reverse,stage,median(a1),median(b1),round(median(rate),4),sum(x<0 for x in rate),sha(d/'times.csv')]
if __name__=='__main__':
    for v in sys.argv[2:]:
        profile=int(v);assert 2<=profile<=5
        results=[q for rev in (0,1) for q in panel(sys.argv[1],profile,rev)]
        save(screens/f'gather-{v}.csv','profile reverse stage base alt delta wins times',results,sys.argv[1])
        print(profile,[(q[2],q[5]) for q in results],flush=True)
