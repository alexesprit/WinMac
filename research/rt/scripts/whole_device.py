"""Run only fixture profiles which passed the full CPU walk. Preserve all GPU outputs."""
from whole_run import *
import shutil,json,hashlib,statistics,math
kinds=['msc','early','direct']
def host(timer=False):
    sp.run(['xcrun','clang++',*(['-DWHOLE_COUNTERS'] if timer else []),'-fobjc-arc','-O2','-std=c++17','-framework','Foundation','-framework','Metal',root/'rt/src/whole_device.mm','-o',a/('timer' if timer else 'device')],check=True)
def lib(h,m):
    return {'msc':file(h,'.metallib'),'early':root/'air/artifacts/rtcv'/(h+'-early.metallib'),'direct':direct/(h+'-rt.metallib')}[m]
def prepare(h,name,mode,n,reps,order):
    exe=a/('serial' if name.startswith('serial-') else 'batch' if name.startswith('batch-') else 'timer' if name.startswith('time-') else 'device')
    assert h in [g,other] and mode in range(6) and n in [1,32,1024] and sorted(order)==sorted(kinds)
    d=r/name;dest=a/name
    assert not d.exists() and not dest.exists()
    z=cpu(h,mode,n,name,save=True)
    assert not z.returncode and 'bad=0 nonuniform=0' in z.stderr
    d.mkdir()
    shutil.copy2(a/(h+'.slots'),dest/'layout')
    paths=[];hashes={}
    for k in order:
        src=lib(h,k);p=dest/(k+'.metallib')
        shutil.copyfile(src,p);paths.append(str(p));hashes[k]=sha(p)
    assert hashes['msc']==rows[h]['libhash']
    args=[str(exe),str(d),str(dest/'layout'),str(mode),str(n),str(reps),*paths]
    sources=[a/'cpu',exe,a/(h+'.ops'),dest/'layout',root/'rt/src/whole_data.hpp']
    info=dict(hash=h,name=name,mode=mode,n=n,reps=reps,order=order,libraries=hashes,argv=args,
              provenance={str(path.relative_to(root)):sha(path) for path in sources})
    (d/'meta.json').write_text(json.dumps(info,indent=2))
    return info
def run(h,name,mode,n,reps,order=kinds):
    info=prepare(h,name,mode,n,reps,order);d=r/name;dest=a/name
    with (d/'times.csv').open('w') as f,(d/'run.log').open('w') as err:
        cmd=sp.run(info['argv'],timeout=120,stdout=f,stderr=err)
    if cmd.returncode:
        print((d/'run.log').read_text()[-900:]);cmd.check_returncode()
    with (d/'archive.log').open('w') as out:
        sp.run([root/'agx/scripts/extract',*sorted(dest.glob('*.archive'))],check=True,stdout=out)
    return audit(name)
def errors(x,y):
    if x==y:return [0,0,0,0,0]
    assert len(x)==len(y)
    a,b=(memoryview(t).cast('f') for t in (x,y))
    exact=nonfinite=over=0;maxerr=maxabs=0.
    for m,n in zip(a,b):
        if m==n:exact+=1;continue
        if not math.isfinite(m) or not math.isfinite(n):nonfinite+=1;continue
        err=abs(m-n);relative=err/max(1.,abs(m));maxerr=max(maxerr,relative);maxabs=max(maxabs,err)
        over+=relative>1e-4
    return [len(a)-exact,nonfinite,over,maxerr,maxabs]
def audit(name):
    d=r/name;dest=a/name
    info=json.loads((d/'meta.json').read_text());h=info['hash'];order=info['order']
    times=list(csv.DictReader((d/'times.csv').open()))
    assert len(times)==len(order)*(info['reps']+1)
    assert all(int(x['index'])==(i//len(order)+i%len(order))%len(order) and int(x['trial'])==i//len(order)
               and float(x['us'])>0 for i,x in enumerate(times))
    with (d/'results.csv').open('w') as out,(d/'native.csv').open('w') as native:
        w=csv.writer(out);w.writerow('build slot ref target words equal differing nonfinite over_1e4 max_relative max_abs refsha gpu_sha'.split())
        u=csv.writer(native);u.writerow('build library archive native size us'.split())
        for i,k in enumerate(order):
            p=dest/(k+'.metallib');ar=Path(str(p)+'.archive');main=Path(str(ar)+'.bin')
            assert sha(p)==info['libraries'][k]==sha(lib(h,k))
            if k in ['msc','direct']:assert sha(main)==sha(Path(str(lib(h,k))+'.archive.bin'))
            ts=[float(x['us']) for x in times if int(x['index'])==i and int(x['trial'])]
            us=round(statistics.median(ts),3) if ts else 0
            u.writerow([k,sha(p),sha(ar),sha(main),main.stat().st_size,us])
            different=Counter();n=Counter();worst=0.
            for idx in range(281,291):
                target=d/f'gpu-{i}-{idx}.bin';x=target.read_bytes()
                for tag,src in [('cpu',dest/f'ref-{idx}.bin'),('msc',d/f'gpu-{order.index("msc")}-{idx}.bin')]:
                    y=src.read_bytes();st=errors(y,x)
                    different[tag]+=int(x!=y);n[tag]+=st[2];worst=max(worst,st[3])
                    w.writerow([k,idx,tag,target.name,len(x)//4,x==y,*st,sha(src),sha(target)])
            print(name,k,us,sha(main)[:10],dict(different),dict(n),worst,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':host();host(True)
    elif sys.argv[1]=='audit':
        for name in sys.argv[2:]:audit(name)
    else:
        _,_,tag,short,m,n,reps,*args=sys.argv
        run({k[:4]:k for k in [g,other]}[short],tag,int(m),int(n),int(reps),kinds[::-1] if 'rev' in args else kinds)
