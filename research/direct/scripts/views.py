"""Same heap ABI as heap.py, using the descriptor's texture word for vectors."""
from heap import *
import re
tex='%struct._texture_buffer_1d_t'
T=tex+' addrspace(1)*'
F='<4 x float>'
RT='{ '+F+', i8 }'
read='@air.read_texture_buffer_1d.v4f32'
write='@air.write_texture_buffer_1d.v4f32'
fence='@air.fence_texture_buffer_1d'
def generate(fenced):
    out=s.replace('define void',tex+' = type opaque\ndefine void')
    for i,name in enumerate(['b','out','a']):
        out=out.replace(f'%{name}ix = add i32 %base, {3*i}',f'%{name}ix = add i32 %base, {3*i+1}')
        out=out.replace(f'%{name}addr to {H} addrspace(1)*',f'%{name}addr to {T}')
    def load(m):
        var,buf,idx=m.groups()
        pre=f'  call void {fence}({T} %{buf})\n' if fenced else ''
        return pre+f"""  %{var}rd = call {RT} {read}({T} %{buf}, i32 %{idx}, i32 3)
  %{var}vec = extractvalue {RT} %{var}rd, 0
  %{var} = fptrunc {F} %{var}vec to {H}"""
    out,n=re.subn(r'  %(\w+)ptr = getelementptr <4 x half>, <4 x half> addrspace\(1\)\* %(\w+), i32 %(\w+)\n  %\1 = load .*',load,out)
    assert n==12
    def store(m):
        i=m.group(1)
        return f"""  %stored{i} = fpext {H} %res{i} to {F}
  call void {write}({T} %out, i32 %oi{i}, {F} %stored{i}, i32 3)"""
    out,n=re.subn(r'  store <4 x half> %res(\d), .*',store,out)
    assert n==4
    out+=f"""declare {RT} {read}({T}, i32, i32) argmemonly nounwind readonly
declare void {write}({T}, i32, {F}, i32) argmemonly nounwind writeonly
declare void {fence}({T}) nounwind
"""
    return out
for fenced in [False,True]:
    out=generate(fenced)
    dest=p.with_name('viewf' if fenced else 'view')
    dest.with_suffix('.ll').write_text(out)
    m=llvm.parse_assembly(out);m.verify()
    dest.with_suffix('.metallib').write_bytes(library(m.as_bitcode(),b'gemm'))
# Dependency split and a single input fence outside the loop.
for mode in ['inputs','product','before']:
    out=generate(True)
    pat=r'^  call void @air.fence_texture_buffer_1d\(.*?%(a|b|out)\)\n'
    out=re.sub(pat,lambda m:m[0] if (m[1]=='out')==(mode=='product') and mode!='before' else '',out,flags=re.M)
    if mode=='before':
        out=out.replace('  br i1 %active',''.join(f'  call void {fence}({T} %{v})\n' for v in ['a','b'])+'  br i1 %active')
    dest=p.with_name('view-'+mode)
    dest.with_suffix('.ll').write_text(out)
    m=llvm.parse_assembly(out);m.verify()
    dest.with_suffix('.metallib').write_bytes(library(m.as_bitcode(),b'gemm'))
