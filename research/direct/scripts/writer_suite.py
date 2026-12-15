"""Apply the private AIR writer to independent MSC and direct RT libraries."""
from writer_case import *
import csv, json, re, shutil
for k in ('agx','air','rt','msc'):
    sys.path.insert(1,str(lab/k/'scripts'))
import upper_native as u
series = u.series
assert len(series)==131
first = {'9a6eb0b35e956927':'resolve','776d835da5ffa646':'gather'}
def ident(h,s):
    return first.get(h,h)+('' if s=='msc' else '-direct')
def dest(h,s,mode='formal'):
    return out/(ident(h,s)+'-'+mode+'2')
def selected(n):
    for q in series[:n]:
        for route in ('msc','direct'):
            yield q,route

def trycase(task,h,s,mode='formal'):
    p = dest(h,s,mode)
    stem = p.name
    source = u.lib(h,s)
    log = raw/(stem+'.log')
    if task=='run' and not log.exists():
        compile_one(ident(h,s),mode,source)
    text = log.read_text()
    assert text.startswith('input ') and ' '+sha(source)+' llc '+sha(out/mode/'llc')+'\n' in text
    assert (p/'input.bc').read_bytes()==unwrap(source.read_bytes())
    stat = json.loads(text.strip().split('stages ')[-1])
    msg = next((r.split('error: ')[-1] for r in text.splitlines() if 'error: ' in r or 'LLVM ERROR:' in r),'')
    lib = p/'output.metallib'
    ok = stat == [0,0,0,0]
    if ok:
        assert 'library '+sha(lib)+'\n' in text
        assert (p/'output.bc').read_bytes()==unwrap(lib.read_bytes())
        assert (p/'typed.ll').stat().st_size>64
    counts = re.search(r'Study views GEP (\d+) load (\d+) store (\d+) atomic (\d+)',text)
    return [h,s,sha(source),int(ok),':'.join(map(str,stat)),msg,*(counts.groups() if counts else ['']*4),sha(lib) if ok else '',sha(log)]
def build(task,n,mode='formal'):
    data=[]
    for q,s in selected(n):
        data.append(trycase(task,q['hash'],s,mode))
        if len(data)>5 and sum(not t[3] for t in data)>6:
            raise RuntimeError('stop and diagnose before accumulating failures')
    u.save(raw/f'{mode}-build-{n}.csv','hash route source pass stages error gep load store atomic library log',data,task)
    print(n,sum(r[3] for r in data),'of',len(data))
def capture(task,q,s,mode='formal'):
    h=q['hash'];p=dest(h,s,mode)
    lib=p/'output.metallib';a=Path(str(lib)+'.archive')
    stamp=raw/(p.name+'.limits')
    if not trycase('audit',h,s,mode)[3]:return
    if task=='run' and not stamp.exists():
        argv=[lab/'msc/artifacts/archive-panel',*q['geometry'].split('x'),lib]
        z=subprocess.run(argv,capture_output=True,text=True,timeout=90)
        if z.returncode:
            (raw/(p.name+'.refusal')).write_text(z.stdout+'\n'+z.stderr)
            z.check_returncode()
        subprocess.run([lab/'agx/scripts/extract',a],stdout=subprocess.DEVNULL,check=True)
        stamp.write_text(z.stdout)
    width,tg=map(int,stamp.read_text().strip().split(','))
    assert width==32
    def item(f):
        b=u.native_path(f)
        rec=u.info(b.with_suffix('.obj'))
        assert Path(str(f)+'.archive').read_bytes().count(rec['main'])==1
        return [*u.identify(f),len(rec['prefix']),hashlib.sha256(rec['prefix']).hexdigest(),
                len(rec['relocs']),hashlib.sha256(rec['__GPU_METADATA']).hexdigest(),sha(b.with_suffix('.obj'))]
    ref=item(u.lib(h,s));alt=item(lib)
    return [h,q['family'],s,mode,q['geometry'],width,tg,sha(lib),sha(a),*ref,*alt,
            *[int(ref[i]==alt[i]) for i in (0,5,7,8)],*[alt[i]-ref[i] for i in (1,2,3)]]
def native(task,n,mode='formal'):
    data=[]
    for i,(q,s) in enumerate(selected(n)):
        line=capture(task,q,s,mode)
        if line:data.append(line)
        if i%20==19:print(i+1,len(data),flush=True)
    names='main bytes f0 f14 prefix_bytes prefix relocations metadata obj'
    before=' '.join('original_'+k for k in names.split())
    u.save(raw/f'{mode}-native-{n}.csv','hash family route mode geometry simd tg library archive '+before+' '+names+
           ' same_main same_prefix same_metadata same_obj delta_bytes delta_f0 delta_f14',data,task)
    print(n,len(data),'same main / prefix / object',*(sum(q[i] for q in data) for i in (-7,-6,-4)))

if __name__=='__main__':
    action,task,n,*mk=sys.argv[1:]
    assert task in ('run','audit')
    {'build':build,'native':native}[action](task,int(n),*mk)
