"""Compare signed vs measured-contract emitter. No GPU dispatch."""
from demand_census import *
import re,hashlib
d=a/'demand-panel'
d.mkdir(exist_ok=True)
def rows():
    allrows=list(csv.DictReader((r/'demand-count.csv').open()))
    hot={x['hash'] for x in csv.DictReader((root/'rt/artifacts/hot.csv').open()) if 'Resolve' in x['name']}
    by_count=sorted(allrows,key=lambda x:-int(x['removed']))
    groups={'resolve':[x for x in by_count if x['hash'] in hot][:3],
            'active':[x for x in by_count if x['hash'] not in hot and float(x['touch'])>0][:3],
            'control':[x for x in by_count if x['hash'] in ('0a5d4f9047b3dce4','17e736204a05a105')],
            'resolve-small':[x for x in by_count if x['hash'] in ('a5dcdb5ab74beaeb','230256e20bfd61ab')]}
    for label,group in groups.items():
        for x in group:yield label,x
def emit():
    for label,x in rows():
        h=x['hash']
        for n,v in enumerate(['signed','demand']):
            f=d/f'{h}-{v}.dxil'
            sp.run([exe,data/(h+'.cdxil'),f],env=dict(os.environ,STUDY_VOTES='2',STUDY_DEMAND=str(n)),check=True)
            assert f.stat().st_size==int(x['bytes' if n else 'prev_bytes'])
        assert ((d/f'{h}-signed.dxil').read_bytes()==f.read_bytes())==(label=='control')
        print(label,h,x['removed'],flush=True)
def panel():
    needed=[p.stem for p in sorted(d.glob('*.dxil')) if not p.with_name(p.stem+'-typed.original.ll').exists()]
    if needed:sp.run([sys.executable,root/'msc/scripts/convert.py','--demand-panel',*needed],check=True)
    w=csv.writer((r/'demand-panel.csv').open('w',buffering=1))
    w.writerow('hash class repairs removed variant threads dxil mtlb air_trunc air_nan main tg hash256'.split())
    for label,x in rows():
        h=x['hash']
        for v in ('signed','demand'):
            p=d/f'{h}-{v}.dxil'
            lib=p.with_suffix('.metallib')
            air=p.with_name(p.stem+'-typed.original.ll').read_text()
            dims=re.search(r'NumThreads=\((\d+),\s*(\d+),\s*(\d+)\)',Path(str(p)+'.dis').read_text()).groups()
            width,tg=sp.check_output([a/'archive-panel',*dims,lib],text=True).strip().split(',')
            assert int(width)==32
            sp.run([root/'agx/scripts/extract',str(lib)+'.archive'],check=True,stdout=sp.DEVNULL)
            main=Path(str(lib)+'.archive.bin').read_bytes()
            w.writerow([h,label,x['signed'],x['removed'],v,'x'.join(dims),p.stat().st_size,lib.stat().st_size,air.count(' = fptrunc '),air.count(', 32256\n'),len(main),tg,hashlib.sha256(main).hexdigest()])
            print(label,h,v,len(main),flush=True)
if __name__=='__main__':
    (emit if sys.argv[1]=='emit' else panel)()
