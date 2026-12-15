"""Late WinMac SSA to standalone AIR for the PR68/71 lighting ABI.
Only the observed subset, exact published fixture dimensions and 32-lane PSOs.
No reading of MSC output, MSL or serialized DXIL here.
"""
from ssa import *
from paths import output as libs
from pathlib import Path
import sys,re,hashlib
SAMPLER='%struct._sampler_t addrspace(2)*'
IMAGES={2:'2d',4:'3d',7:'2d_array',4098:'2d'}
def image(kind,depth=False):
    name='depth' if depth else 'texture'
    return '%struct._'+name+'_'+IMAGES[kind]+'_t addrspace(1)*'
def texdef(p):return p.split()[0]+' = type opaque'
I2='<2 x i32>'
F2='<2 x float>'
UNARY={6:'fabs',7:'saturate',12:'cos',13:'sin',21:'exp2',22:'fract',
       23:'log2',24:'sqrt',25:'rsqrt',26:'rint',29:'trunc'}
MATH={'unary.f32':UNARY,'binary.f32':{35:'fmax',36:'fmin'}}
CODES={'atomicBinOp.i32':78,'flattenedThreadIdInGroup.i32':96,'bufferLoad.i32':68,
    'sampleLevel.f32':62,'sampleCmpLevelZero.f32':65,'textureLoad.f32':66,'textureStore.f32':67,
    'waveGetLaneIndex':111,'waveActiveBallot':116,'waveReadLaneAt.i32':117,
    'waveReadLaneFirst.i32':118,'waveActiveOp.f32':119,'unary.i32':30,**OPS}
FCMP='false oeq ogt oge olt ole one ord uno ueq ugt uge ult ule une true'.split()
FAST='reassoc nsz arcp contract afn'
INLINE_CONSTANTS='Param { kind: Constants { dwords: 8 }, register: 0, space: 0, visibility: All }'
INLINE_SRV='Param { kind: Srv, register: 255, space: 1, visibility: All }'

def sampler_offset(layout):
    if layout is None:
        return 40  # Standalone retained fixtures have the constants/SRV layout.
    params = layout.splitlines()[0]
    return {f'[{INLINE_CONSTANTS}]': 32, f'[{INLINE_CONSTANTS}, {INLINE_SRV}]': 40}.get(params)

class Light(Backend):
    fast=True
    def __init__(self,text,layout=None):
        super().__init__(text,'inline')
        need(self.threads in [(8,8,1),(4,8,1)],'unhandled workgroup')
        self.sampler_offset = sampler_offset(layout)
        self.pre.extend(map(texdef,[SAMPLER,image(2),image(4),image(7),image(2,True),image(7,True)]))
        self.entry=f'define void @main({H} %heap, {H} %root, {S} %group, i32 %tid, i32 %simd) {{'
        # The symbolic module can carry more than one allocation for split-wave scratch.
        for row in self.rows:
            if row[2:3]!=['global']:continue
            n,ptr,_,arr=row
            need(re.fullmatch('a[0-9]+_i32',arr) and ptr=='p3_'+arr,'unknown shared type')
            self.pre.append(f'@{n} = internal unnamed_addr addrspace(3) global [{int(arr[1:-4])} x i32] undef, align 4')
        self.rows=[row for row in self.rows if row[2:3]!=['global']]
    def render(self):
        text=super().render()
        need(text.count(f'{S}, {S})* @main')==1)
        text=text.replace(f'{S}, {S})* @main',f'{S}, i32, i32)* @main').replace('!7, !8}', '!7, !8, !10}')
        return text.replace('!8 = !{i32 3, !"air.thread_position_in_threadgroup", !"air.arg_type_name", !"uint3", !"air.arg_name", !"lane"}',
             '''!8 = !{i32 3, !"air.thread_index_in_threadgroup", !"air.arg_type_name", !"uint", !"air.arg_name", !"tid"}
!10 = !{i32 4, !"air.thread_index_in_simdgroup", !"air.arg_type_name", !"uint", !"air.arg_name", !"simd"}''')
    def call(self,k,t,name,args,attrs=''):
        out=super().call(k,t,name,args,attrs)
        if self.fast and t=='float':
            self.code[-1]=self.code[-1].replace('call float ',f'call {FAST} float ')
        return out
    def op(self,k,ty,op,*a):
        put,val=self.put,self.val
        if op=='gep':
            arr,base,zero,index=a
            need(self.defs[base][1:]==['global',arr] and self.num(zero)==0 and ty=='p3_i32','shared address')
            q=f'[{int(arr[1:-4])} x i32]'
            put(k,f'getelementptr {q}, {q} addrspace(3)* {val(base)}, {self.arg(zero)}, {self.arg(index)}')
        elif op=='cmp' and 0<=int(a[0])<16:
            put(k,f'fcmp {FCMP[int(a[0])]} {self.arg(a[1])}, {val(a[2])}')
        elif op=='bin' and (ty=='i64' or a[0] in ('SDiv','UDiv','URem')):
            opcode=a[0].lower()
            if ty=='float':
                need(opcode=='sdiv')
                opcode='fdiv'
            else:need((ty,opcode) in [('i64','mul'),('i64','lshr'),('i32','udiv'),('i32','urem')],opcode)
            put(k,f'{opcode} {self.arg(a[1])}, {val(a[2])}')
        elif op=='cast' and a[0] in ('SiToFp','UiToFp','FpToUi','FpToSi','Trunc'):
            put(k,f'{a[0].lower()} {self.arg(a[1])} to {ty}')
        elif op=='extract' and self.defs[a[0]][2] in ('dx.op.waveActiveBallot','dx.op.sampleCmpLevelZero.f32'):
            need(a[1]=='0','unsupported result lane')
            if ty=='float':put(k,f'bitcast float {val(a[0])} to float')
            else:put(k,f'or {self.arg_scalar(a[0])}, 0')
        elif op=='extract' and self.defs[a[0]][2] in ('dx.op.sampleLevel.f32','dx.op.textureLoad.f32','dx.op.bufferLoad.i32'):
            vec=I if ty=='i32' else V
            need(int(a[1]) in range(4),'status field')
            put(k,f'extractelement {vec} {val(a[0])}, i32 {a[1]}')
        elif op=='call':
            name=a[0][6:];code=self.num(a[1]);args=a[2:]
            need('dx.op.'+name==a[0])
            self.count[name]+=1
            if name in MATH:
                need(code in MATH[name],name,code)
                self.fast_op(k,MATH[name][code],*[val(x) for x in args])
            elif name=='unaryBits.i32':
                x,=args
                if code==31:self.call(k,'i32','popcount.i32',[('i32',val(x))],'readnone')
                elif code==32:
                    # FirstbitLo(0) is -1, ctz(...,false) alone would yield 32.
                    zero=put(k+'.zero',f'icmp eq i32 {val(x)}, 0')
                    result=self.call(k+'.ctz','i32','ctz.i32',[('i32',val(x)),('i1','false')],'readnone')
                    put(k,f'select i1 {zero}, i32 -1, i32 {result}')
                else:raise Unsupported(name,code)
            else:
                need(CODES.get(name)==code,name,code)
                self.intrinsic(k,name,args)
        else:super().op(k,ty,op,*a)
    def arg_scalar(self,k):
        need(self.defs[k][2]=='dx.op.waveActiveBallot')
        return 'i32 '+self.val(k)
    def fast_op(self,k,name,*values):
        return self.call(k,'float','fast_'+name+'.f32',[('float',v) for v in values],'readnone')
    def intrinsic(self,k,name,args):
        put,val=self.put,self.val
        if name in ['waveGetLaneIndex','flattenedThreadIdInGroup.i32']:
            need(not args)
            put(k,'or i32 '+('%simd' if name=='waveGetLaneIndex' else '%tid')+', 0')
        elif name=='threadIdInGroup.i32':
            axis, = map(self.num, args)
            need(axis in (0,1,2),'local thread coordinate',axis)
            x = self.threads[0]
            if axis == 0:
                put(k,f'and i32 %tid, {x-1}')
            elif axis == 1:
                put(k,f'lshr i32 %tid, {x.bit_length()-1}')
            else:
                put(k,'add i32 0, 0')
        elif name=='waveActiveBallot':
            self.call(k,'i32','simd_ballot.i32',[('i1',val(args[0]))],'convergent')
        elif name=='waveActiveOp.f32':
            x,op,sign=args
            ops={0:'sum',2:'min',3:'max'}
            need(self.num(sign)==0 and self.num(op) in ops,'reduction mode')
            self.call(k,'float','simd_'+ops[self.num(op)]+'.f32',[('float',val(x))],'convergent')
        elif name=='waveReadLaneAt.i32':
            x,lane=args
            idx=put(k+'.lane',f'trunc i32 {val(lane)} to i16')
            self.call(k,'i32','simd_shuffle.u.i32',[('i32',val(x)),('i16',idx)],'convergent')
        elif name=='waveReadLaneFirst.i32':
            self.call(k,'i32','simd_broadcast_first.u.i32',[('i32',val(args[0]))],'convergent')
        elif name=='unary.i32':
            self.call(k,'i32','reverse_bits.i32',[('i32',val(args[0]))],'readnone')
        elif name=='atomicBinOp.i32':self.atomic(k,args)
        elif name in ('textureLoad.f32','textureStore.f32'):self.image(k,name,args)
        elif name in ('sampleLevel.f32','sampleCmpLevelZero.f32'):self.sample(k,name,args)
        elif name=='bufferLoad.i32':self.typed_int(k,args)
        else:super().intrinsic(k,name,args)
    def properties(self,k):return self.record(self.defs[k][-1],'ResourceProperties')
    def annotate(self,k,obj,prop):
        ty,op,fn,_,*args=self.defs[obj]
        kind,bits=self.record(prop,'ResourceProperties')
        if fn=='dx.op.createHandleFromBinding':
            if kind not in (14,32782):return super().annotate(k,obj,prop)
            index=self.num(args[1])
            need(index in range(4) and self.record(args[0],'ResBind')==(index,index,0,3) and bits==0,'sampler ABI')
            need(self.sampler_offset is not None,'static sampler root layout')
            handle=self.put(k+'.base',f'getelementptr i8, {H} %root, i32 {self.sampler_offset}')
            self.descriptor(k+'.table',H,handle)
            sampler=self.put(k+'.slot',f'getelementptr i8, {H} %{k}.table, i32 {index*24}')
            self.descriptor(k,SAMPLER,sampler)
            return
        need(fn=='dx.op.createHandleFromHeap' and self.num(args[1])==self.num(args[2])==0,'heap contract')
        if kind in (12,4108):
            need(bits in (4,8,12,24,32,48,136),'structured stride')
            target=P
        elif kind in IMAGES:
            need(bits==1033,'image channels')
            target=image(kind)
        elif kind in [10,4106] and bits==1028:target=T
        else:return super().annotate(k,obj,prop)
        offset=self.put(k+'.offset',f'mul {self.arg(args[0])}, 24')
        if target!=P:offset=self.put(k+'.id',f'add i32 {offset}, 8')
        addr=self.put(k+'.heap',f'getelementptr i8, {H} %heap, i32 {offset}')
        self.descriptor(k,target,addr)
    def address(self,k,h,idx,extra,writing,width):
        kind,stride=self.properties(h)
        put,val=self.put,self.val
        off=val(idx)
        if kind==(4108 if writing else 12):
            need(0<=self.num(extra)<=stride-width and self.num(extra)%4==0,'stride',stride,width)
            size=put(k+'.scaled',f'mul i32 {off}, {stride}')
            off=put(k+'.offset',f'add i32 {size}, {val(extra)}')
        else:need(kind==(4107 if writing else 11) and val(extra)=='undef' and stride==0,'buffer kind',kind)
        off64=put(k+'.bytes',f'zext i32 {off} to i64')
        base=put(k+'.address',f'getelementptr i8, {P} {val(h)}, i64 {off64}')
        return put(k+'.words',f'bitcast {P} {base} to i32 addrspace(1)*')
    def raw(self,k,load,args):
        h,idx,extra,*tail=args
        mask,align=map(self.num,tail[-2:])
        n=mask.bit_length()
        need(mask in (1,3,7,15) and align==4,'raw shape')
        ptr=self.address(k,h,idx,extra,not load,n*4)
        vec='undef'
        for j in range(n):
            p=self.put(k+f'.a{j}',f'getelementptr i32, i32 addrspace(1)* {ptr}, i32 {j}')
            if load:
                word=self.put(k+f'.u{j}',f'load i32, i32 addrspace(1)* {p}, align 4')
                x=self.put(k+f'.f{j}',f'bitcast i32 {word} to float')
                vec=self.put(k if j==n-1 else k+f'.vf{j}',f'insertelement {V} {vec}, float {x}, i32 {j}')
            else:self.put(None,f'store {self.arg(tail[j])}, i32 addrspace(1)* {p}, align 4')
    def atomic(self,k,args):
        h,op,idx,extra,last,x=args
        name={0:'add.s',7:'max.u'}
        need(self.num(op) in name and self.val(last)=='undef','atomic arguments')
        ptr=self.address(k,h,idx,extra,True,4)
        self.call(k,'i32','atomic.global.'+name[self.num(op)]+'.i32',
             [('i32 addrspace(1)*',ptr),('i32',self.val(x)),('i32',0),('i32',2),('i1','true')],'argmemonly')
    def typed_int(self,k,args):
        handle,index,extra=args
        kind,bits=self.properties(handle)
        val=self.val
        need(val(extra)=='undef' and bits==1028 and kind in (10,4106),'integer typed')
        arg=(T,val(handle))
        if kind==4106:self.call(None,'void','fence_texture_buffer_1d',[arg])
        t='{ <4 x i32>, i8 }'
        read=self.call(k+'.read',t,'read_texture_buffer_1d.s.v4i32',[arg,('i32',val(index)),('i32',3 if kind==4106 else 0)],'argmemonly readonly')
        self.put(k,f'extractvalue {t} {read}, 0')
    def vector(self,k,ty,fields):
        vec=f'<{len(fields)} x {ty}>'
        value='undef'
        for i,key in enumerate(fields):
            need(self.defs[key][0]==ty,'vector type')
            value=self.put(k+f'.{i}',f'insertelement {vec} {value}, {self.arg(key)}, i32 {i}')
        return vec,value
    def image(self,k,name,args):
        handle=args[0]
        kind=self.kind(handle)
        val=self.val
        if name=='textureStore.f32':
            _,x,y,z,*tail=args
            need(kind==4098 and self.num(tail[-1])==15 and len(tail)==5 and val(z)=='undef','texture write')
            coord=self.vector(k+'.coord','i32',[x,y])
            data=self.vector(k+'.data','float',tail[:-1])
            self.call(None,'void','write_texture_2d.v4f32',[(image(kind),val(handle)),coord,data,('i32',0),('i32',3)],'argmemonly writeonly')
        else:
            _,mip,x,y,z,*offsets=args
            need(kind in (2,4,7) and self.num(mip)==0 and all(val(v)=='undef' for v in offsets),'texture read')
            coord=self.vector(k+'.coord','i32',[x,y,z] if kind==4 else [x,y])
            params=[(image(kind),val(handle)),coord]
            if kind==2:need(val(z)=='undef','2D coordinate')
            if kind==7:params.append(('i32',val(z)))
            read=self.call(k+'.read',R,'read_texture_'+IMAGES[kind]+'.v4f32',params+[('i32',0),('i32',0)],'argmemonly readonly')
            self.put(k,f'extractvalue {R} {read}, 0')
    def sample(self,k,name,args):
        cmp=name=='sampleCmpLevelZero.f32'
        h,samp,x,y,z,w,u,v,t,last=args
        val=self.val
        kind=self.kind(h)
        need(kind in (2,7) and self.kind(samp)==(32782 if cmp else 14),'sampler kind')
        need(val(w)==val(t)=='undef' and self.num(u)==self.num(v)==0,'sample offsets')
        texture=val(h)
        if cmp:texture=self.put(k+'.depth',f'bitcast {image(kind)} {texture} to {image(kind,True)}')
        params=[(image(kind,cmp),texture),(SAMPLER,val(samp))]
        if cmp:params.append(('i32',0))
        params.append(self.vector(k+'.uv','float',[x,y]))
        if kind==7:
            rounded=self.fast_op(k+'.rounded','rint',val(z))
            layer=self.put(k+'.layer',f'fptoui float {rounded} to i32')
            params.append(('i32',layer))
        else:need(val(z)=='undef','unexpected layer')
        if cmp:params.append(('float',val(last)))
        else:need(self.defs[last]==['float','float','0'],'expected level zero')
        params.extend([('i1','true'),(I2,'zeroinitializer'),('i1','true'),('float','0.0'),('float','0.0'),('i32',0)])
        name=('sample_compare_depth_' if cmp else 'sample_texture_')+IMAGES[kind]+('.f32' if cmp else '.v4f32')
        result='{ float, i8 }' if cmp else R
        read=self.call(k+'.sample',result,name,params,'argmemonly convergent readonly')
        self.put(k,f'extractvalue {result} {read}, 0')

def compile_air(stem,suffix='',clean=True,backend=Light):
    b=backend((d/(stem+'.ssa')).read_text())
    text=b.render()
    label=stem+suffix
    need('dx.op' not in text)
    (d/(label+'.ll')).write_text(text)
    with llvm.create_context() as ctx:
        with llvm.parse_assembly(text,context=ctx) as mod:
            mod.verify()
            if clean:
                pm=llvm.create_module_pass_manager()
                pm.add_instruction_combining_pass()
                pm.add_cfg_simplification_pass()
                pm.add_gvn_pass()
                pm.add_dead_code_elimination_pass()
                pm.run(mod)
                mod.verify()
            final=str(mod)
            blob=library(mod.as_bitcode(),b'main')
    (d/(label+'-final.ll')).write_text(final)
    (libs/(label+'.metallib')).write_bytes(blob)
    print(label,len(blob),hashlib.sha256(blob).hexdigest(),final.count('call void @air.wg.barrier'),flush=True)
if __name__=='__main__':
    for item in sys.argv[1:]:
        compile_air('light-'+item)
