"""Discriminate true volatile SSA operations from descriptors and from resource calls."""
import re,sys
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'agx/scripts'))
from cohort import series,file,focus,sha,save,rows
log=root/'msc/raw/lifetime';dest=root/'msc/artifacts/lifetime'
for d in log,dest:d.mkdir(exist_ok=True)
direct=root/'direct/artifacts/rt';replay=root/'replay/artifacts'
def units():
    for q in series:
        h=q['hash']
        yield h,q['family'],file(h,'.dxil.dis'),file(h,'-typed.original.ll'),direct/(h+'-rt-final.ll')
    for h,group in [('current','MatMul'),('A-hair','HairOnly'),('A-nohair','lighting')]:
        yield h,group,replay/(h+'.dxil.dis'),replay/(h+'-typed.original.ll'),None
def entries():
    for key,fam,*paths in units():
        for stage,p in zip(['dxil','msc','direct'],paths):
            if p:yield key,fam,stage,p
calls=re.compile(rb'\bcall [^\n@]*@([\w.]+)\(')
ordinary=re.compile(rb'\bload (?:volatile )?([^,\n]+), [^\n]*?addrspace\((\d)\)\* %')
def inspect(key,fam,stage,p):
    raw=p.read_bytes()
    code=raw.split(b'define void @main(',1)[1].split(b'\n}',1)[0]
    c=Counter(q.decode() for q in calls.findall(code))
    per=Counter(int(z) for ty,z in ordinary.findall(code))
    def number(prefix):return sum(v for k,v in c.items() if k.startswith(prefix))
    scalar=code.count(b' = load ');vol=code.count(b'volatile')
    mem=sum(code.count(x) for x in [b'load volatile ',b'store volatile '])
    colls=number(('air.simd','air.quad','dx.op.wave','dx.op.quad'))
    has_atom=number(('air.atomic','dx.op.atomic'))+code.count(b'atomicrmw ')+code.count(b'cmpxchg ')
    barrier=sum(v for k,v in c.items() if 'barrier' in k.lower() or 'fence' in k.lower())
    row=[key,fam,stage,sha(p),vol,mem,scalar,per[1],per[2],per[3],scalar-sum(per.values()),code.count(b' store '),
         number(('air.read_texture','dx.op.textureLoad','dx.op.bufferLoad')),
         number(('air.sample','air.gather','dx.op.sample','dx.op.textureGather')),
         number('dx.op.rawBufferLoad'),barrier,has_atom,colls,number(('air.convert.f.f32.f.f16','dx.op.legacyF16ToF32'))]
    return row,c
def census(mode):
    table=[];api=Counter()
    for k,f,s,p in entries():
        data,c=inspect(k,f,s,p)
        table.append(data)
        for op,v in c.items():api[f,s,op]+=v
    save(log/'memory.csv','key family stage sha volatile_tokens vol_ops loads device constant shared other stores texture samples raw barrier atomics collectives widen',table,mode)
    save(log/'intrinsics.csv','family stage operation count',[[*k,v] for k,v in sorted(api.items())],mode)
    print(len(table),'modules')
    for f,s in sorted({(q[1],q[2]) for q in table}):
        d=[q for q in table if q[1:3]==[f,s]]
        print(f,s,len(d),[sum(q[i] for q in d) for i in range(4,len(d[0]))])
if __name__=='__main__':census(sys.argv[1])
