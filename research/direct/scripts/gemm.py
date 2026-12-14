"""Independent AIR control for the PR58 aligned 16x16 dispatch and segment ABI."""
from emit import *
H='<4 x half>'
F='<4 x float>'
V='<2 x i32>'
args=[H+' addrspace(1)*']*3+['i32 addrspace(2)*',V,V]
names=['a','b','out','params','group','lane']
def generate():
    lines=[]
    put=lines.append
    def op(name,expr):put('  %'+name+' = '+expr)
    put('target triple = "air64-apple-macosx15.0.0"')
    put('define void @gemm('+', '.join(t+' %'+n for t,n in zip(args,names))+') {')
    put('entry:')
    for i,n in enumerate(['outbase','abase','bbase','skip','rows','k','cols','segment']):
        if i==3:continue
        op(n+'p',f'getelementptr i32, i32 addrspace(2)* %params, i32 {i}')
        op(n,f'load i32, i32 addrspace(2)* %{n}p, align 4')
    for name,g,l in [('row',0,1),('col',1,0)]:
        for p,index,s in [('group',g,6),('lane',l,2)]:
            op(name+p,f'extractelement {V} %{p}, i32 {index}')
            op(name+p+'s',f'shl i32 %{name}{p}, {s}')
        op(name,f'add i32 %{name}groups, %{name}lanes')
        op(name+'ok',f'icmp ult i32 %{name}, %{name}s')
    op('active','and i1 %rowok, %colok')
    op('start','shl i32 %segment, 8')
    op('limit','add i32 %start, 256')
    op('tail','icmp ult i32 %k, %limit')
    op('end','select i1 %tail, i32 %k, i32 %limit')
    op('stride','lshr i32 %cols, 2')
    op('col4','lshr i32 %col, 2')
    for n in ['a','b','out']:op(n+'offset',f'shl i32 %{n}base, 1')
    op('bc','add i32 %boffset, %col4')
    op('oc','add i32 %outoffset, %col4')
    for i in range(4):
        op(f'row{i}',f'add i32 %row, {i}')
        op(f'ar{i}',f'mul i32 %row{i}, %k')
    put('  br i1 %active, label %loop, label %exit')
    put('loop:')
    op('p','phi i32 [ %start, %entry ], [ %next, %loop ]')
    for i in range(4):op(f'sum{i}',f'phi {H} [ zeroinitializer, %entry ], [ %acc{i}, %loop ]')
    def load(buf,n,idx):
        op(n+'ptr',f'getelementptr {H}, {H} addrspace(1)* %{buf}, i32 %{idx}')
        op(n,f'load {H}, {H} addrspace(1)* %{n}ptr, align 8')
    for i in range(4):
        op(f'brow{i}',f'add i32 %p, {i}')
        op(f'br{i}',f'mul i32 %brow{i}, %stride')
        op(f'bi{i}',f'add i32 %bc, %br{i}')
        load('b',f'b{i}',f'bi{i}')
        op(f'bx{i}',f'fpext {H} %b{i} to {F}')
    for i in range(4):
        op(f'ap{i}',f'add i32 %ar{i}, %p')
        op(f'a4{i}',f'lshr i32 %ap{i}, 2')
        op(f'ai{i}',f'add i32 %aoffset, %a4{i}')
        load('a',f'a{i}',f'ai{i}')
        op(f'ax{i}',f'fpext {H} %a{i} to {F}')
        for j in range(4):
            mask=', '.join([f'i32 {j}']*4)
            op(f'l{i}{j}',f'shufflevector {F} %ax{i}, {F} undef, <4 x i32> <{mask}>')
        for j in [0,2]:
            u=f'{i}{j}'
            op('mul'+u,f'fmul {F} %l{i}{j+1}, %bx{j+1}')
            op('odd'+u,f'fptrunc {F} %mul{u} to {H}')
            op('ox'+u,f'fpext {H} %odd{u} to {F}')
            op('fma'+u,f'call {F} @air.fma.v4f32({F} %l{u}, {F} %bx{j}, {F} %ox{u})')
            op('pair'+u,f'fptrunc {F} %fma{u} to {H}')
        op(f'delta{i}',f'fadd {H} %pair{i}0, %pair{i}2')
        op(f'acc{i}',f'fadd {H} %sum{i}, %delta{i}')
    op('next','add i32 %p, 4')
    op('again','icmp ult i32 %next, %end')
    put('  br i1 %again, label %loop, label %store')
    put('store:')
    for i in range(4):
        op(f'or{i}',f'mul i32 %row{i}, %stride')
        op(f'oi{i}',f'add i32 %oc, %or{i}')
        load('out',f'o{i}',f'oi{i}')
        op(f'res{i}',f'fadd {H} %o{i}, %acc{i}')
        put(f'  store {H} %res{i}, {H} addrspace(1)* %o{i}ptr, align 8')
    put('  br label %exit\nexit:\n  ret void\n}')
    put(f'declare {F} @air.fma.v4f32({F}, {F}, {F}) nounwind readnone')
    put('!air.version = !{!0}\n!air.language_version = !{!1}\n!air.kernel = !{!2}')
    put('!0 = !{i32 2, i32 7, i32 0}\n!1 = !{!"Metal", i32 3, i32 2, i32 0}')
    put('!2 = !{void ('+', '.join(args)+')* @gemm, !3, !4, !11}')
    put('!3 = !{}\n!4 = !{!5,!6,!7,!8,!9,!10}')
    for i,n in enumerate(names):
        if i<4:
            space=2 if i==3 else 1
            size=4 if i==3 else 8
            access='read_write' if i==2 else 'read'
            typ='uint' if i==3 else 'half4'
            desc=f'!"air.buffer", !"air.location_index", i32 {i}, i32 1, !"air.{access}", !"air.address_space", i32 {space}, !"air.arg_type_size", i32 {size}, !"air.arg_type_align_size", i32 {size}'
        else:
            typ='uint2'
            desc='!"air.'+('threadgroup_position_in_grid' if i==4 else 'thread_position_in_threadgroup')+'"'
        put(f'!{i+5} = !{{i32 {i}, {desc}, !"air.arg_type_name", !"{typ}", !"air.arg_name", !"{n}"}}')
    put('!11 = !{!"air.max_work_group_size", i32 256}')
    return '\n'.join(lines)+'\n'
ll=generate()
m=llvm.parse_assembly(ll);m.verify()
p=Path(__file__).resolve().parents[1]/'artifacts/gemm'
p.with_suffix('.ll').write_text(ll)
p.with_suffix('.metallib').write_bytes(library(m.as_bitcode(),b'gemm'))
