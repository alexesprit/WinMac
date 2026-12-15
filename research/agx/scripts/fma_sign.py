"""FMA input-sign markers to localize AIR sites without touching executable code."""
from fma_map import *
def plan(full=False):
    groups=range(64) if full else [0,1,17,36,63]
    for op in ['add','mul']:
        for i in groups:yield op+f'{i:02}',op,[i]
        yield op+'all',op,list(range(64))
def make_sign(full=False):
    text=original()
    pairs=list(identify(text))
    for label,op,sites in plan(full):
        dest=work/label
        if dest.with_suffix('.metallib').is_file():continue
        test=text
        for k in sites:
            old=pairs[k][0]
            head,params=old.split('@air.fma.f32(')
            before,end=params.split(')',1)
            args=before.split(', ')
            pos=2 if op=='add' else 0
            var=f'%flip.{k}'
            neg=f'  {var} = fneg {args[pos]}\n'
            args[pos]='float '+var
            new=neg+head+'@air.fma.f32('+', '.join(args)+')'+end
            test=test.replace(old,new)
        assert test.count(' = fneg float ')-text.count(' = fneg float ')==len(sites)
        write(str(src),str(dest),'verify',test)
def compile_sign(full=False):
    for label,_,_ in plan(full):
        lib=work/(label+'.metallib')
        if path(label).is_file():continue
        info=sp.check_output([root/'msc/artifacts/archive-panel','16','16','1',lib],text=True)
        assert info.strip()=='32,16384',info
        sp.run([root/'agx/scripts/extract',str(lib)+'.archive'],stdout=sp.DEVNULL,check=True)
        print(label,flush=True)
def analyze_sign(full=False):
    b=path('same').read_bytes()
    with (raw/('sign-all.csv' if full else 'sign-pilot.csv')).open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('variant sites bytes sha delta mismatches first_changes'.split())
        for label,_,sites in plan(full):
            d=path(label).read_bytes()
            indices=diffs(b,d)
            edits=' '.join(f'{i}:{b[i]:02x}>{d[i]:02x}' for i in indices[:8])
            w.writerow([label,len(sites),len(d),hashlib.sha256(d).hexdigest(),len(d)-len(b),len(indices),edits])
            print(label,len(d)-len(b),len(indices),edits)
if __name__=='__main__':
    full='full' in sys.argv
    if 'build' in sys.argv:make_sign(full)
    if 'archive' in sys.argv:compile_sign(full)
    if 'check' in sys.argv:analyze_sign(full)
