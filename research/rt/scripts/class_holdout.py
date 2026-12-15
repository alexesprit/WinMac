"""Frozen Gather transformation on the untimed 25, plus strict base PSOs.
Only independent compile/reflect evidence, no dispatch here.
"""
from class_compile import *
import family_air as transform
import traceback
slots=cg/'slots';proofs=cr/'slots'
for d in (slots,proofs):d.mkdir(exist_ok=True)
def isolated(fn):
    return FunctionType(fn.__code__,dict(fn.__globals__,fa=slots,fr=proofs,lib=libpath))
def slotlib(h,route):
    if h in family:return transform.library(h,route,'audit')
    return slots/f'{h}-{route}-slot.metallib'
def guarded(mode):
    results=[]
    for h in fresh:
        if h==classify:continue
        for route in ('msc','direct'):
            try:
                s=textpath(h,route).read_text()
                result=transform.separate(s,route)
                result=isolated(transform.promote)(h,route,result,mode)
                f=isolated(transform.compile_air)(h,route,result,h+'-'+route+'-slot',mode)
                assert f==slotlib(h,route)
            except Exception as exc:
                if mode=='build':(proofs/f'{h}-{route}.err').write_text(traceback.format_exc())
                results.append([h,route,'reject',type(exc).__name__,''])
            else:results.append([h,route,'pass',sha(f),sha(f.with_suffix('.ll'))])
    store_table(proofs/'tests.csv','hash route result source_or_failure ll',results,'run' if mode=='build' else mode)
    print(Counter((q[1],q[2]) for q in results))
def reflect(mode):
    ps=cg/'native'
    ps.mkdir(exist_ok=True)
    files={}
    for h in fresh:
        for route in ('msc','direct'):
            for slot in range(1+(h!=classify)):
                src=slotlib(h,route) if slot else libpath(h,route)
                if not src.exists():
                    assert slot==1
                    continue
                f=ps/f'{h}-{route}-{slot}.metallib'
                if mode=='reflect' and not f.exists():shutil.copyfile(src,f)
                assert sha(src)==sha(f)
                files[f]=(h,route,slot)
    if mode=='reflect':
        for j,i in enumerate(range(0,len(files),16)):
            z=proofs/f'native-{j}.csv'
            work=list(files)[i:i+16]
            if not z.exists() or len(read(z))!=len(work):
                with z.open('w') as f,z.with_suffix('.log').open('w') as e:
                    sp.run([fa/'reflect',*work],stdout=f,stderr=e,check=True,timeout=240)
            if not all(Path(str(p)+'.archive.bin').exists() for p in work):
                with z.with_suffix('.extract').open('w') as f:
                    sp.run([root/'agx/scripts/extract',*[str(p)+'.archive' for p in work]],stdout=f,check=True)
            print(j,len(work),flush=True)
    lines=[q for j in range((len(files)+15)//16) for q in read(proofs/f'native-{j}.csv')]
    results=[]
    assert len(lines)==len(files)
    for row,(f,(h,route,slot)) in zip(lines,files.items()):
        assert row['file']==f.name and row['width']=='32' and row['shared']=='0'
        mask=int(row['mask'])
        if h!=classify:assert mask==7+slot*8
        if slot:assert (row['slot'],row['access'],row['used'])==('3','1','1')
        else:assert row['slot']=='-1'
        nat=Path(str(f)+'.archive.bin')
        results.append([h,route,slot,row['strict'],mask,sha(f),nat.stat().st_size,sha(nat)])
    store_table(proofs/'native.csv','hash route slot strict mask library bytes body',results,'run' if mode=='reflect' else mode)
    print('strict PSOs',len(results),'reflections',sum(int(x[3]) for x in results),Counter(x[4] for x in results))
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='audit' or arg=='build':guarded(arg)
        if arg=='audit' or arg=='reflect':reflect(arg)
