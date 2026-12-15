"""Synthetic 2D/3D query collision and nested-address fixture. No external shaders."""
from writer_case import *
import re, csv
folder=out/'query'
triple='target triple = "air64-apple-macosx15.0.0"'
def query(implicit,reverse):
    # Nine independent result words per thread. The only required host data
    # are fresh resource IDs and the output address in an AS2 argument table.
    initial=[triple,'']
    body=[];declarations=[]
    if implicit:
        initial+=['declare i64 @_Z13get_global_idj(i32)','define void @query(ptr addrspace(2) %table) {']
        body+=['%ix = call i64 @_Z13get_global_idj(i32 0)','%id = trunc i64 %ix to i32']
    else:initial+=['define void @query(ptr addrspace(2) %table, i32 %id) {']
    for slot,name in enumerate(['out','image2','image3']):
        body+=[f'%s{slot} = getelementptr i64, ptr addrspace(2) %table, i64 {slot}']
        if implicit:
            body+=[f'%v{slot} = load i64, ptr addrspace(2) %s{slot}, align 8',
                   f'%{name} = inttoptr i64 %v{slot} to ptr addrspace(1)']
        else:
            body+=[f'%{name} = load ptr addrspace(1), ptr addrspace(2) %s{slot}, align 8']
    body+=['%base = mul i32 %id, 9']
    n=0
    for dim in (2,3):
        for key in ['get_width','get_height','get_num_mip_levels','is_null']+(['get_depth'] if dim==3 else []):
            func=f'@air.{key}_texture_{dim}d'
            lod=key not in ('get_num_mip_levels','is_null')
            result='i1' if key=='is_null' else 'i32'
            declarations+=[f'declare {result} {func}(ptr addrspace(1)'+(', i32' if lod else '')+')']
            body+=[f'%d{n} = call {result} {func}(ptr addrspace(1) %image{dim}'+(', i32 0' if lod else '')+')']
            val=f'%d{n}'
            if result=='i1':
                body+=[f'%b{n} = zext i1 %d{n} to i32']
                val=f'%b{n}'
            body+=[f'%i{n} = add i32 %base, {n}',f'%p{n} = getelementptr i32, ptr addrspace(1) %out, i32 %i{n}',
                   f'store i32 {val}, ptr addrspace(1) %p{n}, align 4']
            n+=1
    if reverse:declarations.reverse()
    lines=initial+['  '+v for v in body]+['  ret void','}','']+declarations
    if not implicit:
        lines+=['''!air.version = !{!0}
!air.language_version = !{!1}
!air.kernel = !{!2}
!0 = !{i32 2, i32 7, i32 0}
!1 = !{!"Metal", i32 3, i32 2, i32 0}
!2 = !{ptr @query, !3, !4, !7}
!3 = !{}
!4 = !{!5, !6}
!5 = !{i32 0, !"air.indirect_buffer", !"air.location_index", i32 0, i32 1, !"air.read", !"air.address_space", i32 2, !"air.struct_type_info", !3, !"air.arg_type_name", !"Table", !"air.arg_name", !"table"}
!6 = !{i32 1, !"air.thread_position_in_grid", !"air.arg_type_name", !"uint", !"air.arg_name", !"id"}
!7 = !{!"air.max_work_group_size", i32 64}''']
    return '\n'.join(lines)+'\n'

def paths():
    for indirect in (False,True):
        for rev in (False,True):
            yield ('nested' if indirect else 'flat')+str(int(rev)),indirect,rev

def build():
    folder.mkdir(exist_ok=True)
    for tag,indirect,rev in paths():
        ir=folder/(tag+'.ll')
        ir.write_text(query(indirect,rev))
        assert compile_one(tag,'unified',ir)==[0]*4
        target=out/(tag+'-unified2')
        text=(target/'typed.ll').read_text()
        for dim in (2,3):
            for fn in ('get_width','get_height','get_num_mip_levels','is_null'):
                assert f'@air.{fn}_texture_{dim}d(%struct._texture_{dim}d_t addrspace(1)*' in text
        (folder/(tag+'.metallib')).write_bytes((target/'output.metallib').read_bytes())
    subprocess.run(['clang','-fobjc-arc','-O2','-framework','Metal','-framework','Foundation',src/'query.m','-o',folder/'query'],check=True)
def reject():
    tag='mixed-reject'
    ir=folder/(tag+'.ll')
    ir.write_text(triple+'''
declare i64 @_Z13get_global_idj(i32)
define void @mix(ptr addrspace(2) %a, ptr addrspace(2) %b, ptr addrspace(1) %o) {
  %id = call i64 @_Z13get_global_idj(i32 0)
  %i = load i64, ptr addrspace(2) %a, align 8
  %j = load i32, ptr addrspace(2) %b, align 4
  %t = trunc i64 %i to i32
  %r = xor i32 %t, %j
  %p = getelementptr i32, ptr addrspace(1) %o, i64 %id
  store i32 %r, ptr addrspace(1) %p, align 4
  ret void
}
''')
    stages=compile_one(tag,'unified',ir)
    assert stages[0]!=0 and 'study requires uniform scalar AS2 leaves' in (raw/(tag+'-unified2.log')).read_text()

def audit():
    rows=list(csv.DictReader((raw/'query.csv').open()))
    assert len(rows)==32
    for tag,indirect,rev in paths():
        assert (folder/(tag+'.ll')).read_text()==query(indirect,rev)
        p=out/(tag+'-unified2')
        assert sha(folder/(tag+'.metallib'))==sha(p/'output.metallib')
        log=(raw/(p.name+'.log')).read_text()
        assert 'Study distinct prototype air.get_width_texture_'+('2d' if rev else '3d') in log
        part=[q for q in rows if q['library']==tag+'.metallib']
        assert [int(x['trial']) for x in part]==list(range(8))
        for j,x in enumerate(part):
            assert list(map(int,list(x.values())[2:]))==[17+3*j,29-j,1+j%4,37-j,7+3*j,1+(j+1)%3,5+j,2304,0,0]
        assert sha(folder/(tag+'.metallib.archive.bin'))==sha(folder/(tag[:-1]+'0.metallib.archive.bin'))
    print('32 texture queries, 73728 values, all guards and both declaration orders pass')
if __name__=='__main__':
    {'build':build,'reject':reject,'audit':audit}[sys.argv[1] if len(sys.argv)>1 else 'build']()
