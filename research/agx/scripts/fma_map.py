"""Deliberately different arithmetic in an isolated AIR copy.
This is a native attribution control, never an equivalent optimization.
"""
from pathlib import Path
import csv,sys,subprocess as sp,re,hashlib
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'air/scripts'))
from passes import write
work=root/'agx/artifacts/fma-map'
work.mkdir(exist_ok=True)
raw=root/'agx/raw'
src=root/'replay/artifacts/stock-exact'
def original():return src.with_suffix('.ll').read_text()
def identify(text):
    widen=dict(re.findall(r'  (%\d+) = call [^\n]*?float @air.convert.f.f32.f.f16\(half (%\d+)\)\n',text))
    pairs=re.compile(r'  (%\d+) = call ([^\n]*)float @air.fma.f32\(float (%\d+), float (%\d+), float (%\d+)\)\n  (%[-.\w]+) = fptrunc float \1 to half\n')
    cases=list(pairs.finditer(text))
    assert len(cases)==text.count('float @air.fma.f32(')-1==64,(len(cases),text.count('@air.fma.f32('))
    for m in cases:
        res,flags,x,y,z,cast=m.groups()
        assert len(re.findall(res+r'(?![0-9])',text))==2,(res,'other uses')
        operands=', '.join('half '+widen[q] for q in (x,y,z))
        replacement=f'  {res} = call {flags}half @air.fma.f16({operands})\n  {cast} = select i1 true, half {res}, half {res}\n'
        yield m[0],replacement
def choices(more=False):
    yield 'same',[]
    yield 'all',list(range(64))
    if more:
        for i in range(64):yield f'only{i:02}',[i]
    else:
        for i in [0,17,63]:yield f'only{i:02}',[i]
        yield 'even',list(range(0,64,2))
def make(more):
    text=original()
    pairs=list(identify(text))
    marker='declare float @air.fma.f32(float, float, float) local_unnamed_addr #1'
    assert text.count(marker)==1 and '@air.fma.f16(' not in text
    for label,sites in choices(more):
        dest=work/label
        if dest.with_suffix('.metallib').is_file():continue
        test=text.replace(marker,marker+'\ndeclare half @air.fma.f16(half, half, half) local_unnamed_addr #1')
        for k in sites:test=test.replace(*pairs[k])
        write(str(src),str(dest),'verify',test)
        actual=dest.with_suffix('.ll').read_text()
        assert actual.count('half @air.fma.f16(')==1+len(sites)
def path(name):return (work/name).with_suffix('.metallib.archive.bin')
def archive(more):
    for label,_ in choices(more):
        if path(label).is_file():continue
        lib=work/(label+'.metallib')
        width,tg=sp.check_output([root/'msc/artifacts/archive-panel','16','16','1',lib],text=True).strip().split(',')
        assert width=='32'
        sp.run([root/'agx/scripts/extract',str(lib)+'.archive'],stdout=sp.DEVNULL,check=True)
        print(label,width,tg,flush=True)
def diffs(x,y):
    return [i for i,(l,r) in enumerate(zip(x,y)) if l!=r]
def analyze(more):
    b=path('same').read_bytes()
    assert b==src.with_suffix('.metallib.archive.bin').read_bytes()
    with (raw/('fma-attribution-all.csv' if more else 'fma-attribution.csv')).open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('case sites size sha mismatches prefix suffix prefix_examples'.split())
        for label,sites in choices(more):
            d=path(label).read_bytes()
            diff=diffs(b,d);end=diffs(b[::-1],d[::-1])
            prefix=diff[0] if diff else len(b);suffix=end[0] if end else len(b)
            samples=' '.join(f'{i}:{b[i]:02x}>{d[i]:02x}' for i in diff[:8])
            w.writerow([label,len(sites),len(d),hashlib.sha256(d).hexdigest(),len(diff),prefix,suffix,samples])
            print(label,len(d),len(diff),prefix,suffix,samples)
if __name__=='__main__':
    more='full' in sys.argv
    if 'build' in sys.argv:make(more)
    if 'archive' in sys.argv:archive(more)
    if 'check' in sys.argv:analyze(more)
