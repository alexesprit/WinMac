"""Is the 32-bit spill effect caused by the spelling of an upper-half extract?
Limited to the saved simple reverse-chain AIR fixtures. Preserve all bindings."""
import sys,re
from pathlib import Path
import passes,ballot
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'agx/scripts'))
from meta import *
from meta_ordered import ordered
from meta_check import order
from subword_upper import model_hi
from subword_scan import find
from spill_view import assess
out=root/'air/artifacts/upper';raw=root/'air/raw/upper'
for p in (out,raw):p.mkdir(exist_ok=True)
def variants(mode):
    assert mode in ('vol','plain','free')
    return ['stock','repack','cast','pair','split','late','lastcast']+(['load16'] if mode!='vol' else [])
def base(c):return m/f'high-live-ushort-{c}'
def name(c,group,v):return f'{group}-{c}-{v}'
def replace(s,x,y):
    assert s.count(x)==1,x
    return s.replace(x,y)
def host_source():
    s=source_host()
    return s[:s.index('        unsigned variant')] + '''        id<MTLLibrary> library=[device newLibraryWithURL:[NSURL fileURLWithPath:@(argv[1])] error:&error];
        check(library!=nil,@"load AIR",error);
''' +s[s.index('        MTLComputePipelineDescriptor *pipeline'):]
def build(mode):
    f=out/'load.m'
    if mode=='run' and not (out/'load').exists():
        f.write_text(host_source())
        sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',f,'-o',out/'load'],check=True)
    assert f.read_text()==host_source()
def source(c,group,v):
    assert v in variants(group)
    text=base(c).with_suffix('.ll').read_text()
    assert order(text)==[64*i for i in range(c)]
    assert text.count('load volatile i32')==text.count(' = xor i32')==text.count(' = lshr i32')==c
    if group!='vol':text=text.replace('load volatile i32','load i32')
    if group=='free':text=replace(text,'  tail call void @air.wg.barrier(i32 1, i32 1) #2\n','')
    if v in ('stock','repack'):return text
    out_lines=[];symbols={};late={};reads=[];consumed=[]
    # Move or rewrite only known single-use extraction operations.
    for line in text.splitlines():
        if q:=re.fullmatch(r'  (%\d+) = load (?:volatile )?i32, i32 addrspace\(1\)\* (%\w+), align 4, !tbaa !\d+(, .*)',line):
            u,p,attr=q.groups();i=len(reads);reads.append(u)
            assert u=='%'+str(i)
            if v=='load16':
                assert group!='vol'
                out_lines.extend([f'  %p{i} = bitcast i32 addrspace(1)* {p} to i16 addrspace(1)*',
                                  f'  %hi{i} = getelementptr inbounds i16, i16 addrspace(1)* %p{i}, i64 1',
                                  f'  {u} = load i16, i16 addrspace(1)* %hi{i}, align 2{attr}'])
                continue
        if q:=re.fullmatch(r'  (%shr\d*) = lshr i32 (%\d+), 16',line):
            target,u=q.groups();i=len(symbols)
            assert u==reads[i] and target not in symbols
            symbols[target]=i
            ext=[f'  %vec{i} = bitcast i32 {u} to <2 x i16>',
                 f'  %v{i} = extractelement <2 x i16> %vec{i}, i32 1',
                 f'  {target} = zext i16 %v{i} to i32']
            if v=='cast':out_lines.extend(ext)
            elif v=='lastcast':late[target]=ext
            elif v=='load16':late[target]=[f'  {target} = zext i16 {u} to i32']
            elif v=='split':
                out_lines.extend([f'  %h{i} = lshr i32 {u}, 16',f'  %n{i} = trunc i32 %h{i} to i16'])
                late[target]=[f'  {target} = zext i16 %n{i} to i32']
            elif v=='late':late[target]=[line]
            elif v=='pair':
                if i%2:
                    out_lines.extend([f'  %bottom{i} = lshr i32 {u}, 16',f'  %top{i} = and i32 {reads[i-1]}, -65536',
                                     f'  %duo{i} = or i32 %top{i}, %bottom{i}'])
                    late[target]=[f'  {target} = and i32 %duo{i}, 65535']
                elif i+1==c:out_lines.append(line)
                else:late[target]=[f'  {target} = lshr i32 %duo{i+1}, 16']
            else:raise ValueError(v)
            continue
        if ' = xor i32' in line:
            k,=re.findall(r'%shr\d*',line)
            consumed.append(symbols[k])
            out_lines.extend(late.pop(k,[]))
        out_lines.append(line)
    assert len(symbols)==len(reads)==c and consumed==list(reversed(range(c))) and not late
    return '\n'.join(out_lines)+'\n'
def make(mode,c,group,v):
    key=name(c,group,v);stem=out/key
    dst=stem.with_suffix('.metallib');ll=stem.with_suffix('.ll')
    before=base(c).with_suffix('.metallib').read_bytes()
    edit=source(c,group,v)
    if mode=='run' and not dst.exists():
        if v=='stock' and group=='vol':
            dst.write_bytes(before);ll.write_text(edit)
        else:ballot.flat(base(c),stem,edit)
    b=dst.read_bytes();t=ll.read_text()
    if v=='stock' and group=='vol':assert b==before and t==edit
    passes.unwrap(b)
    original_end=passes.get(before,72)+passes.get(before,80)
    end=passes.get(b,72)+passes.get(b,80)
    assert b[end:]==before[original_end:]
    for tag in (b'HSRP',b'HDYN',b'RLST',b'SLST'):
        offset=before.index(tag+bytes((16,0)),88,passes.get(before,72))+6
        assert passes.get(b,offset)-passes.get(before,offset)==end-original_end
    assert t.count(' = load ')==t.count(' = xor i32')==c
    assert t.count('load volatile ')==(c if group=='vol' else 0)
    assert t.count('call void @air.wg.barrier(')==int(group!='free')
    assert t.count(' = load i16,')==(c if v=='load16' else 0)
    abi=lambda text:[q for q in text.splitlines() if q.startswith('define ') or '!air.' in q and q.startswith('!') or '!"air.' in q]
    assert abi(t)==abi(edit),key
    return [key,c,group,v,len(b),sha(ll),sha(dst),sha(base(c).with_suffix('.metallib')),hashlib.sha256(edit.encode()).hexdigest()]
if __name__=='__main__':
    mode=sys.argv[1];build(mode)
    for c in map(int,sys.argv[2:]):
        for g in ('vol','plain','free'):
            recs=[make(mode,c,g,v) for v in variants(g)]
            save(raw/f'{g}-{c}-build.csv','name count group variant bytes ir lib parent input',recs,mode)
            print(g,c,len(recs),flush=True)
