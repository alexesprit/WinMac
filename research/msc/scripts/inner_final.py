"""Compare complete guarded lowering against the exact stock libraries."""
from inner_guard import out
from inner_panel import *
def convert():
    sp.run([sys.executable,root/'msc/scripts/convert.py','--inner-branch',*[p.stem for p in sorted(out.glob('*.dxil'))]],check=True)
def archive():
    with (raw/'inner-final.csv').open('w',buffering=1) as log:
        w=csv.writer(log)
        w.writerow('hash selected dxil_B mtlb_B main_B tg_B dx_first dx_nonuniform_image dx_nonuniform_sampler air_first air_false air_samples2d air_branches'.split())
        for row in csv.DictReader((raw/'inner-guard.csv').open()):
            h=row['hash']
            f=out/(h+'-branch.dxil')
            lib=f.with_suffix('.metallib')
            simd,tg=sp.check_output([a/'archive-panel','32','1','1',lib],text=True).strip().split(',')
            assert simd=='32'
            arc=Path(str(lib)+'.archive')
            sp.run([root/'agx/scripts/extract',arc],check=True,stdout=sp.DEVNULL)
            ir=f.with_name(f.stem+'-typed.original.ll').read_text()
            body=Path(str(arc)+'.bin')
            w.writerow([h,row['guarded'],f.stat().st_size,lib.stat().st_size,body.stat().st_size,tg,*counts(f),ir.count('  br i1 %')])
def report():
    base={x['hash']:x for x in csv.DictReader((raw/'inner-panel.csv').open()) if x['variant']=='base'}
    curr=list(csv.DictReader((raw/'inner-final.csv').open()))
    for h,x in base.items():
        x['air_branches']=(work/(h+'-base-typed.original.ll')).read_text().count('  br i1 %')
    for k in list(curr[0])[2:]:
        diff=[int(x[k])-int(base[x['hash']][k]) for x in curr]
        print(k,min(diff),max(diff),sum(diff))
if __name__=='__main__':
    for fn in sys.argv[1:]:dict(convert=convert,archive=archive,report=report)[fn]()
