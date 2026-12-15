"""Guarded, bounded scalar reads. Match the existing view-only control on both compilers."""
from word_ir import *
import view_native as vn
modes=['repeated','other','both']
def applies(mode,slot):
    assert mode in modes
    return mode=='both' or (slot in (67,95))==(mode=='repeated')
def lower(x,index,base):
    k='%word.'+x[1:]+'.'
    # No inbounds on the data offset. The guard guarantees at least one whole word.
    return f"""  {k}addr = bitcast i8 addrspace(2)* {base} to i32 addrspace(1)* addrspace(2)*
  {k}base = load i32 addrspace(1)*, i32 addrspace(1)* addrspace(2)* {k}addr, align 8
  {k}meta = getelementptr i8, i8 addrspace(2)* {base}, i64 16
  {k}length = bitcast i8 addrspace(2)* {k}meta to i64 addrspace(2)*
  {k}bytes = load i64, i64 addrspace(2)* {k}length, align 8
  {k}width = lshr i64 {k}bytes, 2
  {k}index = zext i32 {index} to i64
  {k}valid = icmp ult i64 {k}index, {k}width
  {k}safe = select i1 {k}valid, i64 {k}index, i64 0
  {k}p = getelementptr i32, i32 addrspace(1)* {k}base, i64 {k}safe
  {k}raw = load i32, i32 addrspace(1)* {k}p, align 4
  {k}x = select i1 {k}valid, i32 {k}raw, i32 0
  {k}vec = insertelement <4 x i32> <i32 0, i32 0, i32 0, i32 1>, i32 {k}x, i64 0
  {x} = insertvalue {{ <4 x i32>, i8 }} undef, <4 x i32> {k}vec, 0"""
def inputs(h,stage,mode):
    p,ll=source(h,stage);text=ll.read_text()
    ctrl=file(h,stage,'all')
    original=apply(text,choose(h,text))
    assert original==ctrl.with_suffix('.input.ll').read_text() and '%word.' not in original
    replace={}
    for slot,n,result,idx,desc,line,why in facts(h,text):
        if why!='x' or not applies(mode,slot):continue
        assert line not in replace and n>0
        replace[line]=lower(result,idx,desc)
    edited='\n'.join(replace.get(ln,ln)for ln in original.split('\n'))
    assert edited.count('.raw = load i32, i32 addrspace(1)* %word.')==len(replace)>0
    assert edited.count('@air.read_texture_buffer_1d.s.v4i32(')+len(replace)==original.count('@air.read_texture_buffer_1d.s.v4i32(')
    return p,ll,ctrl,edited,len(replace)
def variant(h,stage,mode):
    if mode in ('orig','clean'):return file(h,stage,'all')
    return storage(h)[0]/(stage+'-'+mode+'.metallib')
def build_word(task,h):
    a,r=storage(h);data=[]
    for stage in compilers:
        for mode in modes:
            p,ll,ctrl,edited,count=inputs(h,stage,mode)
            q=variant(h,stage,mode);inp=q.with_suffix('.input.ll')
            if task=='run' and not inp.exists():inp.write_text(edited)
            assert inp.read_text()==edited
            if stage=='msc':emit_apple(task,p.read_bytes(),edited,q,r)
            else:
                j=root/'air/scripts'
                sp.run([j/'py',j/'view_direct.py',task,p,ll,inp,q],check=True)
            front=detail(ctrl.with_suffix('.ll').read_text())
            end=detail(q.with_suffix('.ll').read_text())
            assert front[1]-end[1]==count and front[0]==end[0] and front[2:7]==end[2:7]
            data.append([stage,mode,count,sha(p),sha(ctrl),sha(inp),sha(q),sha(q.with_suffix('.ll')),*front,*end])
            print(h[:4],stage,mode,count,front,end,flush=True)
    write(r/'build.csv','stage mode count lib ctrl input result text '+' '.join('before_'+k for k in fields.split())+' '+fields,data,task)
def native_word(task,h):
    fn=FunctionType(vn.native.__code__,dict(vars(vn),stems=storage,file=variant))
    fn(task,h,modes)
if __name__=='__main__':
    task,action,subset=sys.argv[1:]
    assert action in ('build','native') and task in ('run','audit')
    if task=='run' and action=='native':held=lock()
    for h in target_set(subset):
        plan('audit',h)
        (build_word if action=='build' else native_word)(task,h)
