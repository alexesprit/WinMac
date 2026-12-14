"""Keep the 4x4 microkernel and change just the argument ABI and loads."""
from gemm import ll,library,llvm,Path,H,V
head='i64 addrspace(2)* %heap, i32 addrspace(2)* %root, '+V+' %group, '+V+' %lane'
entry="""entry:
  %off = getelementptr i32, i32 addrspace(2)* %root, i32 4
  %ptr = load i32, i32 addrspace(2)* %off, align 4
  %slot = lshr i32 %ptr, 5
  %base = mul i32 %slot, 3
"""
for i,name in enumerate(['b','out','a','params']):
    typ='i32' if i==3 else H
    entry+=f"""  %{name}ix = add i32 %base, {3*i}
  %{name}desc = getelementptr i64, i64 addrspace(2)* %heap, i32 %{name}ix
  %{name}addr = load i64, i64 addrspace(2)* %{name}desc, align 8
  %{name} = inttoptr i64 %{name}addr to {typ} addrspace(1)*
"""
s=ll.split('define void')[0]+'define void @gemm('+head+') {\n'+entry
s+=ll.split('entry:\n')[1].split('!2 =')[0].replace('i32 addrspace(2)*','i32 addrspace(1)*')
s+='''!2 = !{void (i64 addrspace(2)*, i32 addrspace(2)*, <2 x i32>, <2 x i32>)* @gemm, !3, !4, !11}
!3 = !{}
!4 = !{!5,!6,!7,!8}
!5 = !{i32 0, !"air.buffer", !"air.location_index", i32 0, i32 1, !"air.read", !"air.address_space", i32 2, !"air.arg_type_size", i32 8, !"air.arg_type_align_size", i32 8, !"air.arg_type_name", !"ulong", !"air.arg_name", !"heap"}
!6 = !{i32 1, !"air.buffer", !"air.location_index", i32 2, i32 1, !"air.read", !"air.address_space", i32 2, !"air.arg_type_size", i32 4, !"air.arg_type_align_size", i32 4, !"air.arg_type_name", !"uint", !"air.arg_name", !"root"}
!7 = !{i32 2, !"air.threadgroup_position_in_grid", !"air.arg_type_name", !"uint2", !"air.arg_name", !"group"}
!8 = !{i32 3, !"air.thread_position_in_threadgroup", !"air.arg_type_name", !"uint2", !"air.arg_name", !"lane"}
!11 = !{!"air.max_work_group_size", i32 256}
'''
m=llvm.parse_assembly(s);m.verify()
p=Path(__file__).resolve().parents[2]/'replay/artifacts/heap'
p.with_suffix('.ll').write_text(s)
p.with_suffix('.metallib').write_bytes(library(m.as_bitcode(),b'gemm'))
