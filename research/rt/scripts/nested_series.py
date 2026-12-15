"""Use the existing compiler, archive and extraction adapters on the private outputs."""
from nested_emit import *
import water_archive as arc,water_series as series
import statistics,json
def convert(names):
    txt=(root/'msc/scripts/convert.py').read_text().replace('base=Path(__file__).resolve().parents[2]','base=Path(__file__).resolve().parents[3]')
    txt=txt.replace("work=base/'msc/artifacts'","work=base/'rt/artifacts/nested'").replace("folder=base/'replay/artifacts'","folder=work")
    tool=atlas/'convert.py';tool.write_text(txt)
    sp.run([sys.executable,tool,*names],check=True)
def local(fn,ns,**kw):
    return FunctionType(fn.__code__,dict(vars(ns),b=atlas,l=ledger,**kw))
library=local(arc.lib,arc)
def compile_route(route):
    assert len(list(csv.DictReader((ledger/'emit.csv').open())))==len(rows)
    local(series.generate,series,convert=convert)(route,[h+'-nested' for h in panel()])
def archive(route):local(arc.gather,arc,lib=library)(route,[h+'-nested' for h in panel()])
def calls():
    other=Counter()
    with (ledger/'calls.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('hash stage inner first0 first1 reduction0 reduction1 other'.split())
        for h,z in panel().items():
            n=len(z['pairs'].split())
            for stage,suffix,op,vote in [('dxil','.dxil.dis',b'dx.op.waveReadLaneFirst.i32',b'dx.op.waveActiveBit.i32'),
                    ('msc','-typed.original.ll',b'air.simd_broadcast_first.u.i32',b'air.simd_or.u.i32'),
                    ('direct','-rt-final.ll',b'air.simd_broadcast_first.u.i32',b'air.simd_or.u.i32')]:
                x=direct/(h+suffix) if stage=='direct' else file(h,suffix)
                y=atlas/(h+'-nested'+suffix)
                a,c=map(arc.counts,[x,y])
                d=a.copy();d.subtract(c)
                assert d[op]==1+n and d[vote]==2,(h,stage,n,d[op],d[vote])
                rest={k.decode():v for k,v in d.items() if k not in (op,vote) and v}
                other.update((stage,k,v) for k,v in rest.items())
                w.writerow([h,stage,n,a[op],c[op],a[vote],c[vote],json.dumps(rest,sort_keys=True)])
    print('other',other)
def native():
    keys=panel()
    for route in ('msc','direct'):
        data=list(csv.DictReader((ledger/(route+'-arch.csv')).open()))
        assert [z['name'] for z in data]==[h+'-nested' for h in keys]
        dx=[];same=0
        for rec in data:
            name=rec['name'];h=name[:16]
            lib=library(name,route)
            body=Path(str(lib)+'.archive.bin')
            old=file(h,'.metallib.archive.bin') if route=='msc' else direct/(h+'-rt.metallib.archive.bin')
            assert sha(lib)==rec['library'] and sha(body)==rec['native']
            assert [rec[k] for k in ('groups','tg','route')]==['32','0',route]
            assert int(rec['delta'])==body.stat().st_size-old.stat().st_size
            dx.append(int(rec['delta']));same+=sha(old)==sha(body)
            if h.startswith('9a6e'):
                manual=ledger/'device-lit-shift-1-check'/(route+'-both.metallib.archive.bin')
                print(route,'manual',sha(body)==sha(manual),body.stat().st_size,manual.stat().st_size)
        print(route,len(dx),'unchanged',same,'delta',min(dx),statistics.median(dx),max(dx))
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg in ('msc','direct'):compile_route(arg)
        elif arg=='archive':
            for route in ('msc','direct'):archive(route)
        else:{'calls':calls,'native':native}[arg]()

