"""Offline heuristic for fixed, pure single-block LDS/FMA reduction loops.
Only attaches an LLVM hint. Never removes a guard, changes an address, or touches an instruction.
"""
from passes import write
from pathlib import Path
import sys,json,re,collections
root=Path(__file__).resolve().parents[2]
out=root/'replay/artifacts'
V=r'%[-.$_a-zA-Z0-9]+'
def blocks(text):
    # Restrict to one verified compute definition in the Apple typed printer.
    if text.count('define ')!=1 or '!air.kernel' not in text:return
    for m in re.finditer(r'^([-.$_a-zA-Z0-9]+):[^\n]*\n((?:  [^\n]+\n)+)',text,re.M):
        head='%'+m[1];lines=m[2].splitlines()
        br=re.fullmatch(r'  br i1 ('+V+'), label ('+V+'), label ('+V+')',lines[-1])
        if br and head in br.groups()[1:]:
            yield head,lines,m.end()-1,br.groups()
def counter(defs,head,value):
    m=re.fullmatch(r'icmp (eq|ugt) i32 ('+V+'), ([0-9]+)',defs.get(value,''))
    if not m:return
    cond,step,limit=m[1],m[2],int(m[3])
    a=re.fullmatch(r'add i32 ('+V+'), ([0-9]+)',defs.get(step,''))
    if not a:return
    phi,stride=a[1],int(a[2])
    init=re.fullmatch(r'phi i32 \[ 0, ('+V+r') \], \[ ('+V+'), ('+V+r') \]',defs.get(phi,''))
    if not init or init[1]==head or init[2]!=step or init[3]!=head or not stride:return
    if cond=='eq' and limit%stride==0 and 0<limit<(1<<31):return limit//stride
    if cond=='ugt' and limit+stride<(1<<31):return limit//stride+1
def classify(head,lines,at,branch):
    cond,exit,back=branch
    if back!=head or exit==head:return 'orientation',None
    defs=dict(m.groups() for s in lines if (m:=re.fullmatch(r'  ('+V+') = (.+)',s)))
    either=re.fullmatch('or i1 ('+V+'), ('+V+')',defs.get(cond,''))
    trips=[counter(defs,head,v) for v in (either.groups() if either else (cond,))]
    if None in trips or min(trips) not in [4,8,16,32]:return 'trip-count',None
    body='\n'.join(lines)
    loads=[s for s in lines if ' load ' in s]
    if not loads or any('addrspace(3)*' not in s for s in loads):return 'reads',None
    if re.search(r'\b(?:store|fence|atomicrmw|atomic|volatile|cmpxchg|invoke|callbr|alloca)\b',body):return 'effects',None
    calls=re.findall(r'\bcall [^@\n]*@([.\w]+)\(',body)
    if body.count('call ')!=len(calls) or set(calls)-{'air.convert.f.f32.f.f16','air.fma.f32'}:return 'calls',None
    if calls.count('air.fma.f32')<8 or len(lines)>4096:return 'cost',None
    return 'eligible',dict(trips=min(trips),loads=len(loads),fmas=calls.count('air.fma.f32'),lines=len(lines))
def select(text,count=2):
    candidates=[];stats=collections.Counter()
    for block in blocks(text):
        why,desc=classify(*block)
        stats[why]+=1
        if desc:candidates.append((block[2],desc))
    if len(candidates)!=1:return text,dict(stats),None
    at,desc=candidates[0]
    assert count in (2,4,8) and count<=desc['trips']
    n=max(map(int,re.findall(r'^!(\d+) =',text,re.M)))+1
    result=text[:at]+f', !llvm.loop !{n}'+text[at:]+f'\n!{n} = distinct !{{!{n}, !{n+1}}}\n!{n+1} = !{{!"llvm.loop.unroll.count", i32 {count}}}\n'
    return result,dict(stats),desc
def build(stem,count=2):
    src=str(out/stem)
    path=next(p for ext in ('.ll','-typed.original.ll') if (p:=Path(src+ext)).is_file())
    text=path.read_text()
    result,stats,desc=select(text,count)
    print(stem,stats,desc,flush=True)
    if result!=text:write(src,src+f'-tile{count}','verify',result)
if __name__=='__main__':
    for name in sys.argv[1:]:build(name)
