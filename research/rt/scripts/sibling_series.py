"""Compile the combination only. The other three corners use archived products."""
from sibling_admit import *
import water_series as series,water_archive as archives
import ssa_build
def emit():
    with (logs/'products.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('hash masks width dxil ssa'.split())
        for h in targets():
            label=h+'-width-local'
            p=b/(label+'.dxil')
            if not p.is_file():series.emit(h,'width-local')
            text=(l/(label+'.log')).read_text()
            z=info[h][0]
            hits=re.findall(r'^local-mask local (\d+) (\d+) (\d+)$',text,re.M)
            assert hits==[tuple(q[k][1:] for k in ['union','broadcast','source']) for q in z]
            assert text.count('width proof ')==1
            assert sha(p.with_suffix('.root'))==sha(file(h,'.root')) and sha(p.with_suffix('.layout'))==sha(direct/(h+'.layout'))
            w.writerow([h,len(z),1,sha(p),sha(p.with_suffix('.ssa'))])
def paths(h,route,kind):
    assert route in ('msc','direct')
    suffix=('-rt' if route=='direct' else '')+'.metallib'
    if kind=='stock':return file(h,suffix) if route=='msc' else direct/(h+suffix)
    if kind=='local':return ssa_build.dest/(h+'-local'+suffix)
    if kind in ('width','both'):return archives.lib(h+('-width' if kind=='width' else '-width-local'),route)
    raise KeyError(kind)
def native(p):return Path(str(p)+'.archive.bin')
def compare():
    with (logs/'intrinsics.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('hash stage masks first0 first1 reduction0 reduction1'.split())
        for h in targets():
            n=len(info[h][0])
            for stage,post,op,vote in [('dxil','.dxil.dis',b'dx.op.waveReadLaneFirst.i32',b'dx.op.waveActiveBit.i32'),
                    ('msc','-typed.original.ll',b'air.simd_broadcast_first.u.i32',b'air.simd_or.u.i32'),
                    ('direct','-rt-final.ll',b'air.simd_broadcast_first.u.i32',b'air.simd_or.u.i32')]:
                a,c=(archives.counts(b/(h+kind+post)) for kind in ['-width','-width-local'])
                d=a.copy();d.subtract(c)
                assert {k:v for k,v in d.items() if v}=={op:n,vote:2*n}
                w.writerow([h,stage,n,a[op],c[op],a[vote],c[vote]])
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k=='emit':emit()
        if k in ('direct','msc'):series.generate(k,[h+'-width-local' for h in targets()])
        if k=='check':compare()
