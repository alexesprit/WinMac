"""Separate comparisons on every binary32 pattern, bounded CPU/GPU staging memory."""
import sys,csv,json,struct,math
from pathlib import Path
p=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(p/'rt/scripts'))
from gather import folder,gpu,compile_ir,sha,sp
d=p/'air/artifacts/sweep'
raw=p/'air/raw'
full=p/'direct/artifacts/full'
programs=[folder/'predicate.metallib']+[full/f'round.{k}.metallib' for k in ['signed','demand','intstock','air']]
def build():
    d.mkdir(exist_ok=True)
    s=gpu()
    # Ordered equality, unsigned shifted bits and signless IEEE zero as negative control.
    s=s[:s.index('  %o2 =')]+'''  %p = getelementptr float, float addrspace(1)* %inputs, i32 %idx
  %x = load float, float addrspace(1)* %p, align 4
  %raw = bitcast float %x to i32
  %ftz = fcmp oeq float %x, 0.000000e+00
  %sh = shl i32 %raw, 1
  %tiny = icmp ult i32 %sh, 16777216
  %zero = icmp eq i32 %sh, 0
  %b0 = zext i1 %ftz to i32
  %b1 = select i1 %tiny, i32 2, i32 0
  %b2 = select i1 %zero, i32 4, i32 0
  %lo = or i32 %b0, %b1
  %dst = or i32 %lo, %b2
  %ptr = getelementptr i32, i32 addrspace(1)* %outputs, i32 %idx
  store i32 %dst, i32 addrspace(1)* %ptr, align 4
  ret void
'''+s[s.index('\n}\n')+1:]
    compile_ir('predicate',s)
    sp.run(['clang','-O3','-fobjc-arc','-Wall','-framework','Foundation','-framework','Metal',p/'air/src/sweep.m','-o',d/'run'],check=True)
def active(n):return programs+([full/'round.metallib'] if n==1024 else [])
def endpoint(w,mask):
    if mask:return 3*int((w&0x7f800000)==0)+4*int((w&0x7fffffff)==0)
    f=struct.unpack('<f',struct.pack('<I',w))[0]
    if math.isnan(f):return 0x7fc00000
    try:h=struct.unpack('<e',struct.pack('<e',f))[0]
    except OverflowError:h=math.copysign(math.inf,f)
    return struct.unpack('<I',struct.pack('<f',h))[0]
def run(label,n):
    programs=active(n)
    out=d/label;out.mkdir()
    (out/'inputs.json').write_text(json.dumps({k.name:sha(k) for k in programs},indent=2))
    with (raw/f'{label}.csv').open('w') as f:
        sp.run([d/'run',out,str(n),*programs],stdout=f,check=True)
    sp.run([p/'agx/scripts/extract',*sorted(out.glob('*.archive'))],stdout=sp.DEVNULL,check=True)
    check(label,n)
def check(label,n):
    programs=active(n)
    rows=list(csv.DictReader((raw/f'{label}.csv').open()))
    assert len(rows)==len(programs)*n
    assert json.loads((d/label/'inputs.json').read_text())=={k.name:sha(k) for k in programs}
    for j,pgm in enumerate(programs):
        part=rows[j::len(programs)]
        for k,x in enumerate(part):
            assert int(x['batch'])==k and int(x['kernel'])==j and int(x['words'])==2**22
            for pos in ['first','last']:
                assert int(x[pos+'_output'],16)==endpoint(int(x[pos],16),j==0)
            assert x['errors']==x['canary_errors']=='0',x
            if n==1024:
                assert int(x['first'],16)==k<<22 and int(x['last'],16)==((k+1)<<22)-1
        print(pgm.name,len(part)*2**22,'words',sum(int(z['errors']) for z in part),'wrong',sum(int(z['canary_errors']) for z in part),'guard')
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':build()
        elif arg=='pilot':run('sweep-test',4)
        elif arg=='full':run('sweep-all',1024)
        elif arg=='check':check('sweep-all',1024)
        else:raise ValueError(arg)
