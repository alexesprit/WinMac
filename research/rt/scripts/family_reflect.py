"""Strict archive lookup for both original and output, with slot reflection."""
from family_air import *
def build():
    sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17','-framework','Foundation','-framework','Metal',root/'rt/src/family_reflect.mm','-o',fa/'reflect'],check=True)
def verify(mode):
    d=fa/'pso'
    if mode=='run':d.mkdir()
    paths={}
    for h in family:
        for route in ('msc','direct'):
            for slot in (0,1):
                src=library(h,route,'audit') if slot else lib(h,route)
                path=d/(h+'-'+route+'-'+str(slot)+'.metallib')
                if mode=='run':shutil.copyfile(src,path)
                assert sha(src)==sha(path)
                paths[path]=(h,route,slot)
    if mode=='run':
        with (fr/'reflect.csv').open('w') as f,(fr/'reflect.log').open('w') as e:
            sp.run([fa/'reflect',*paths],stdout=f,stderr=e,check=True,timeout=120)
        with (fr/'extract.log').open('w') as f:
            sp.run([root/'agx/scripts/extract',*sorted(d.glob('*.archive'))],stdout=f,check=True)
    lines=read(fr/'reflect.csv');assert len(lines)==len(paths)
    report=[]
    for row,(p,(h,route,slot)) in zip(lines,paths.items()):
        assert row['file']==p.name and row['width']=='32' and row['shared']=='0'
        assert int(row['mask'])==7+8*slot
        if slot:assert (row['slot'],row['access'],row['used'])==('3','1','1')
        else:assert row['slot']=='-1'
        native=Path(str(p)+'.archive.bin')
        report.append([h,route,slot,row['strict'],sha(p),native.stat().st_size,sha(native)])
    store_table(fr/'native.csv','hash route slot strict_reflection library bytes native',report,mode)
    print('strict pipelines',len(report),'strict reflections',sum(int(x[3]) for x in report))
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':build()
        else:verify(arg)
