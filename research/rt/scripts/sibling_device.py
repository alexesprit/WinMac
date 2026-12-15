"""Replay approved slot sets using the original typed harness and archive checks."""
from sibling_series import *
from sibling_cache import cache
from types import FunctionType
def library_pool(h):
    return {r+'-'+k:paths(h,r,k) for k in ('stock','width','local','both') for r in ('msc','direct')}
def tag(h,key,n,order):
    return ('run-' if order=='probe' else 'clock-')+f'{h[:4]}-{key}-{n}-{order}'
def submit(way,h,key,n,order):
    assert h in targets() and n in (1,256) and order in ('probe','a','b')
    proof=admit(h,key,n)
    assert sha(b/'typed_inputs.hpp')==sha(home/'typed_inputs.hpp')
    pool=library_pool(h);time=order!='probe'
    assert [x['stage'] for x in lookup(h,records(logs/'intrinsics.csv'))]==['dxil','msc','direct']
    t=tag(h,key,n,order);d=logs/t
    assert layout(h)==(8 if key.startswith('dual-') else 6)
    if order=='b':pool=dict(list(pool.items())[::-1])
    env=dict(vars(device),space=home,focus=h,save=logs)
    for fname in ('check7','run7'):
        fn=env[fname];env[fname]=FunctionType(fn.__code__,env,argdefs=fn.__defaults__)
    exe=home/('panel'+str(layout(h))) if time else (home/'device8' if layout(h)==8 else b/'device')
    prev=cache(h,order,key,time)
    if prev:
        exe=home/('warm-panel'+str(layout(h)))
        assert all(sha(p)==sha(prev/(label+'.metallib')) for label,p in pool.items())
        os.environ['SIBLING_ARCHIVES']=str(prev)
    if way=='run' and not d.exists():
        resources(h)
        with redirect_stdout(io.StringIO()):
            env['run7'](t,key,n,reps=5 if time else 1,timer=time,admission=lambda k,j:admit(h,k,j),pool=pool,exe=exe,strict=False)
    meta=json.loads((d/'run.json').read_text())
    assert meta['proof']==proof and meta['n']==n and meta['key']==key and meta['libs']==list(pool)
    assert meta['timer']==time and meta['args'][0]==str(exe) and meta['args'][2]==str(home/(h+'.slots'))
    with redirect_stdout(io.StringIO()):table=env['check7'](t,False)
    assert len(table)==len(pool)
    for r in table:
        name=r[1];p=pool[name]
        assert sha(d/(name+'.metallib'))==sha(p) and r[13]==0
        if native(p).exists():assert r[12]==sha(native(p))
        else:assert name.endswith('-both')
        if prev:
            assert sha(d/(name+'.metallib.archive'))==sha(prev/(name+'.metallib.archive'))
            assert r[12]==sha(prev/(name+'.metallib.archive.bin'))
        if time:assert r[14]==6 and r[15]>0
    return table
def sweep(way,which,kind,n,order):
    name=f"device-{which.replace(',','-')}-{kind}-{n}-{order}"
    with (logs/(name+'.csv')).open('w',buffering=1) as fp:
        wri=csv.writer(fp);wri.writerow(['hash']+typed_device.fields[:14 if order=='probe' else None])
        for h in choose(which):
            key=cohort(h)+kind
            data=submit(way,h,key,n,order)
            wri.writerows([[h]+r for r in data])
            a,c=len({r[7] for r in data}),len({r[10] for r in data})
            e,j=max(r[5] for r in data),max(r[8] for r in data)
            print(h,key,n,order,a,c,e,j,*[(r[1],round(r[16],2)) for r in data if len(r)>14],flush=True)
if __name__=='__main__':sweep(*sys.argv[1:4],int(sys.argv[4]),sys.argv[5])
