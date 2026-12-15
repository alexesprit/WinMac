"""Fixture-only, preserve the MSC argument layout and all group barriers.
Read the same RGBA16Float view with a half result or via its base pointer.
The replay provides a nonempty, aligned and correctly resident buffer per view.
"""
from passes import *
import re

root=Path(__file__).resolve().parents[2]
a=root/'replay/artifacts'
src=a/'fmt-combined'
ll=src.with_suffix('.ll').read_text()
V=r'%[\w.]+'
addr=r'%struct\._texture_buffer_1d_t addrspace\(1\)\* '
reads=re.compile(r'^  ('+V+r') = call \{ <4 x float>, i8 \} @air.read_texture_buffer_1d.v4f32\('+addr+'('+V+r'), i32 ('+V+r'), i32 3\)$',re.M)
fences=re.compile(r'^  call void @air.fence_texture_buffer_1d\('+addr+'('+V+r')\)\n',re.M)
writers=set(re.findall(r'call void @air.write_texture_buffer_1d.v4f32\('+addr+'('+V+r'),',ll))
assert len(writers)==1
assert len(reads.findall(ll))==12
descs={}
for handle in sorted(set(f[1] for f in reads.findall(ll))):
    field=re.search('^  '+re.escape(handle)+r' = load [^\n]+ ('+V+r'), align 8$',ll,re.M)[1]
    ptr=re.search('^  '+re.escape(field)+r' = bitcast i8 addrspace\(2\)\* ('+V+r') to ',ll,re.M)[1]
    descs[handle]=re.search('^  '+re.escape(ptr)+r' = getelementptr inbounds i8, i8 addrspace\(2\)\* ('+V+r'), i64 8$',ll,re.M)[1]
assert len(descs)==3
decl='declare <4 x float> @air.convert.f.v4f32.f.v4f16(<4 x half>) #1\n'
half_decl='declare { <4 x half>, i8 } @air.read_texture_buffer_1d.v4f16(%struct._texture_buffer_1d_t addrspace(1)*, i32, i32) #2\n'
for mode in ('half','bounded'):
    for sync in (True,False):
        def lower(m):
            target,view,index=m.groups()
            if view in writers:return m[0]
            v='%typed.'+target[1:]+'.'
            h=descs[view]
            if mode=='half':
                s=f'''  {v}read = call {{ <4 x half>, i8 }} @air.read_texture_buffer_1d.v4f16(%struct._texture_buffer_1d_t addrspace(1)* {view}, i32 {index}, i32 3)
  {v}value = extractvalue {{ <4 x half>, i8 }} {v}read, 0'''
            else:
                s=f'''  {v}addr = bitcast i8 addrspace(2)* {h} to <4 x half> addrspace(1)* addrspace(2)*
  {v}base = load <4 x half> addrspace(1)*, <4 x half> addrspace(1)* addrspace(2)* {v}addr, align 8
  {v}index = zext i32 {index} to i64'''
                s+=f'''
  {v}meta = getelementptr i8, i8 addrspace(2)* {h}, i64 16
  {v}lenaddr = bitcast i8 addrspace(2)* {v}meta to i64 addrspace(2)*
  {v}meta64 = load i64, i64 addrspace(2)* {v}lenaddr, align 8
  {v}bytes = and i64 {v}meta64, 9223372036854775807
  {v}width = lshr i64 {v}bytes, 3
  {v}valid = icmp ult i64 {v}index, {v}width
  {v}which = select i1 {v}valid, i64 {v}index, i64 0
  {v}ptr = getelementptr <4 x half>, <4 x half> addrspace(1)* {v}base, i64 {v}which
  {v}data = load <4 x half>, <4 x half> addrspace(1)* {v}ptr, align 8
  {v}value = select i1 {v}valid, <4 x half> {v}data, <4 x half> zeroinitializer'''
            return s+f'''
  {v}wide = call <4 x float> @air.convert.f.v4f32.f.v4f16(<4 x half> {v}value)
  {target} = insertvalue {{ <4 x float>, i8 }} undef, <4 x float> {v}wide, 0'''
        text=reads.sub(lower,ll)
        if not sync:text=fences.sub(lambda m:m[0] if m[1] in writers else '',text)
        text=text.replace('define void @main',decl+(half_decl if mode=='half' else '')+'define void @main')
        name='view-'+mode+('' if sync else '-relaxed')
        dst=str(a/name)
        Path(dst+'.input.ll').write_text(text)
        write(str(src),dst,'function(instcombine,simplifycfg,dce)',text)
        result=Path(dst+'.ll').read_text()
        assert result.count('call void @air.fence_texture_buffer_1d')==(12 if sync else 4)
        assert result.count('call <4 x float> @air.convert.f.v4f32.f.v4f16(')==8
        assert result.count('call void @air.wg.barrier(')==ll.count('call void @air.wg.barrier(')
