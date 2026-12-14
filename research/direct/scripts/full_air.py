"""Complete the ABI shell for the Rust instruction selector."""
import re
from emit import Path,library,llvm
base=Path(__file__).resolve().parents[1]/'artifacts/full'
prefix="""target triple = "air64-apple-macosx15.0.0"
define void @direct(i32 %group, i32 %lane, i64 addrspace(2)* %heap, i64 addrspace(2)* %root) {
  %cbv = load i64, i64 addrspace(2)* %root, align 8
  %user = inttoptr i64 %cbv to i32 addrspace(2)*
  %handle = getelementptr i32, i32 addrspace(2)* %user, i32 4
  %addr = load i32, i32 addrspace(2)* %handle, align 4
  %first = lshr i32 %addr, 5
"""
suffix="""  ret void
}
declare float @air.fma.f32(float, float, float) nounwind readnone
!air.version = !{!0}
!air.language_version = !{!1}
!air.kernel = !{!2}
!0 = !{i32 2, i32 7, i32 0}
!1 = !{!"Metal", i32 3, i32 2, i32 0}
!2 = !{void (i32, i32, i64 addrspace(2)*, i64 addrspace(2)*)* @direct, !3, !4, !9}
!3 = !{}
!4 = !{!5,!6,!7,!8}
!5 = !{i32 0, !"air.threadgroup_position_in_grid", !"air.arg_type_name", !"uint", !"air.arg_name", !"group"}
!6 = !{i32 1, !"air.thread_position_in_threadgroup", !"air.arg_type_name", !"uint", !"air.arg_name", !"lane"}
!7 = !{i32 2, !"air.buffer", !"air.location_index", i32 0, i32 1, !"air.read", !"air.address_space", i32 2, !"air.arg_type_size", i32 8, !"air.arg_type_align_size", i32 8, !"air.arg_type_name", !"ulong", !"air.arg_name", !"heap"}
!8 = !{i32 3, !"air.buffer", !"air.location_index", i32 2, i32 1, !"air.read", !"air.address_space", i32 2, !"air.arg_type_size", i32 8, !"air.arg_type_align_size", i32 8, !"air.arg_type_name", !"ulong", !"air.arg_name", !"root"}
!9 = !{!"air.max_work_group_size", i32 64}
"""
for k in ['uint','float','logic','chain','rne','widen','fma','round','mixed','split']:
    assert (base/(k+'.status')).read_text()=='accepted'
    s=prefix+(base/(k+'.direct.ll')).read_text()+suffix
    (base/(k+'.air.ll')).write_text(s)
    m=llvm.parse_assembly(s);m.verify()
    (base/(k+'.air.metallib')).write_bytes(library(m.as_bitcode(),b'direct'))
    print(k,len(s.splitlines()))

    if k in ('round','mixed','split'):
        bare,n=re.subn(r'(%v[0-9]+) = select i1 \1n, i32 \1r, i32 \1w',r'\1 = or i32 \1w, 0',s)
        assert n==(2 if k=='mixed' else 4)
        m=llvm.parse_assembly(bare);m.verify()
        (base/(k+'.bare.ll')).write_text(bare)
        (base/(k+'.bare.metallib')).write_bytes(library(m.as_bitcode(),b'direct'))
