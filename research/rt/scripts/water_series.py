"""Evaluate the descriptor extension broadly. Unadmitted programs stop at PSO creation."""
from water_emit import *
import ssa_series
focus=identify('9a6e')
def eligible():
    target=Counter(z['hash'] for z in csv.DictReader((l/'shapes.csv').open()) if z['form']=='single' and z['kind']=='1' and z['fields']=='0')
    assert len(target)==124 and max(target.values())==1
    return target
def unif(source):
    # Use emitted true constant tokens, including the printed sign of i1.
    true=set(re.findall(r'^(c[0-9]+) i1 int -1$',source,re.M))
    return sum(v in true for v in re.findall(r' call dx.op.createHandleFromHeap [^\n]+ (c[0-9]+)$',source,re.M))
def cases():
    target=eligible()
    for h in rows:
        for opt in (('width','width-local') if h==focus else ('width',)):yield h,opt
def build_series(mode):
    target=eligible();hit=Counter()
    with (l/'emit.csv').open('w',buffering=1) as log:
        w=csv.writer(log);w.writerow('hash mode sites original new dxil live original_first first original_nonuniform nonuniform'.split())
        for h,opt in cases():
            label=h+'-'+opt;p=b/(label+'.dxil')
            if mode=='emit' and not p.exists():emit(h,opt)
            msg=(l/(label+'.log')).read_text()
            n=msg.count('width proof ')
            assert n<=1 and n<=target[h],(h,n)
            assert sha(file(h,'.dxil'))==rows[h]['dxhash']
            assert sha(p.with_suffix('.layout'))==sha(direct/(h+'.layout'))
            assert sha(p.with_suffix('.root'))==sha(file(h,'.root'))
            before=direct/(h+'.ssa')
            old=before.read_text();path=p.with_suffix('.ssa');new=path.read_text()
            first=lambda t:t.count('call dx.op.waveReadLaneFirst.i32')
            assert first(old)-first(new)==n+int(opt=='width-local'),(h,n)
            assert unif(new)-unif(old)==n,(h,n)
            assert (sha(file(h,'.dxil'))!=sha(p))==bool(n)
            assert bool(n)==(sha(before)!=sha(path))
            w.writerow([h,opt,n,rows[h]['dxil'],p.stat().st_size,sha(p),sha(path),first(old),first(new),unif(old),unif(new)])
            hit[opt,n]+=1
    print(hit,flush=True)
def active():
    return [z['hash']+'-'+z['mode'] for z in csv.DictReader((l/'emit.csv').open()) if z['sites']=='1']
def convert(names):
    txt=(root/'msc/scripts/convert.py').read_text().replace('base=Path(__file__).resolve().parents[2]','base=Path(__file__).resolve().parents[3]')
    txt=txt.replace("work=base/'msc/artifacts'","work=base/'rt/artifacts/water'").replace("folder=base/'replay/artifacts'","folder=work")
    tool=b/'convert.py';tool.write_text(txt)
    sp.run([sys.executable,tool,*names],check=True)
def generate(route,names):
    if route=='direct':
        import rt_air
        rt_air.a=b
    wanted=names or active()
    missing=[n for n in wanted if not (b/(n+('-typed.original.ll' if route=='msc' else '-rt.metallib'))).exists()]
    for i in range(0,len(missing),16):
        group=missing[i:i+16]
        if route=='msc':convert(group)
        else:
            for n in group:rt_air.generate(n)
        print(route,i+len(group),len(missing),flush=True)
if __name__=='__main__':
    op=sys.argv[1]
    if op in ['emit','verify']:build_series(op)
    if op in ['direct','msc']:generate(op,sys.argv[2:])
