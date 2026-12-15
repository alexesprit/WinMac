"""Check all new archives and their first-lane/nonuniform controls."""
from water_series import *
from ssa_compare import counts
def lib(name,route):
    return b/(name+('-rt' if route=='direct' else '')+'.metallib')
def gather(route,only):
    old={z['hash']:z for z in csv.DictReader((root/'direct/raw/rt/archive.csv').open())}
    log=l/(route+'-arch.csv')
    done={z['name'] for z in csv.DictReader(log.open())} if log.exists() else set()
    with log.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow('name route groups tg library old bytes delta same native'.split())
        for name in only or active():
            if name in done:continue
            h=name[:16]
            src=lib(name,route)
            archive=Path(str(src)+'.archive')
            body=Path(str(archive)+'.bin')
            assert rows[h]['geometry']=='32x1x1'
            width,tg=sp.check_output([root/'msc/artifacts/archive-panel','32','1','1',src],text=True).strip().split(',')
            assert width=='32' and tg=='0'
            sp.run([root/'agx/scripts/extract',archive],check=True,stdout=sp.DEVNULL)
            orig=file(h,'.metallib.archive.bin') if route=='msc' else direct/(h+'-rt.metallib.archive.bin')
            assert sha(orig)==(rows[h]['nativehash'] if route=='msc' else old[h]['native'])
            size=body.stat().st_size;prev=orig.stat().st_size
            w.writerow([name,route,width,tg,sha(src),prev,size,size-prev,sha(orig)==sha(body),sha(body)])
            print(route,name,size,size-prev,flush=True)
def dxflag(data):return sum('i1 true)' in line.split(';')[0] and 'i1 false, i1 true)' in line for line in data.splitlines() if 'call %dx.types.Handle @dx.op.createHandleFromHeap' in line)
def delta():
    extra=Counter()
    with (l/'calls.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('name stage first0 first1 nonuniform0 nonuniform1 additional_changes'.split())
        for name in active():
            h=name[:16];mix=name.endswith('-local')
            for group,op,bit,x,y in [
                ('dxil',b'dx.op.waveReadLaneFirst.i32',b'dx.op.waveActiveBit.i32',file(h,'.dxil.dis'),b/(name+'.dxil.dis')),
                ('msc',b'air.simd_broadcast_first.u.i32',b'air.simd_or.u.i32',file(h,'-typed.original.ll'),b/(name+'-typed.original.ll')),
                ('direct',b'air.simd_broadcast_first.u.i32',b'air.simd_or.u.i32',direct/(h+'-rt-final.ll'),b/(name+'-rt-final.ll'))]:
                a,c=counts(x),counts(y)
                assert a[op]-c[op]==1+int(mix),(name,group,a[op],c[op])
                assert a[bit]-c[bit]==2*int(mix)
                n0=n1=''
                if group=='dxil':
                    n0,n1=dxflag(x.read_text()),dxflag(y.read_text())
                    assert n1==n0+1,(name,n0,n1)
                d=a.copy();d.subtract(c);del d[op],d[bit]
                rest={k.decode():v for k,v in d.items() if v}
                extra.update((group,k,val) for k,val in rest.items())
                w.writerow([name,group,a[op],c[op],n0,n1,json.dumps(rest,sort_keys=True)])
    print('calls',len(active()),extra)
def check():
    pilot={z['kind']:z['native'] for z in csv.DictReader((l/'pilot2/results.csv').open())}
    for route in ['msc','direct']:
        table=list(csv.DictReader((l/(route+'-arch.csv')).open()))
        assert len(table)==len(active()) and {z['name'] for z in table}==set(active())
        ds=[]
        for z in table:
            name=z['name'];p=lib(name,route);main=Path(str(p)+'.archive.bin')
            assert sha(p)==z['library'] and sha(main)==z['native']
            assert z['groups']=='32' and z['tg']=='0'
            delta=main.stat().st_size-int(z['old']);assert delta==int(z['delta'])
            if name.startswith(focus):
                key='combined' if name.endswith('-local') else 'width'
                print(route,key,'manual',z['native']==pilot[route+'-'+key],z['bytes'],flush=True)
            if not name.endswith('-local'):ds.append(delta)
        ds.sort()
        import statistics
        print(route,len(ds),'same',sum(z['same']=='True' for z in table),'min med max',ds[0],statistics.median(ds),ds[-1],'larger',sum(v>0 for v in ds))
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op in ('msc','direct'):gather(op,[])
        if op=='ir':delta()
        if op=='audit':check()
