"""Build independent AIR modules for the existing MSC descriptor heap.
Only floating-point views, disjoint writes, known dimensions and in-bounds indices.
No linked AIR template, MSL compiler, DXIL or MSC library is an input.
"""
from tails import *
import re,sys
T='%struct._texture_buffer_1d_t addrspace(1)*'
F='<4 x float>'
R='{ <4 x float>, i8 }'
def entry(h,texture):
    top='i32 addrspace(2)*'
    heap='i8 addrspace(2)*'
    pos='<2 x i32>'
    types=[heap,top,pos,pos]
    args=', '.join(typ+' %'+name for typ,name in zip(types,['heap','root','group','lane']))
    lines=[f'define void @main({args}) {{','entry:',
        '  %tableptr = getelementptr i32, i32 addrspace(2)* %root, i64 4',
        '  %table = load i32, i32 addrspace(2)* %tableptr, align 4']
    for name,i in zip(['a','b','out','params'],[0,1,2,3] if h==1 else [2,0,1,3]):
        view=texture and i!=3
        elem=T if view else ('i32' if i==3 else H)+' addrspace(1)*'
        # The abstract table byte spacing is 32, the concrete stride is 24.
        lines.append(f'''  %{name}.off = add i32 %table, {32*i}
  %{name}.index = lshr i32 %{name}.off, 5
  %{name}.limit = icmp ult i32 %{name}.index, 2097151
  %{name}.slot = select i1 %{name}.limit, i32 %{name}.index, i32 2097151
  %{name}.scaled = mul i32 %{name}.slot, 24
  %{name}.relative = add i32 %{name}.scaled, {8 if view else 0}
  %{name}.entry = getelementptr i8, i8 addrspace(2)* %heap, i32 %{name}.relative
  %{name}.handle = bitcast i8 addrspace(2)* %{name}.entry to {elem} addrspace(2)*
  %{name} = load {elem}, {elem} addrspace(2)* %{name}.handle, align 8''')
    meta=f'''!2 = !{{void ({', '.join(types)})* @main, !3, !4, !11}}
!3 = !{{}}
!4 = !{{!5,!6,!9,!10}}
!5 = !{{i32 0, !"air.indirect_buffer", !"air.location_index", i32 0, i32 1, !"air.read", !"air.address_space", i32 2, !"air.struct_type_info", !3, !"air.arg_type_name", !"Entry", !"air.arg_name", !"heap"}}
!6 = !{{i32 1, !"air.indirect_buffer", !"air.location_index", i32 2, i32 1, !"air.read", !"air.address_space", i32 2, !"air.struct_type_info", !3, !"air.arg_type_name", !"Root", !"air.arg_name", !"root"}}
!9 = !{{i32 2, !"air.threadgroup_position_in_grid", !"air.arg_type_name", !"uint2", !"air.arg_name", !"group"}}
!10 = !{{i32 3, !"air.thread_position_in_threadgroup", !"air.arg_type_name", !"uint2", !"air.arg_name", !"lane"}}
!11 = !{{!"air.max_work_group_size", i32 {64 if h else 256}}}'''
    return '\n'.join(lines),meta

def typed(body,h,fences=False):
    # Replace only the direct reference's explicit load/store instructions.
    scalar=h==1;idx={};result=[]
    def read(buf,which,name,out,scalar):
        arg=f'{T} %{buf}'
        if fences:result.append(f'  call void @air.fence_texture_buffer_1d({arg})')
        result.append(f'''  %{name}.rd = call {R} @air.read_texture_buffer_1d.v4f32({arg}, i32 {which}, i32 3)
  %{name}.vec = extractvalue {R} %{name}.rd, 0''')
        if scalar:
            result.append(f'''  %{name}.one = extractelement {F} %{name}.vec, i32 0
  %{out} = fptrunc float %{name}.one to half''')
        else:result.append(f'  %{out} = fptrunc {F} %{name}.vec to {H}')
    for line in body.splitlines():
        if re.match('  %(b|out)scalar = bitcast',line):continue
        m=re.match(r'  %(\w+)ptr = getelementptr (?:<4 x half>|half), .*? %(a|b|out)(?:scalar)?, i32 %(\w+)$',line)
        if m:
            idx[m[1]]=m[2],'%'+m[3]
            continue
        m=re.match(r'  %(\w+) = load (half|<4 x half>), .*? %(\w+)ptr, align [28]$',line)
        if m:
            name,width,id=m.groups()
            buf,i=idx[id]
            if scalar and buf=='a':
                result.append(f'  %{name}.base = shl i32 {i}, 2')
                prev='zeroinitializer'
                for j in range(4):
                    prefix=name+f'.el{j}'
                    result.append(f'  %{prefix}.index = add i32 %{name}.base, {j}')
                    read(buf,'%'+prefix+'.index',prefix,prefix,True)
                    nextname='%'+(name if j==3 else prefix+'.pack')
                    result.append(f'  {nextname} = insertelement {H} {prev}, half %{prefix}, i32 {j}')
                    prev=nextname
            else:read(buf,i,name,name,width=='half')
            continue
        m=re.match(r'  store (half|<4 x half>) %(\w+), .*? %(\w+)ptr, align [28]$',line)
        if m:
            width,value,id=m.groups();buf,i=idx[id]
            assert buf=='out' and (width=='half')==scalar
            if scalar:
                result.append(f'''  %{value}.one = fpext half %{value} to float
  %{value}.ext = insertelement {F} zeroinitializer, float %{value}.one, i32 0''')
            else:result.append(f'  %{value}.ext = fpext {H} %{value} to {F}')
            result.append(f'  call void @air.write_texture_buffer_1d.v4f32({T} %out, i32 {i}, {F} %{value}.ext, i32 3)')
            continue
        assert not any(x in line for x in (' load half,',' load <4 x half>',' store ')),line
        result.append(line)
    result.append(f'''declare {R} @air.read_texture_buffer_1d.v4f32({T},i32,i32) nounwind readonly
declare void @air.write_texture_buffer_1d.v4f32({T},i32,{F},i32) nounwind writeonly''')
    if fences:result.append(f'declare void @air.fence_texture_buffer_1d({T}) nounwind')
    return '\n'.join(result)

def generate(h,label):
    base=build(h)
    texture=label in ['texture','texturef']
    front,meta=entry(h,texture)
    pre=base.split('define void')[0]
    body=base.split('entry:\n')[1].split('!air.version')[0].replace('addrspace(2)','addrspace(1)')
    if texture:
        pre+='%struct._texture_buffer_1d_t = type opaque\n'
        body=typed(body,h,label=='texturef')
    else:assert label=='heap'
    return pre+front+'\n'+body+'\n!air.version'+base.split('!air.version')[1].split('!2 =')[0]+meta+'\n'
def output(h,label,text):
    m=llvm.parse_assembly(text)
    m.verify()
    stem=dest/f'h{h}-{label}'
    stem.with_suffix('.ll').write_text(text)
    lib=library(m.as_bitcode(),b'main')
    stem.with_suffix('.metallib').write_bytes(lib)
    print(stem.name,len(lib),text.count('call { <4 x float>, i8 }'))
if __name__=='__main__':
    for h in range(3):
        for label in ['heap','texture','texturef']:output(h,label,generate(h,label))
