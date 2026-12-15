"""Reuse both previous strict hosts. Four-way replay of compiler products."""
from nested_panel import *
import nested_series as series,sibling_series as ss,typed_device
import io
from contextlib import redirect_stdout
def build_hosts():
    host=FunctionType(device.buildhost.__code__,dict(vars(device),space=atlas),argdefs=device.buildhost.__defaults__)
    for n in (6,8):
        t=(home/f'warm-panel{n}.mm').read_text()
        host(subst(t,'count==8 && runs==48','count==4 && runs==48'),f'four-{n}')
    src=(home/'device8.mm').read_text()
    src=subst(src,'#include "../../replay/src/archive.h"',(rt/'sibling_reload.inc').read_text())
    host(src,'reuse8')
def pool(h):
    return {r+'-'+k:(ss.paths(h,r,'stock') if k=='stock' else series.library(h+'-nested',r))
            for k in ('stock','guard') for r in ('msc','direct')}
def submit(way,h,key,n,order):
    assert order in ('check','a','b') and n==(1 if order=='check' else 256)
    proof=admit_multi(h,key,n)[0]
    libs=pool(h);time=order!='check'
    if order=='b':libs=dict(list(libs.items())[::-1])
    t=f'series-{h[:4]}-{key}-{n}-{order}';d=ledger/t
    cache=atlas/('libraries-'+h)
    env=dict(vars(device),space=home,focus=h,save=ledger,libraries={})
    for fname in ('check7','run7'):
        fn=env[fname];env[fname]=FunctionType(fn.__code__,env,argdefs=fn.__defaults__)
    exe=atlas/(f'four-{layout(h)}' if time else ('reuse8' if layout(h)==8 else 'reuse'))
    if way=='run' and not d.exists():
        resources(h)
        if time:assert (ledger/f'series-{h[:4]}-{key}-1-check'/'results.csv').exists()
        cache.mkdir(exist_ok=True)
        for tag,path in libs.items():
            for end in ('','.archive'):
                old=Path(str(path)+end);new=cache/(tag+'.metallib'+end)
                if not new.exists():shutil.copyfile(old,new)
                assert sha(old)==sha(new)
        os.environ['SIBLING_ARCHIVES']=str(cache)
        with redirect_stdout(io.StringIO()):
            env['run7'](t,key,n,reps=11 if time else 1,timer=time,admission=lambda k,j:proof,pool=libs,exe=exe,strict=True)
    meta=json.loads((d/'run.json').read_text())
    assert meta['proof']==proof and meta['n']==n and meta['key']==key and meta['libs']==list(libs)
    assert meta['timer']==time and meta['args'][0]==str(exe) and meta['args'][2]==str(home/(h+'.slots'))
    with redirect_stdout(io.StringIO()):table=env['check7'](t,True)
    assert len(table)==len(libs)
    for r in table:
        name=r[1];p=libs[name]
        assert sha(d/(name+'.metallib'))==sha(p) and r[13]==0
        assert r[12]==sha(ss.native(p))
        assert sha(d/(name+'.metallib.archive'))==sha(Path(str(p)+'.archive'))
        if time:assert r[14]==12 and r[15]>0
    return table
def sweep(way,order):
    n=1 if order=='check' else 256
    with (ledger/f'series-{order}.csv').open('w',buffering=1) as fp:
        wri=csv.writer(fp);wri.writerow(['hash']+typed_device.fields[:14 if order=='check' else None])
        for h in qualified():
            for key in study:
                data=submit(way,h,key,n,order)
                wri.writerows([[h]+r for r in data])
                print(h,key,n,order,data[0][10][:8],*[round(r[16],2) for r in data if len(r)>14],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':build_hosts()
    else:sweep(*sys.argv[1:])

