"""Control on known disjoint input buffers only. No synchronization is removed
between dispatches. No device write in the function may reach these sites."""
from passes import *
import re
root=Path(__file__).resolve().parents[2]
d=root/'replay/artifacts'
broad='  call void @air.atomic.fence(i32 7, i32 4, i32 3)\n  call void @air.wg.barrier(i32 0, i32 1)'
local='  call void @air.wg.barrier(i32 2, i32 1)'
def check(ll):
    assert ll.count(broad)==ll.count('call void @air.wg.barrier')==2
    assert ll.count('define void @main(')==1 and ll.count('define ')==1
    lines=ll.splitlines()
    labels={m[1]:i for i,s in enumerate(lines) if (m:=re.match(r'^([.\w-]+):',s))}
    writes=[]
    for i,s in enumerate(lines):
        if s.startswith('  store '):assert 'addrspace(3)*' in s
        assert not any(op in s for op in ('atomicrmw','cmpxchg',' invoke ',' volatile '))
        if ' call ' in s:
            op=re.search(r'@([.\w]+)\(',s)[1]
            if op=='air.write_texture_buffer_1d.v4f32':writes.append(i)
            else:assert op in {'air.wg.barrier','air.atomic.fence','air.fence_texture_buffer_1d','air.read_texture_buffer_1d.v4f32','air.fma.f32','llvm.umin.i32','air.fast_clamp.f32','air.convert.f.f32.f.f16','air.convert.f.v4f32.f.v4f16'},op
    assert len(writes)==4
    seen=set()
    while writes:
        i=writes.pop()
        if i in seen:continue
        seen.add(i);s=lines[i]
        assert 'call void @air.wg.barrier' not in s
        if s.startswith('  ret void'):continue
        if s.startswith('  br '):
            v=re.findall(r'label %([.\w-]+)',s)
            assert len(v) in (1,2)
            writes.extend(labels[q] for q in v)
        else:
            assert not s.startswith(('  switch','  indirectbr','}','  unreachable'))
            writes.append(i+1)
    return len(seen)
def build(name,ablate):
    path=d/name
    ll=path.with_suffix('.ll').read_text()
    print('checked write-reachable lines',check(ll))
    for mode,which in [('local',{0,1}),('first',{0}),('last',{1})]:
        if mode!='local' and not ablate:continue
        parts=ll.split(broad)
        text=parts[0]+''.join((local if i in which else broad)+s for i,s in enumerate(parts[1:]))
        assert text.count('call void @air.wg.barrier')==2
        dest=str(path)+'-'+mode
        Path(dest+'.input.ll').write_text(text)
        write(str(path),dest,'verify',text)
if __name__=='__main__':
    for n in sys.argv[1:]:build(n,n=='stock-exact')
