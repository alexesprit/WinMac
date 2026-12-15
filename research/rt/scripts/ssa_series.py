"""Compiler-wide control passes. No dispatch outside a separately admitted fixture."""
from ssa_build import *
import ssa_air
modes=('local','compact')
def eligible():
    return Counter(z['hash'] for z in csv.DictReader((out/'guards.csv').open()) if z['result']=='eligible')
def emitted():
    h=identify('9a6e');wanted=eligible()
    path=out/'emitted.csv'
    existing={(z['hash'],z['mode']) for z in csv.DictReader(path.open())} if path.is_file() else set()
    with path.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not existing:w.writerow('hash mode sites bytes new identical reference'.split())
        for i,x in enumerate(rows):
            for m in (('off',*modes) if x in wanted else ('local',)):
                if (x,m) in existing:continue
                if x==h:
                    p=dest/f'{x}-{m}.dxil'
                    w.writerow([x,m,wanted[x] if m!='off' else 0,p.stat().st_size,sha(p),sha(p)==sha(file(x,'.dxil')),sha(file(x,'.dxil'))])
                else:w.writerow(case(x,m,live=x in wanted and m!='off'))
def verify():
    table=list(csv.DictReader((out/'emitted.csv').open()))
    candidates=eligible()
    assert len(table)==len(rows)+len(candidates)*2
    assert len({(x['hash'],x['mode']) for x in table})==len(table)
    counts=Counter()
    for z in table:
        h=z['hash'];m=z['mode'];key=h+'-'+m
        p=dest/(key+'.dxil')
        assert sha(p)==z['new'] and sha(file(h,'.dxil'))==z['reference']==rows[h]['dxhash']
        assert sha(p.with_suffix('.root'))==sha(file(h,'.root'))
        n=candidates[h] if m!='off' else 0
        assert (z['new']==z['reference'])==(n==0)
        assert int(z['sites'])==n and int(z['bytes'])==p.stat().st_size
        if n:
            assert p.with_suffix('.ssa').exists()
            assert p.with_suffix('.layout').read_bytes()==(direct/(h+'.layout')).read_bytes()
        counts[m,n>0]+=1
    print('verified',len(table),dict(counts),flush=True)
def generate(route,which):
    verify()
    names=[h+'-'+m for h in eligible() for m in which]
    missing=[n for n in names if not (dest/(n+('-typed.original.ll' if route=='msc' else '-rt.metallib'))).is_file()]
    for i in range(0,len(missing),12):
        batch=missing[i:i+12]
        if route=='msc':ssa_air.convert(batch)
        elif route=='direct':ssa_air.alternate(batch)
        else:raise ValueError(route)
        print(route,i+len(batch),len(missing),flush=True)
def archive(route,which):
    log=out/(route+'-bodies.csv')
    done={row['label'] for row in csv.DictReader(log.open())} if log.exists() else set()
    suffix='' if route=='msc' else '-rt'
    with log.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow('label hash mode sites width tg library bytes sha'.split())
        for h,n in eligible().items():
            for m in which:
                label=h+'-'+m
                if label in done:continue
                lib=dest/(label+suffix+'.metallib');arch=Path(str(lib)+'.archive')
                main=Path(str(arch)+'.bin')
                if h==identify('9a6e'):
                    orig=root/'rt/raw/resolve/typed/emit-verify'/(route+'-'+m+'.metallib')
                    assert sha(orig)==sha(lib)
                    for extra in ['.archive','.archive.bin','.archive.obj']:
                        shutil.copyfile(str(orig)+extra,str(lib)+extra)
                    width,tg='32','0'
                else:
                    if not arch.exists():
                        width,tg=sp.check_output([root/'msc/artifacts/archive-panel','32','1','1',lib],text=True).strip().split(',')
                        assert width=='32' and tg=='0'
                    else:width,tg='',''
                    if not main.exists():sp.run([root/'agx/scripts/extract',arch],check=True,stdout=sp.DEVNULL)
                w.writerow([label,h,m,n,width,tg,sha(lib),main.stat().st_size,sha(main)])
                print(route,label,main.stat().st_size,flush=True)
if __name__=='__main__':
    op=sys.argv[1]
    if op=='emit':emitted();verify()
    if op=='verify':verify()
    if op in ['msc','direct']:generate(op,sys.argv[2:] or modes)
    if op=='archive':archive(sys.argv[2],sys.argv[3:] or modes)
