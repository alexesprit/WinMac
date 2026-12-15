"""Test the archived MatMul marker family outside the original allocation.
Use fneg markers on all 64 addends. Evaluate the recognizer before fitting variants.
"""
from fma_map import *
import shutil
from collections import Counter
panel=work/'panel'
panel.mkdir(exist_ok=True)
programs=['current','dselect','stock-exact','scope-dx','scope-off','stock-exact-tile2','scope-dx-tile2',
          'scope-off-tile2','view-bounded-relaxed-local','view-bounded-relaxed-local-tile2']
def files(key):
    home=src.parent/key
    text=next(p for ext in ['.ll','-typed.original.ll'] if (p:=Path(str(home)+ext)).is_file()).read_text()
    return home,text
def altered(text,subset):
    # Select by occurrence within this same IR. No numbering inference across modules.
    rx=re.compile(r'^  (%[-.\w]+) = call [^\n]*?float @air.fma.f32\(float [^,]+, float [^,]+, float (%[-.\w]+)\)$',re.M)
    sites=list(rx.finditer(text))
    assert len(sites)==64
    for i in reversed(sorted(subset)):
        m=sites[i];old=m[0]
        prefix=f'  %sign.{i} = fneg float {m[2]}\n'
        new=prefix+old[:old.rfind(' ')]+' '+f'%sign.{i})'
        text=text[:m.start()]+new+text[m.end():]
    return text
def build_one(key,group,sites):
    path=panel/(key+'-'+group)
    if path.with_suffix('.metallib').is_file():return
    home,text=files(key)
    if group=='original':
        shutil.copyfile(home.with_suffix('.metallib'),path.with_suffix('.metallib'))
    else:write(str(home),str(path),'verify',altered(text,sites))
def archive_one(key,group):
    lib=panel/(key+'-'+group+'.metallib')
    ar=Path(str(lib)+'.archive')
    if Path(str(ar)+'.bin').is_file():return
    value=sp.check_output([root/'msc/artifacts/archive-panel','16','16','1',lib],text=True).strip()
    assert value.startswith('32,'),value
    sp.run([root/'agx/scripts/extract',ar],stdout=sp.DEVNULL,check=True)
def bins(key,group):
    return (panel/(key+'-'+group+'.metallib.archive.bin')).read_bytes()
def candidates(b,strict):
    for i in range(0,len(b)-12,2):
        if b[i]&7!=1 or b[i+2]&7!=6 or b[i+4] not in [0x81,0xc1,0x83]:continue
        if strict and (b[i]&8 or b[i+1]&1 or b[i+3]&1 or b[i+6]&~20 or b[i+7]&~21):continue
        yield i+4
def assess():
    with (raw/'fma-panel.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('archive bytes sites delta diffs all_bit4 loose_hits loose_correct strict_hits strict_correct original marked'.split())
        for key in programs:
            b=bins(key,'original')
            previous=src.parent/(key+'.metallib.archive.bin')
            if previous.exists():assert previous.read_bytes()==b,key
            test=bins(key,'all')
            ix=set(diffs(b,test))
            loose=set(candidates(b,False));strict=set(candidates(b,True))
            usable=len(b)==len(test) and all(b[i]^test[i]==16 for i in ix)
            stats=[key,len(b),64,len(test)-len(b),len(ix),usable,len(loose),len(loose&ix) if usable else '',
                   len(strict),len(strict&ix) if usable else '']
            w.writerow([*stats,hashlib.sha256(b).hexdigest(),hashlib.sha256(test).hexdigest()])
            print(*stats)
if __name__=='__main__':
    for key in programs:
        for group,sites in [('original',[]),('all',range(64))]:
            if 'build' in sys.argv:build_one(key,group,sites)
            if 'archive' in sys.argv:archive_one(key,group)
    if 'check' in sys.argv:assess()
