"""Test one matched eight-library panel, including the numerically wrong control."""
from nested_air import *
import io
from contextlib import redirect_stdout
def name(label,n,order):return f'device-{label}-{n}-{order}'
def pool(order):
    a={s+'-'+k:path(s,k) for k in policies for s in stages}
    return dict(list(a.items())[::-1]) if order=='b' else a
def hostenv():
    env=dict(vars(device),space=atlas,focus=focus,save=ledger)
    for fname in ('check7','run7'):
        fn=env[fname];env[fname]=FunctionType(fn.__code__,env,argdefs=fn.__defaults__)
    return env
def submit(way,label,n,order):
    assert order in ('check','a','b')
    v=admit(label,n)
    t=name(label,n,order);d=ledger/t
    time=order!='check';libs=pool(order)
    first=ledger/name('lit-shift',1,'check')
    if d==first:exe=b/'device'
    else:
        assert all(sha(first/(k+'.metallib'))==sha(p) for k,p in libs.items())
        os.environ['SIBLING_ARCHIVES']=str(first)
        exe=(home/'warm-panel6') if time else atlas/'reuse'
    env=hostenv()
    if way=='run' and not d.exists():
        with redirect_stdout(io.StringIO()):
            env['run7'](t,label,n,reps=5 if time else 1,timer=time,admission=admit,pool=libs,exe=exe,strict=False)
    meta=json.loads((d/'run.json').read_text())
    assert meta['proof']==v and meta['n']==n and meta['key']==label and meta['libs']==list(libs)
    assert meta['timer']==time and meta['args'][0]==str(exe) and meta['args'][2]==str(atlas/(focus+'.slots'))
    with redirect_stdout(io.StringIO()):table=env['check7'](t,False)
    baseline={};out=[]
    for j,r in enumerate(table):
        key=r[1]
        assert sha(d/(key+'.metallib'))==sha(libs[key]) and r[13]==0 and r[5]==0
        assert sha(d/(key+'.metallib.archive'))==sha(first/(key+'.metallib.archive'))
        assert r[12]==sha(first/(key+'.metallib.archive.bin'))
        if time:assert r[14]==6 and r[15]>0
        f=d/f'gpu-{j}-292.bin'
        baseline[key]=struct.unpack('<32768I',f.read_bytes())
    for r in table:
        key=r[1];s,k=key.split('-')
        x=baseline[key]
        def diff(z):return sum(a!=c for a,c in zip(x,z))
        row=[label,order,n,key,r[8],diff(words(where(label,n,k),292)),diff(baseline[s+'-stock']),diff(baseline['msc-'+k]),r[11],r[12],*(r[14:] if time else ['']*4)]
        out.append(row)
    print(label,order,n,*[f'{r[3]}={r[4]}/{r[5]}/{r[6]}/{r[7]}' for r in out],flush=True)
    return out
def sweep(way,n,order,only):
    q=only or ['lit-shift',*[v for v in labels if v!='lit-shift']]
    path=ledger/f"compare-{n}-{order}{'-some' if only else ''}.csv"
    with path.open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('label order groups path cpu_stock cpu_self gpu_stock gpu_msc bytes native samples min med max'.split())
        for lab in q:w.writerows(submit(way,lab,n,order))
if __name__=='__main__':sweep(sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4:])
