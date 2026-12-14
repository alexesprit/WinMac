"""Construct a minimal single compute entry from scratch. No template library."""
from pathlib import Path
import llvmlite.binding as llvm
import hashlib,struct,sys
def library(w,name=b'convert'):
    assert w[:4]==bytes.fromhex('dec0170b')
    w+=bytes(-len(w)%16)
    def tag(t,v):return t+struct.pack('<H',len(v))+v
    def q(n):return struct.pack('<Q',n)
    def i(n):return struct.pack('<I',n)
    tags=(tag(b'NAME',name+b'\0')+tag(b'TYPE',b'\2')+tag(b'HASH',hashlib.sha256(w).digest())+
          tag(b'OFFT',bytes(24))+tag(b'VERS',struct.pack('<4H',2,7,3,2))+tag(b'MDSZ',q(len(w)))+b'ENDT')
    table=i(1)+i(4+len(tags))+tags+tag(b'UUID',hashlib.sha256(w).digest()[:16])+b'ENDT'
    p=88+len(table)
    return (b'MTLB'+struct.pack('<4H2I',0x8001,2,8,0x8100,15,p+16+len(w))+i(0)+
            b''.join(map(q,[88,len(tags)+4,p,8,p+8,8,p+16,len(w)]))+table+(i(8)+b'ENDT')*2+w)
def emit(body):
    ll="""target triple = "air64-apple-macosx15.0.0"
define void @convert(i32 %id, i64 addrspace(2)* %heap) {
  %ip = load i64, i64 addrspace(2)* %heap, align 8
  %optr = getelementptr i64, i64 addrspace(2)* %heap, i64 3
  %op = load i64, i64 addrspace(2)* %optr, align 8
  %in = inttoptr i64 %ip to i32 addrspace(1)*
  %out = inttoptr i64 %op to i32 addrspace(1)*
  %base = shl i32 %id, 2
"""
    for i in range(4):
        ll+=f"""  %idx{i} = or i32 %base, {i}
  %ii{i} = getelementptr i32, i32 addrspace(1)* %in, i32 %idx{i}
  %out{i} = getelementptr i32, i32 addrspace(1)* %out, i32 %idx{i}
  %input{i} = load i32, i32 addrspace(1)* %ii{i}, align 4
"""
    return ll+body+"""  ret void
}
!air.version = !{!0}
!air.language_version = !{!1}
!air.kernel = !{!2}
!0 = !{i32 2, i32 7, i32 0}
!1 = !{!"Metal", i32 3, i32 2, i32 0}
!2 = !{void (i32, i64 addrspace(2)*)* @convert, !3, !4, !7}
!3 = !{}
!4 = !{!5,!6}
!5 = !{i32 0, !"air.thread_position_in_grid", !"air.arg_type_name", !"uint", !"air.arg_name", !"id"}
!6 = !{i32 1, !"air.buffer", !"air.location_index", i32 0, i32 1, !"air.read", !"air.address_space", i32 2, !"air.arg_type_size", i32 8, !"air.arg_type_align_size", i32 8, !"air.arg_type_name", !"ulong", !"air.arg_name", !"heap"}
!7 = !{!"air.max_work_group_size", i32 64}
"""
if __name__=='__main__':
    ll=emit(Path(sys.argv[1]).read_text())
    m=llvm.parse_assembly(ll);m.verify()
    Path(sys.argv[2]+'.ll').write_text(ll)
    Path(sys.argv[2]+'.metallib').write_bytes(library(m.as_bitcode()))
