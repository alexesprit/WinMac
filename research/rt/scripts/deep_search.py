"""CPU-only deterministic input ablations on the 9a6e deep branch."""
from deep_cpu import *
from contextlib import redirect_stdout
import io,math
def word(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def buf(i,b,x,n=1):
    assert b%4==0
    return 0,i,b//4,word(x),n
def image(i,colors):return [(2,i,j,word(x),1) for j,x in enumerate(colors)]
def cfg(tag):return [tuple(map(int,l.split())) for l in (raw/tag/'input.cfg').read_text().splitlines()]
seed=[(0,97,1,179,1),(3,0,0,2,1),buf(282,24,1),buf(65,1756,1),buf(65,1792,2)]
gain=seed+[buf(58,4,1)]
colors=[.125,.25,.5,.75]
def explore():
    assert cfg('deep6')==seed
    textures=[0,102,151,153,155,162,165,173,179]
    batch=[p for i in textures for p in image(i,colors)]
    vectors=[buf(65,1912+4*j,x) for j,x in enumerate(colors)]
    yield 'gain',gain
    for i in textures:yield 't'+str(i),gain+image(i,colors)
    yield 'color',gain+batch
    yield 'end',gain+vectors
    yield 'last',gain+batch+vectors
    for i in [65,68,282,199,58]:
        offsets=sorted({int(l.split('index')[1]) for l in (raw/'deep6/cpu.log').read_text().splitlines() if l.startswith('read ') and ' s%d index'%i in l})
        for off in offsets:
            for n in [4]:
                yield f's{i}-{off}',gain+batch+vectors+[buf(i,off,.5,n)]
def search(name,gen,n=1):
    report=raw/(name+'.csv');seen={row['label'] for row in csv.DictReader(report.open())} if report.exists() else set()
    with report.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow('label status steps blocks pixels unique first min max positive hash'.split())
        for name2,items in gen:
            label=name+'-'+name2
            if label in seen:continue
            with redirect_stdout(io.StringIO()):p=run(label,2,n,0,True,items)
            if p.returncode!=0:
                w.writerow([label,p.returncode,*(['']*8),p.stderr.splitlines()[-1][:120]]);continue
            file=raw/label/'ref-294.bin'
            data=list(struct.iter_unpack('<4f',file.read_bytes()))
            valid=[v for v in data if v!=(2.,3.,4.,5.)]
            rgb=[x for vals in valid for x in vals[:3]]
            m=re.search(r'steps=(\d+) blocks=(\d+)',p.stderr)
            note=[label,0,*m.groups(),len(valid),len(set(valid)),str(valid[:1]),min(rgb,default=0),max(rgb,default=0),sum(x>0 and math.isfinite(x) for x in rgb),sha(file)]
            if not all(math.isfinite(x) for x in rgb):note[1]='nonfinite'
            w.writerow(note)
    report_summary(report)
def report_summary(report):
    rows=list(csv.DictReader(report.open()))
    print(report,Counter(x['status'] for x in rows))
    candidates=[z for z in rows if z['status']=='0' and int(z['positive'])>0]
    print('nonzero cases',len(candidates))
    for item in candidates[:7]:print(item['label'],item['blocks'],item['first'])
if __name__=='__main__':search('sweep',explore())
def color(exp=.5):
    return gain+[buf(65,1912+4*j,x) for j,x in enumerate(colors)]+[buf(65,1928,exp,4)]
def simplify():
    yield 'zero',color()
    for i in [0,102,151,153,155,162,165,173,179]:
        yield 't'+str(i),color()+image(i,colors)
    for mask in range(16):
        yield 'ch'+str(mask),color()+image(0,[x if mask>>j&1 else 0 for j,x in enumerate(colors)])
    for j in range(4):
        yield 'lane'+str(j),color()+image(0,colors)+[buf(65,1928+4*j,0)]
if __name__=='__main__' and 'simple' in sys.argv:search('simple',simplify())
