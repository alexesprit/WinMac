"""Identify which of the dozens of loop visits really change IR before compiling PSOs."""
from loop_panel import *
import gzip
h=targets[0]
section=work/h/'slice';section.mkdir(exist_ok=True)
locus=raw/'slice';locus.mkdir(exist_ok=True)
def cut(task,n,arm='stock',unit=h):
    dest=(work/unit/'slice');dest.mkdir(exist_ok=True)
    if arm=='stock' and unit==h and n in (-1,2):
        file=dest/f'cut{n}.bc';msg=raw/f'cut{n}.log'
    else:
        file=dest/f'{arm}-{n}.bc';msg=locus/f'{unit}-{arm}-{n}.log'
    if task=='run' and not file.exists():
        b,trace=invoke(unwrap(source(unit,arm).read_bytes()),'lsr',['-opt-bisect-limit='+str(n)])
        file.write_bytes(b);msg.write_bytes(trace)
    b=file.read_bytes()
    info=msg.read_text()
    passes=re.findall(r'^BISECT: (NOT )?running pass \((\d+)\) (\w+) on ',info,re.M)
    assert len(passes)>65
    assert [z[2] for z in passes[:2]]==['LoopSimplifyPass','LCSSAPass']
    assert all(z[2]=='LoopStrengthReducePass' for z in passes[2:])
    assert sum(not v[0] for v in passes)==(n if n>=0 else len(passes))
    if n in (-1,2):
        assert b==unwrap(lib(unit,arm,'lsr' if n<0 else 'closed').read_bytes())
    return file,msg
def trace_changes(task,arm,unit=h):
    p=locus/f'{unit}-{arm}.log.gz'
    if task=='run' and not p.exists():
        b,log=invoke(unwrap(source(unit,arm).read_bytes()),'lsr',['-opt-bisect-limit=-1','-print-changed=quiet'])
        assert b==unwrap(lib(unit,arm,'lsr').read_bytes())
        p.write_bytes(gzip.compress(log,compresslevel=2))
    lines=gzip.decompress(p.read_bytes()).decode().splitlines()
    print(len(lines),sum('***' in x for x in lines),p.stat().st_size)
    data=[];num=0;name=''
    for i,line in enumerate(lines):
        m=re.match(r'BISECT: running pass \((\d+)\) (\w+) on (.*)',line)
        if m:num=int(m[1]);name=m[3]
        if 'IR Dump After' in line:
            data.append([unit,arm,num,name,i,line[:200]])
    print(len(data),[(r[2],r[3][:46]) for r in data][:15])
    save(locus/f'{unit}-{arm}-changes.csv','hash arm number target index change',data,task)
if __name__=='__main__':
    task,arm=sys.argv[1:3];unit=sys.argv[3] if len(sys.argv)>3 else h
    for n in (-1,2):cut(task,n,arm,unit)
    trace_changes(task,arm,unit)
