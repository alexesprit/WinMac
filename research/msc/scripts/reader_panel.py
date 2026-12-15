"""Strict compile-only matched panel. No unknown bindings are replayed."""
from reader_census import *
def source_rows():
    for x in csv.DictReader(out.open()):
        if x['different']=='1' and x['hash']!=ids[0]:
            for k in ['ref','srv']:yield x['hash'],k
def convert_group():
    s=(work/'convert.py').read_text()
    assert s.count("folder=base/'replay/artifacts/shapes'")==1
    cmd=panel/'convert.py'
    cmd.write_text(s.replace("folder=base/'replay/artifacts/shapes'","folder=base/'msc/artifacts/reader-panel'"))
    stems=[f'{h}-{k}' for h,k in source_rows() if not (panel/f'{h}-{k}-typed.original.ll').exists()]
    if stems:sp.run([sys.executable,cmd,*stems],check=True)

def archive():
    saved=r/'reader-stats.csv'
    with saved.open('w',buffering=1) as f:
        w=csv.writer(f)
        w.writerow('hash label geometry width tg dxbytes mtlb reads writes fences bytes hash256'.split())
        for h,k in source_rows():
            key=h+'-'+k
            dx=(panel/(key+'.dxil.dis')).read_text()
            ir=(panel/(key+'-typed.original.ll')).read_text()
            dims=re.search(r'NumThreads=\((\d+),\s*(\d+),\s*(\d+)\)',dx).groups()
            lib=panel/(key+'.metallib')
            width,tg=sp.check_output([a/'archive-panel',*dims,lib],text=True).strip().split(',')
            sp.run([root/'agx/scripts/extract',str(lib)+'.archive'],check=True,stdout=sp.DEVNULL)
            main=Path(str(lib)+'.archive.bin')
            counts=[sum('call ' in l and '@air.'+n+'_texture_buffer_1d' in l for l in ir.splitlines()) for n in ['read','write','fence']]
            w.writerow([h,k,'x'.join(dims),width,tg,lib.with_suffix('.dxil').stat().st_size,lib.stat().st_size,*counts,main.stat().st_size,sha(main)])
def review():
    rows=list(csv.DictReader((r/'reader-stats.csv').open()))
    assert len(rows)==24
    for x,y in zip(rows[::2],rows[1::2]):
        assert x['label']=='ref' and y['label']=='srv'
        for key in ['hash','geometry','width','tg']:assert x[key]==y[key]
        print(x['hash'],*(x[k]+'→'+y[k] for k in ['reads','writes','fences','bytes']),x['hash256']==y['hash256'])
if __name__=='__main__':
    if 'compile' in sys.argv:convert_group()
    if 'archive' in sys.argv:archive()
    if 'review' in sys.argv:review()
