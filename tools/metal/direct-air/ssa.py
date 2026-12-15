"""Second experimental backend. Input is a live WinMac SSA graph, never a DXIL file.
Only the validated operations and two explicit host ABIs. Reject anything else.
Assumes the same in-bounds backing resources, thread counts and flags as the replay.
"""
import math
from collections import Counter
from paths import graphs as d, output as work
from emit import llvm,library

T='%struct._texture_buffer_1d_t addrspace(1)*'
V='<4 x float>'
I='<4 x i32>'
R='{ <4 x float>, i8 }'
H='i8 addrspace(2)*'
P='i8 addrspace(1)*'
C='i32 addrspace(2)*'
L='i32 addrspace(3)*'
S='<3 x i32>'
KINDS={11:P,4107:P,10:T,4106:T,13:C}
SYS={'groupId.i32':(94,'group'),'threadIdInGroup.i32':(95,'lane')}
BASE='''target triple = "air64-apple-macosx15.0.0"
%struct._texture_buffer_1d_t = type opaque'''
META='''!air.version = !{!0}
!air.language_version = !{!1}
!air.kernel = !{!2}
!0 = !{i32 2, i32 7, i32 0}
!1 = !{!"Metal", i32 3, i32 2, i32 0}
!2 = !{void (i8 addrspace(2)*, i8 addrspace(2)*, <3 x i32>, <3 x i32>)* @main, !3, !4, !9}
!3 = !{}
!4 = !{!5, !6, !7, !8}
!5 = !{i32 0, !"air.indirect_buffer", !"air.location_index", i32 0, i32 1, !"air.read", !"air.address_space", i32 2, !"air.struct_type_info", !3, !"air.arg_type_name", !"Entry", !"air.arg_name", !"heap"}
!6 = !{i32 1, !"air.indirect_buffer", !"air.location_index", i32 2, i32 1, !"air.read", !"air.address_space", i32 2, !"air.struct_type_info", !3, !"air.arg_type_name", !"Root", !"air.arg_name", !"root"}
!7 = !{i32 2, !"air.threadgroup_position_in_grid", !"air.arg_type_name", !"uint3", !"air.arg_name", !"group"}
!8 = !{i32 3, !"air.thread_position_in_threadgroup", !"air.arg_type_name", !"uint3", !"air.arg_name", !"lane"}
!9 = !{!"air.max_work_group_size", i32 THREADS}
'''
OPS={'createHandleFromBinding':217,'createHandleFromHeap':218,'annotateHandle':216,
    'cbufferLoadLegacy.i32':59,'rawBufferLoad.f32':139,'rawBufferStore.i32':140,
    'barrier':80,'bufferLoad.f32':68,'bufferStore.f32':69,'legacyF16ToF32':131,
    'legacyF32ToF16':130,'tertiary.f32':46,**{k:v for k,(v,_) in SYS.items()}}

class Unsupported(ValueError):pass
def need(ok,*what):
    if not ok:raise Unsupported(*what)

class Backend:
    def __init__(self,text,abi):
        self.rows=[line.split() for line in text.splitlines()]
        head,x,y,z,words,size=self.rows.pop(0)
        self.threads=tuple(map(int,(x,y,z)))
        self.words=int(words)
        self.size=int(size)
        self.abi=abi
        need(head=='compute' and min(self.threads)>0 and math.prod(self.threads)<=1024 and 0<=self.words<=8192)
        need((abi,self.size) in [('indirect',16),('inline',32)],'root ABI',head)
        self.unroll_block = None
        if self.rows and self.rows[-1][:1] == ['loop-unroll']:
            _, block, count = self.rows.pop()
            need(count == '2' and block.startswith('b') and block[1:].isdigit(), 'loop hint', block, count)
            self.unroll_block = block
        self.defs={key:row[1:] for row in self.rows for key in [row[0]] if key[0] in 'gcv' and key[1:].isdigit()}
        self.code=[]
        self.pre=[BASE]
        self.decl={}
        self.count=Counter()
        self.entry=f'define void @main({H} %heap, {H} %root, {S} %group, {S} %lane) {{'
    def num(self,k):
        ty,op,n=self.defs[k]
        need(op=='int' and ty.startswith('i'),'expected constant',k)
        return int(n)
    def val(self,k):
        ty,op,*a=self.defs[k]
        if k.startswith('v'):return '%'+k
        if op=='global':return '@'+k
        if op=='int':return a[0] if ty!='i1' else str(int(a[0])&1)
        if op=='float' and ty=='float':return f'bitcast (i32 {a[0]} to float)'
        if op=='undef':return 'undef'
        raise Unsupported('operand',k)
    def record(self,k,kind):
        ty,op,*fields=self.defs[k]
        need((ty,op)==('dx.types.'+kind,'record'),'record',k)
        return tuple(map(self.num,fields))
    def put(self,k,line):
        self.code.append('  '+(('%'+k+' = ') if k else '')+line)
        return '%'+k if k else None
    def call(self,k,t,name,args,attrs=''):
        types=', '.join(ty for ty,v in args)
        decl=f'declare {t} @air.{name}({types}) nounwind {attrs}'.rstrip()
        need(self.decl.setdefault(name,decl)==decl,'conflicting call',name)
        fields=', '.join(f'{ty} {v}' for ty,v in args)
        return self.put(k,f'call {t} @air.{name}({fields})')
    def arg(self,k):
        return self.defs[k][0]+' '+self.val(k)
    def op(self,k,ty,op,*a):
        emit=self.put
        val=self.val
        if op=='bin':
            tag,x,y=a
            opcode=tag.lower()
            if ty=='float':
                need(opcode in ('add','mul','sub'),op,tag)
                opcode='f'+opcode
            else:need(ty in ('i32','i1') and opcode in 'add mul sub and or xor shl lshr ashr'.split(),op,ty,tag)
            emit(k,f'{opcode} {ty} {val(x)}, {val(y)}')
        elif op=='cast':
            tag,x=a
            need(tag in ('Bitcast','FpTrunc','ZExt'),tag)
            emit(k,f'{tag.lower()} {self.arg(x)} to {ty}')
        elif op=='cmp':
            ix,x,y=a
            need(32<=int(ix)<=41,op,ix)
            pred='eq ne ugt uge ult ule sgt sge slt sle'.split()[int(ix)-32]
            emit(k,f'icmp {pred} {self.arg(x)}, {val(y)}')
        elif op=='select':
            c,x,y=a
            emit(k,f'select {self.arg(c)}, {self.arg(x)}, {self.arg(y)}')
        elif op=='phi':
            need(ty in ('i32','float','i1') and len(a)>0 and len(a)%2==0,op,ty)
            emit(k,f'phi {ty} '+', '.join(f'[ {val(v)}, %{b} ]' for v,b in zip(a[::2],a[1::2])))
        elif op=='gep':
            arr,p,zero,idx=a
            need(ty=='p3_i32' and self.num(zero)==0 and arr==f'a{self.words}_i32' and p=='g0',op,a)
            array=f'[{self.words} x i32]'
            emit(k,f'getelementptr {array}, {array} addrspace(3)* @g0, i32 0, {self.arg(idx)}')
        elif op=='load':
            p,=a
            need(ty=='i32' and self.defs[p][0]=='p3_i32','LDS load')
            emit(k,f'load i32, {L} {val(p)}, align 4')
        elif op=='store':
            p,x=a
            need(self.defs[p][0]=='p3_i32' and self.defs[x][0]=='i32','LDS store')
            emit(None,f'store i32 {val(x)}, {L} {val(p)}, align 4')
        elif op=='extract':
            v,n=a
            need(int(n) in range(4),'status or unknown field',a)
            t,tag,fn,_,*args=self.defs[v]
            need(tag=='call',op,a)
            if fn=='dx.op.cbufferLoadLegacy.i32':vec=I
            elif fn=='dx.op.bufferLoad.f32':vec=V
            elif fn=='dx.op.rawBufferLoad.f32':
                mask=self.num(args[-2])
                need(mask & (1<<int(n)),'read masked field',k)
                vec=V
            else:raise Unsupported('extract from',fn)
            emit(k,f'extractelement {vec} {val(v)}, i32 {n}')
        elif op=='call':
            fn,code,*args=a
            name=fn[6:]
            need(fn.startswith('dx.op.') and OPS.get(name)==self.num(code),fn,code)
            self.count[name]+=1
            self.intrinsic(k,name,args)
        else:raise Unsupported('operation',op)
    def render(self):
        block = None
        hinted = False
        for row in self.rows:
            key,*a=row
            if key=='block':
                block = a[0]
                self.code.append(block+':')
            elif key=='br':self.put(None,'br label %'+a[0])
            elif key=='cond':
                attach = ''
                if self.unroll_block is not None and block == self.unroll_block:
                    need(not hinted and a[1] != block and a[2] == block, 'loop hint requires a conditional backedge', block)
                    attach = ', !llvm.loop !10000'
                    hinted = True
                self.put(None,f'br {self.arg(a[0])}, label %{a[1]}, label %{a[2]}{attach}')
            elif key=='ret':self.put(None,'ret void')
            elif key.startswith('c'):continue
            elif key.startswith('g'):
                need(key=='g0' and a==[f'p3_a{self.words}_i32','global',f'a{self.words}_i32'],'global',row)
                self.pre.append(f'@g0 = internal unnamed_addr addrspace(3) global [{self.words} x i32] undef, align 4')
            else:
                need(key.startswith('v'),'key',key)
                self.op(key,*a)
        need(hinted == (self.unroll_block is not None), 'loop hint has no matching branch')
        result = '\n'.join([*self.pre,self.entry,*self.code,'}',*self.decl.values(),META.replace('THREADS',str(math.prod(self.threads)))])
        if hinted:
            result += '\n!10000 = distinct !{!10000, !10001}\n!10001 = !{!"llvm.loop.unroll.count", i32 2}\n'
        return result
    def kind(self,k):
        ty,op,fn,_,obj,prop=self.defs[k]
        need(fn=='dx.op.annotateHandle' and ty=='dx.types.Handle','untyped resource')
        return self.record(prop,'ResourceProperties')[0]
    def descriptor(self,k,ty,base):
        ptr=self.put(k+'.ptr',f'bitcast {H} {base} to {ty} addrspace(2)*')
        self.put(k,f'load {ty}, {ty} addrspace(2)* {ptr}, align 8')
    def annotate(self,k,obj,prop):
        ty,op,fn,_,*args=self.defs[obj]
        kind,bits=self.record(prop,'ResourceProperties')
        if fn=='dx.op.createHandleFromBinding':
            sig=self.record(args[0],'ResBind')
            if sig==(0,0,0,2) and (kind,bits)==(13,self.size):
                if self.abi=='inline':self.put(k,f'bitcast {H} %root to {C}')
                else:self.descriptor(k,C,'%root')
            elif sig==(255,255,1,0) and (kind,bits)==(11,0) and self.abi=='inline':
                p=self.put(k+'.root',f'getelementptr i8, {H} %root, i32 {self.size}')
                self.descriptor(k,P,p)
            else:raise Unsupported('root binding',sig,kind,bits)
            return
        need(fn=='dx.op.createHandleFromHeap','unexpected handle source')
        need((kind in (11,4107) and bits==0) or (kind in (10,4106) and bits==1033),'unsupported descriptor',kind,bits)
        offset=self.put(k+'.step',f'mul {self.arg(args[0])}, 24')
        if KINDS[kind]==T:offset=self.put(k+'.id',f'add i32 {offset}, 8')
        p=self.put(k+'.entry',f'getelementptr i8, {H} %heap, i32 {offset}')
        self.descriptor(k,KINDS[kind],p)
    def raw(self,k,load,args):
        handle,offset,extra,*tail=args
        mask,align=map(self.num,tail[-2:])
        need(self.val(extra)=='undef' and align==4 and self.kind(handle)==(11 if load else 4107),'raw parameters',k)
        need(mask in (1,3,15) if load else mask==1,'raw mask',mask)
        idx=self.put(k+'.byte',f'zext {self.arg(offset)} to i64')
        p=self.put(k+'.base',f'getelementptr i8, {P} {self.val(handle)}, i64 {idx}')
        if not load:
            ptr=self.put(k+'.data',f'bitcast {P} {p} to i32 addrspace(1)*')
            self.put(None,f'store {self.arg(tail[0])}, i32 addrspace(1)* {ptr}, align 4')
            return
        # Never extend a partial load across the valid range. All offsets are in bytes.
        ptr=self.put(k+'.data',f'bitcast {P} {p} to float addrspace(1)*')
        vec='undef'
        n=mask.bit_length()
        for j in range(n):
            addr=self.put(k+f'.at{j}',f'getelementptr float, float addrspace(1)* {ptr}, i32 {j}')
            value=self.put(k+f'.f{j}',f'load float, float addrspace(1)* {addr}, align 4')
            vec=self.put(k if j==n-1 else k+f'.add{j}',f'insertelement {V} {vec}, float {value}, i32 {j}')
    def texture(self,k,load,args):
        handle,offset,extra,*tail=args
        kind=self.kind(handle)
        need(self.val(extra)=='undef' and kind in ((10,4106) if load else (4106,)),'texture parameters',k)
        arg=(T,self.val(handle))
        params=[arg,('i32',self.val(offset))]
        if load:
            if kind==4106:self.call(None,'void','fence_texture_buffer_1d',[arg])
            data=self.call(k+'.read',R,'read_texture_buffer_1d.v4f32',params+[('i32',3 if kind==4106 else 0)],'argmemonly readonly')
            self.put(k,f'extractvalue {R} {data}, 0')
        else:
            need(len(tail)==5 and self.num(tail[-1])==15,'partial typed store')
            vec='undef'
            for j,item in enumerate(tail[:-1]):
                vec=self.put(k+f'.lane{j}',f'insertelement {V} {vec}, {self.arg(item)}, i32 {j}')
            self.call(None,'void','write_texture_buffer_1d.v4f32',params+[(V,vec),('i32',3)],'argmemonly writeonly')
    def legacy(self,k,v):
        # Reproduce the MSC expansion in this workload, including exceptional lanes.
        # This is not a general correctly-rounded implementation of binary16 RTZ.
        put=self.put
        bits=put(k+'.bits',f'bitcast float {v} to i32')
        exp=put(k+'.exp',f'and i32 {bits}, 2139095040')
        exceptional=put(k+'.special',f'icmp eq i32 {exp}, 2139095040')
        clipped=self.call(k+'.range','float','fast_clamp.f32',[('float',v),('float','-6.550400e+04'),('float','6.550400e+04')],'readnone')
        raw=put(k+'.int',f'bitcast float {clipped} to i32')
        high=put(k+'.rt',f'and i32 {raw}, -8192')
        masked=put(k+'.clip',f'bitcast i32 {high} to float')
        take=put(k+'.take',f'select i1 {exceptional}, float {v}, float {masked}')
        h=put(k+'.h',f'fptrunc float {take} to half')
        z=put(k+'.i',f'bitcast half {h} to i16')
        put(k,f'zext i16 {z} to i32')
    def intrinsic(self,k,op,a):
        val,put,num=self.val,self.put,self.num
        if op in SYS:
            axis=num(a[0])
            need(axis in range(3),'axis')
            put(k,f'extractelement {S} %{SYS[op][1]}, i32 {axis}')
        elif op=='createHandleFromBinding':
            bind,index,nu=a
            need(num(nu)==0 and num(index)==self.record(bind,'ResBind')[0],'binding index')
        elif op=='createHandleFromHeap':
            idx,sampler,nu=a
            need(num(sampler)==num(nu)==0,'sampler or nonuniform descriptor')
        elif op=='annotateHandle':self.annotate(k,*a)
        elif op=='cbufferLoadLegacy.i32':
            handle,reg=a
            need(self.kind(handle)==13 and 0<=num(reg)<self.size//16,'constant range',a)
            addr=put(k+'.off',f'getelementptr i32, {C} {val(handle)}, i32 {num(reg)*4}')
            ptr=put(k+'.ptr',f'bitcast {C} {addr} to {I} addrspace(2)*')
            put(k,f'load {I}, {I} addrspace(2)* {ptr}, align 4')
        elif op=='barrier':
            mode=num(a[0])
            need(mode in (9,11),'barrier mode',mode)
            if mode==11:self.call(None,'void','atomic.fence',[('i32',i) for i in [7,4,3]],'convergent')
            self.call(None,'void','wg.barrier',[('i32',2 if mode==9 else 0),('i32',1)],'convergent')
        elif op in ('rawBufferLoad.f32','rawBufferStore.i32'):self.raw(k,'Load' in op,a)
        elif op in ('bufferLoad.f32','bufferStore.f32'):self.texture(k,'Load' in op,a)
        elif op=='legacyF32ToF16':self.legacy(k,val(a[0]))
        elif op=='legacyF16ToF32':
            i=put(k+'.i',f'trunc {self.arg(a[0])} to i16')
            h=put(k+'.h',f'bitcast i16 {i} to half')
            self.call(k,'float','convert.f.f32.f.f16',[('half',h)],'readnone')
        elif op=='tertiary.f32':
            self.call(k,'float','fma.f32',[('float',val(x)) for x in a],'readnone')
        else:raise Unsupported(op)

def save(stem,abi,out=None,backend=Backend,clean=False):
    src=(d/(stem+'.ssa')).read_text()
    b=backend(src,abi)
    dest=out or d/stem
    text=b.render()
    need('dx.op' not in text,'untranslated op')
    dest.with_suffix('.ll').write_text(text)
    m=llvm.parse_assembly(text)
    m.verify()
    if clean:
        pm=llvm.create_module_pass_manager()
        pm.add_instruction_combining_pass()
        pm.add_cfg_simplification_pass()
        pm.add_gvn_pass()
        pm.add_dead_code_elimination_pass()
        pm.run(m)
        m.verify()
        (d/(dest.name+'-clean.ll')).write_text(str(m))
    lib=library(m.as_bitcode(),b'main')
    dest.with_suffix('.metallib').write_bytes(lib)
    print(dest.name,b.threads,len(text),len(lib),dict(b.count),flush=True)
if __name__=='__main__':
    import sys
    for cmd in sys.argv[1:]:
        if cmd=='controls':
            for p in sorted(d.glob('mixed-*.ssa')):save(p.stem,'indirect')
        elif cmd in ('matrices','clean'):
            for i in range(3):
                for name,label in [('plain','ssa'),('bounds','ssaB'),('read','ssaR'),('both','ssaBR')]:
                    save(f'h{i}-{name}','inline',work/(f'h{i}-{label}'+('C' if cmd=='clean' else '')),clean=cmd=='clean')
        else:raise ValueError(cmd)
