"""Synthetic address proofs, refusal cases and an observable GPU oracle.
Only booleans are evaluated. No tested address ever indexes device memory.
"""
from lds import *
from pathlib import Path
import json,random,struct,sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'direct/scripts'))
from emit import library,llvm
raw=root/'air/raw'
folder=root/'air/artifacts/lds'
shape=(8,8,1)

s="""target triple = "air64-apple-macosx15.0.0"
@lds = internal unnamed_addr addrspace(3) global [1024 x i32] undef, align 4
define void @probe(<3 x i32> %tid, i32 %id, i32 addrspace(1)* %out) {
start:
  %x = extractelement <3 x i32> %tid, i32 0
  %y = extractelement <3 x i32> %tid, i32 1
  %row = mul i32 %y, 8
  %off = or i32 %row, %x
  br label %head
head:
  %i = phi i32 [ 0, %start ], [ %next, %head ]
  %base = shl nuw i32 %i, 6
  %idx = add i32 %off, %base
  %good = icmp ult i32 %idx, 1024
  %one = add i32 %idx, 1
  %crossing = icmp ult i32 %one, 1024
  %under = sub i32 %idx, 1
  %negative = icmp ult i32 %under, 1024
  %n = and i32 %under, 1023
  %masked = icmp ult i32 %n, 1024
  %wide = mul i32 %x, 128
  %dim = icmp ult i32 %wide, 1024
  %bytes = shl nsw i32 %idx, 2
  %byte = icmp ult i32 %bytes, 4096
  %dynamic = icmp ult i32 %id, 1024
  %a = select i1 %good, i32 1, i32 0
  %b = select i1 %crossing, i32 2, i32 0
  %c = select i1 %negative, i32 4, i32 0
  %d = select i1 %masked, i32 8, i32 0
  %e = select i1 %dim, i32 16, i32 0
  %f = select i1 %byte, i32 32, i32 0
  %g = select i1 %dynamic, i32 64, i32 0
  %ab = or i32 %a, %b
  %cd = or i32 %c, %d
  %ef = or i32 %e, %f
  %abcd = or i32 %ab, %cd
  %efg = or i32 %ef, %g
  %value = or i32 %abcd, %efg
  %loc = shl i32 %id, 4
  %slot = or i32 %loc, %i
  %p = getelementptr i32, i32 addrspace(1)* %out, i32 %slot
  store i32 %value, i32 addrspace(1)* %p, align 4
  %next = add i32 %i, 1
  %finish = icmp eq i32 %next, 16
  br i1 %finish, label %end, label %head
end:
  ret void
}
!air.version = !{!0}
!air.language_version = !{!1}
!air.kernel = !{!2}
!0 = !{i32 2, i32 7, i32 0}
!1 = !{!"Metal", i32 3, i32 2, i32 0}
!2 = !{void (<3 x i32>, i32, i32 addrspace(1)*)* @probe, !3, !4, !8}
!3 = !{}
!4 = !{!5, !6, !7}
!5 = !{i32 0, !"air.thread_position_in_threadgroup", !"air.arg_type_name", !"uint3", !"air.arg_name", !"tid"}
!6 = !{i32 1, !"air.thread_index_in_threadgroup", !"air.arg_type_name", !"uint", !"air.arg_name", !"id"}
!7 = !{i32 2, !"air.buffer", !"air.location_index", i32 0, i32 1, !"air.read_write", !"air.address_space", i32 1, !"air.arg_type_size", i32 4, !"air.arg_type_align_size", i32 4, !"air.arg_type_name", !"uint", !"air.arg_name", !"out"}
!8 = !{!"air.max_work_group_size", i32 64}
"""
def test():
    def yes(src,geometry=shape):
        text,proven,_=prove(src,geometry)
        assert prove(text,geometry)[0]==text
        return set(k[0] for k in proven)
    expect={'%good','%masked','%byte','%dim'}
    assert yes(s)==expect
    assert yes(s,(16,4,1))==(expect-{'%dim'})|{'%crossing'}
    assert yes(s,(4,16,1))=={'%masked','%dim'}
    for g in [(8,8),(0,0,0),(-1,-8,8),(1,1,64.0),(16,16,1)]:
        assert not yes(s,g)
    for before,after in [('addrspace(3)','addrspace(1)'),('thread_position_in_threadgroup','thread_position_in_grid'),
                         ('!{!5, !6, !7}','!{!7, !6, !5}'),('!air.kernel','!air.vertex'),('size", i32 64','size", i32 128')]:
        assert not yes(s.replace(before,after))
    for before,after in [('end, label %head','head, label %end'),('%next, 16','%next, 65'),
      ('%i, 1','%i, 7'),('%i, 1','%i, 0'),('%i, 1','%i, 4294967295'),
      ('%next, %head','%next, %start'),(' 0, %start',' undef, %start'),
      ('shl nuw','ashr'),('%i, 6','%i, 32'),('%i, 6','%i, 31'),('shl nuw','lshr exact'),
      ('%off, %base','%off, %id'),('or i32 %row','add i32 %id')]:
        assert yes(s.replace(before,after))=={'%dim'},before
    mixed=s.replace('  br i1 %finish,','  %either = or i1 %finish, %dynamic\n  br i1 %either,')
    assert yes(mixed)==expect and yes(mixed.replace('or i1','and i1'))=={'%dim'}
    # Generate independent exact traces for finite groups and induction values.
    rng=random.Random(711)
    count=accepted=0
    for cmp in ('eq','ugt','uge'):
        for _ in range(225):
            start=rng.randrange(4)
            inc=rng.randrange(1,9)
            last=start+inc*rng.randrange(1,23)
            stride=rng.randrange(1,95)
            delta=rng.choice([0,1,-1,rng.randint(-30,100)])
            width=2**rng.randrange(2,6)
            g=(width,64//width,1)
            code=s.replace('0, %start',f'{start}, %start').replace('%i, 1',f'%i, {inc}').replace(
                'eq i32 %next, 16',f'{cmp} i32 %next, {last}').replace('shl nuw i32 %i, 6',f'mul i32 %i, {stride}').replace(
                '%idx, 1\n  %crossing',f'%idx, {delta}\n  %crossing')
            vals=[((x|(y*8))+i*stride+delta)&0xffffffff for x in range(width) for y in range(64//width)
                for i in range(start,last+int(cmp=='ugt'),inc)]
            ok='%crossing' in yes(code,g)
            assert ok==(max(vals)<1024)
            count+=1;accepted+=ok
    print('traces',count,'accepted',accepted,'rejected',count-accepted)
    folder.mkdir(exist_ok=True)
    for w in [8,16]:
        for tag,src in [('original',s),('folded',prove(s,(w,64//w,1))[0])]:
            m=llvm.parse_assembly(src);m.verify()
            p=folder/f'w{w}-{tag}'
            p.with_suffix('.ll').write_text(src)
            p.with_suffix('.metallib').write_bytes(library(m.as_bitcode(),b'probe'))
def check():
    data={}
    for w in [8,16]:
        answers=[]
        for id in range(64):
            x,y=id%w,id//w
            for i in range(16):
                ix=(x|(8*y))+64*i
                answers.append((ix<1024)+2*(ix<1023)+4*(1<=ix<=1024)+8+16*(x<8)+32*(ix<1024)+64)
        for tag in ['original','folded','wrong']:
            if tag=='wrong' and w==8:continue
            path=raw/f'lds-w{w}-{tag}.bin'
            got=struct.unpack('<1024I',path.read_bytes())
            bad=sum(a!=b for a,b in zip(answers,got))
            print(path.name,len(got),bad)
            data[path.name]=bad
            assert bad==(512 if tag=='wrong' else 0)
    (raw/'lds-check.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':{'test':test,'check':check}[sys.argv[1]]()
