"""Direct selection for 32-thread WinMac Resolve and Gather graphs.
Uses post-plan SSA and StageBinding only. No converter or Apple source compiler.
Intended for PSO comparison. Dispatch only the separately generated fixtures.
"""
from light_air import *
from rt_graph import a,r,rows
import csv,traceback,subprocess as sp,collections
CUBE='%struct._texture_cube_t addrspace(1)*'
KINDS_RT={1:'2d',2:'2d',4:'3d',5:'cube',7:'2d_array',4098:'2d',4100:'3d'}
def tex(t):
    return CUBE if t==5 else image({1:2,4098:2,4100:4}.get(t,t))
META_RT='''
!11 = !{i32 5, !"air.indirect_buffer", !"air.location_index", i32 1, i32 1, !"air.read", !"air.address_space", i32 2, !"air.struct_type_info", !3, !"air.arg_type_name", !"SamplerTable", !"air.arg_name", !"samplers"}
!12 = !{i32 6, !"air.thread_index_in_quadgroup", !"air.arg_type_name", !"ushort", !"air.arg_name", !"quad"}
'''
ROOT_SIG='[Param { kind: Constants { dwords: 8 }, register: 0, space: 0, visibility: All }, Param { kind: Srv, register: 255, space: 1, visibility: All }]'
MORE={'getDimensions':72,'textureGather.f32':73,'waveActiveBit.i32':120,
      'sample.f32':60,'bufferStore.i32':69}
class RT(Light):
    linear_test=False
    def __init__(self,text,layout):
        Backend.__init__(self,text,'inline')
        need(self.threads in [(8,4,1),(32,1,1)] and self.words==0,'threads')
        signature,ns=layout.splitlines()
        need(signature==ROOT_SIG and self.size==32,'layout')
        self.ns=int(ns)
        self.pre.extend(map(texdef,[SAMPLER,image(2),image(4),image(7),image(2,True),image(7,True),CUBE]))
        self.entry=f'define void @main({H} %heap, {H} %root, {S} %group, i32 %tid, i32 %simd, {H} %samplers, i16 %quad) {{'
        self.tile=self.threads==(8,4,1) and not self.linear_test and any(
            l[3:4]==['dx.op.sample.f32'] for l in self.rows)
        self.records={}
        self.fields=collections.defaultdict(set)
        for row in self.rows:
            if row[2:3]==['extract']:self.fields[row[3]].add(int(row[4]))
            if row[0][0]!='g':continue
            k,p,op,arr,init=row
            need(op=='constant' and re.fullmatch(r'a[0-9]+_i32',arr) and p=='p0_'+arr)
            ty,record,*vals=self.defs[init]
            need(ty==arr and record=='record' and len(vals)==int(arr[1:-4]))
            data=', '.join('i32 '+str(self.num(c)) for c in vals)
            self.pre.append(f'@{k} = internal unnamed_addr addrspace(2) constant [{len(vals)} x i32] [{data}], align 4')
        self.rows=[l for l in self.rows if l[0][0]!='g']
    def render(self):
        text=super().render()
        if self.tile:
            # 8x4 implicit sampling. Physical bits [4 3 2 1 0] become
            # logical flat index bits [4 1 3 2 0]. Leave SIMD and quad IDs alone.
            need(text.count('i32 %tid, i32 %simd,')==1 and text.count('\nb0:\n')==1)
            text=text.replace('i32 %tid, i32 %simd,','i32 %phys, i32 %simd,').replace('\nb0:\n',"""
b0:
  %uv.fixed = and i32 %phys, 17
  %uv.xpair = and i32 %phys, 12
  %uv.x = lshr i32 %uv.xpair, 1
  %uv.oddy = and i32 %phys, 2
  %uv.y = shl i32 %uv.oddy, 2
  %uv.xy = or i32 %uv.x, %uv.y
  %tid = or i32 %uv.fixed, %uv.xy
""")
        need(text.count(f'{S}, i32, i32)* @main')==1)
        return text.replace(f'{S}, i32, i32)* @main',f'{S}, i32, i32, {H}, i16)* @main').replace('!7, !8, !10}', '!7, !8, !10, !11, !12}')+META_RT
    def op(self,k,ty,op,*q):
        put,val=self.put,self.val
        if op=='gep' and ty=='p0_i32':
            arr,base,zero,index=q
            need(self.defs[base][1:3]==['constant',arr] and self.num(zero)==0)
            vec=f'[{int(arr[1:-4])} x i32]'
            put(k,f'getelementptr {vec}, {vec} addrspace(2)* @{base}, i32 0, {self.arg(index)}')
        elif op=='load' and self.defs[q[0]][0]=='p0_i32':
            put(k,f'load i32, {C} {val(q[0])}, align 4')
        elif op=='bin' and ty=='i64' and q[0] in ('Or','Shl'):
            put(k,f'{q[0].lower()} {self.arg(q[1])}, {val(q[2])}')
        elif op=='cast' and q[0]=='SExt':
            put(k,f'sext {self.arg(q[1])} to {ty}')
        elif op=='extract' and self.defs[q[0]][2] in ('dx.op.sample.f32','dx.op.textureGather.f32','dx.op.getDimensions'):
            need(int(q[1]) in range(4))
            put(k,f'extractelement {V if ty=="float" else I} {val(q[0])}, i32 {q[1]}')
        elif op=='call' and q[0]=='dx.op.unary.f32' and self.num(q[1]) in [27,28]:
            self.fast_op(k,{27:'floor',28:'ceil'}[self.num(q[1])],val(q[2]))
        elif op=='call' and q[0]=='dx.op.unaryBits.i32' and self.num(q[1])==33:
            zero=put(k+'.zero',f'icmp eq {self.arg(q[2])}, 0')
            clz=self.call(k+'.clz','i32','clz.i32',[('i32',val(q[2])),('i1','false')],'readnone')
            put(k,f'select i1 {zero}, i32 -1, i32 {clz}')
        elif op=='call' and q[0].startswith('dx.op.') and q[0][6:] in MORE:
            name=q[0][6:];need(self.num(q[1])==MORE[name])
            self.intrinsic(k,name,q[2:])
        else:super().op(k,ty,op,*q)
    def intrinsic(self,k,name,args):
        put,val=self.put,self.val
        if name=='threadIdInGroup.i32':
            axis=self.num(args[0]);need(axis in [0,1])
            x=self.threads[0]
            put(k,f'and i32 %tid, {x-1}' if not axis else f'lshr i32 %tid, {x.bit_length()-1}')
        elif name=='createHandleFromHeap':
            need(tuple(map(self.num,args[1:])) in [(0,0),(-1,0),(0,-1)])
        elif name=='waveActiveBit.i32':
            x,op=args;need(self.num(op)==1)
            self.call(k,'i32','simd_or.u.i32',[('i32',val(x))],'convergent')
        elif name=='bufferStore.i32':
            h,idx,extra,*data,mask=args
            need(self.properties(h)==(4106,1028) and val(extra)=='undef' and self.num(mask)==15 and len(data)==4)
            vector=self.vector(k+'.data','i32',data)
            self.call(None,'void','write_texture_buffer_1d.s.v4i32',[(T,val(h)),('i32',val(idx)),vector,('i32',3)],'argmemonly writeonly')
        elif name=='getDimensions':self.dimensions(k,*args)
        elif name in ['textureGather.f32','sample.f32']:self.sample(k,name,args)
        else:super().intrinsic(k,name,args)
    def address(self,k,h,idx,extra,writing,width):
        kind,stride=self.properties(h)
        if kind!=12 or extra.startswith('c'):
            return super().address(k,h,idx,extra,writing,width)
        # These are loaded loop counts and nonconstant subrecord offsets.
        # Prove four-byte alignment. Real buffer bounds still require input data.
        def aligned(key,depth=3):
            ty,op,*q=self.defs[key]
            if ty!='i32':return False
            if op=='int':return int(q[0])%4==0
            if not depth or op!='bin':return False
            if q[0]=='Add':return all(aligned(x,depth-1) for x in q[1:])
            if q[0] in ('Mul','And'):return any(aligned(x,depth-1) for x in q[1:])
            return False
        need(not writing and aligned(extra) and stride>=width,'dynamic offset',k)
        self.count['dynamic_fields']+=1
        size=self.put(k+'.scaled',f'mul {self.arg(idx)}, {stride}')
        off=self.put(k+'.offset',f'add i32 {size}, {self.val(extra)}')
        z=self.put(k+'.bytes',f'zext i32 {off} to i64')
        base=self.put(k+'.address',f'getelementptr i8, {P} {self.val(h)}, i64 {z}')
        return self.put(k+'.words',f'bitcast {P} {base} to i32 addrspace(1)*')
    def atomic(self,k,args):
        h,op,idx,extra,last,x=args
        if self.num(op)!=6:return super().atomic(k,args)
        need(self.val(last)=='undef')
        ptr=self.address(k,h,idx,extra,True,4)
        self.call(k,'i32','atomic.global.min.u.i32',
            [('i32 addrspace(1)*',ptr),('i32',self.val(x)),('i32',0),('i32',2),('i1','true')],'argmemonly')
    def annotate(self,k,obj,prop):
        ty,op,fn,_,*args=self.defs[obj]
        kind,bits=self.record(prop,'ResourceProperties')
        if fn=='dx.op.createHandleFromBinding':
            if kind not in (14,32782):return Backend.annotate(self,k,obj,prop)
            idx=self.num(args[1])
            need(0<=idx<self.ns and self.record(args[0],'ResBind')==(idx,idx,0,3) and bits==0,'static sampler')
            ptr=self.put(k+'.tab',f'getelementptr i8, {H} %root, i32 40')
            self.descriptor(k+'.table',H,ptr)
            addr=self.put(k+'.slot',f'getelementptr i8, {H} %{k}.table, i32 {24*idx}')
            self.descriptor(k,SAMPLER,addr)
            return
        need(fn=='dx.op.createHandleFromHeap')
        sampler=self.num(args[1])!=0
        need(sampler==(kind in (14,32782)),'heap class')
        table='%samplers' if sampler else '%heap'
        pos=self.put(k+'.step',f'mul {self.arg(args[0])}, 24')
        off=self.put(k+'.bytes',f'zext i32 {pos} to i64')
        base=self.put(k+'.rec',f'getelementptr i8, {H} {table}, i64 {off}')
        self.records[k]=base
        if sampler:
            need(bits==0);target=SAMPLER
        elif kind in (11,12,4107,4108):
            need(bits==0 if kind in (11,4107) else (0<bits<=2048 and bits%4==0),'stride')
            target=P
        else:
            if kind in (10,4106):
                need(bits in (1028,1033));target=T
            else:
                need(kind in KINDS_RT and bits==1033,'image descriptor',kind,bits)
                target=tex(kind)
            base=self.put(k+'.id',f'getelementptr i8, {H} {base}, i32 8')
        self.descriptor(k,target,base)
    def metadata(self,k,h):
        addr=self.put(k+'.meta',f'getelementptr i8, {H} {self.records[h]}, i32 16')
        ptr=self.put(k+'.mp',f'bitcast {H} {addr} to {C}')
        return self.put(k+'.mw',f'load i32, {C} {ptr}, align 4')
    def dimensions(self,k,h,mip):
        kind,stride=self.properties(h)
        fields=sorted(self.fields[k])
        results={}
        if kind in (11,12):
            need(self.val(mip)=='undef' and fields==[0])
            size=self.metadata(k,h)
            results[0]=size if kind==11 else self.put(k+'.div',f'udiv i32 {size}, {stride}')
        else:
            need(kind in (1,2,4) and self.num(mip)==0)
            suffix='_texture_'+KINDS_RT[kind]
            arg=[(tex(kind),self.val(h))]
            levels=self.call(k+'.levels','i32','get_num_mip_levels'+suffix,arg,'argmemonly readonly')
            null=self.call(k+'.null','i1','is_null'+suffix,arg,'argmemonly readonly')
            empty=self.put(k+'.empty',f'icmp eq i32 {levels}, 0')
            invalid=self.put(k+'.invalid',f'or i1 {empty}, {null}')
            for j in fields:
                if j==3:result=levels
                else:
                    need(j<{1:1,2:2,4:3}[kind])
                    dim=['width','height','depth'][j]
                    result=self.call(k+'.'+dim,'i32','get_'+dim+suffix,arg+[('i32','0')],'argmemonly readonly')
                results[j]=self.put(k+f'.q{j}',f'select i1 {invalid}, i32 0, i32 {result}')
        vec='undef'
        for j in fields:
            vec=self.put(k if j==fields[-1] else k+f'.d{j}',f'insertelement {I} {vec}, i32 {results[j]}, i32 {j}')
    def image(self,k,name,args):
        val=self.val
        h=args[0];kind=self.kind(h)
        if name=='textureStore.f32':
            if kind!=4100:return super().image(k,name,args)
            _,x,y,z,*data,mask=args
            need(self.num(mask)==15 and len(data)==4)
            pos=self.vector(k+'.pos','i32',[x,y,z])
            vec=self.vector(k+'.data','float',data)
            self.call(None,'void','write_texture_3d.v4f32',[(tex(kind),val(h)),pos,vec,('i32',0),('i32',3)],'argmemonly writeonly')
            return
        _,mip,x,y,z,*offsets=args
        need(kind in (1,2,4,7,4098) and all(val(x)=='undef' for x in offsets))
        need(kind in (4,7) or val(z)=='undef')
        arg=(tex(kind),val(h))
        rw=kind==4098
        if rw:
            need(val(mip)=='undef')
            self.call(None,'void','fence_texture_2d',[arg],'convergent')
        if kind==1:
            need(val(y)=='undef')
            pos=I2,self.put(k+'.pos',f'insertelement {I2} zeroinitializer, {self.arg(x)}, i32 0')
        else:pos=self.vector(k+'.pos','i32',[x,y,z] if kind==4 else [x,y])
        ps=[arg,pos]
        if kind==7:ps.append(('i32',val(z)))
        ps+=[('i32',0 if rw else val(mip)),('i32',3 if rw else 0)]
        res=self.call(k+'.read',R,'read_texture_'+KINDS_RT[kind]+'.v4f32',ps,'argmemonly readonly')
        self.put(k,f'extractvalue {R} {res}, 0')
    def gradient(self,k,coords,axis):
        # Compute the local quad differences in the same direction for both partners.
        mask=self.put(k+'.mask',f'and i16 %quad, {axis}')
        flip=self.put(k+'.flip',f'icmp ne i16 {mask}, 0')
        vec=f'<{len(coords)} x float>'
        result='undef'
        for j,v in enumerate(coords):
            base=k+f'.g{j}';val=self.val(v)
            x=self.call(base+'.other','float','quad_shuffle_xor.f32',[('float',val),('i16',axis)],'convergent')
            up=self.put(base+'.up',f'fsub float {x}, {val}')
            down=self.put(base+'.down',f'fsub float {val}, {x}')
            choice=self.put(base+'.delta',f'select i1 {flip}, float {down}, float {up}')
            result=self.put(base+'.vec',f'insertelement {vec} {result}, float {choice}, i32 {j}')
        return vec,result
    def sample(self,k,name,args):
        h,s,x,y,z,w,*tail=args
        kind=self.kind(h)
        if name=='sampleCmpLevelZero.f32' or (name=='sampleLevel.f32' and kind==7):
            return super().sample(k,name,args)
        need(self.kind(s)==14 and self.val(w)=='undef')
        ty=KINDS_RT[kind]
        ps=[(tex(kind),self.val(h)),(SAMPLER,self.val(s))]
        suffix=ty
        coords=[x,y,z] if kind in [4,5] else [x,y]
        if kind==1:
            need(self.val(y)==self.val(z)=='undef')
            pos=F2,self.put(k+'.pos',f'insertelement {F2} <float undef, float 0.5>, {self.arg(x)}, i32 0')
        else:
            need(kind in (2,4,5) and (kind!=2 or self.val(z)=='undef'))
            pos=self.vector(k+'.pos','float',coords)
        ps.append(pos)
        off=(f'<{len(coords)} x i32>','zeroinitializer')
        prefix='sample_texture_'
        if name=='textureGather.f32':
            need(kind==2 and list(map(self.num,tail))==[0,0,0])
            prefix='gather_texture_'
            ps.extend([('i1','true'),off,('i32',0),('i32',0)])
        else:
            u,v,t,last=tail
            need([self.val(i) for i in tail[:3]]==['0']*{1:1,2:2,4:3,5:0}[kind]+['undef']*{1:2,2:1,4:0,5:3}[kind])
            if name=='sample.f32':
                need(kind in (2,4) and self.val(last)=='undef')
                suffix+='_grad'
                ps.extend([self.gradient(k+'.dx',coords,1),self.gradient(k+'.dy',coords,2)])
                meta=self.metadata(k,h)
                clamp=self.put(k+'.mip',f'bitcast i32 {meta} to float')
                ps.extend([('float',clamp),('i1','true'),off,('i32',0)])
            else:
                need(name=='sampleLevel.f32')
                if kind!=5:ps.extend([('i1','true'),off])
                ps.extend([('i1','true'),('float',self.val(last)),('float','0.0'),('i32',0)])
        value=self.call(k+'.tex',R,prefix+suffix+'.v4f32',ps,'argmemonly readonly convergent')
        self.put(k,f'extractvalue {R} {value}, 0')

def generate(stem,clean=True,implementation=RT,suffix=None):
    text=(a/(stem+'.ssa')).read_text()
    backend=implementation(text,(a/(stem+'.layout')).read_text())
    ll=backend.render()
    need('dx.op' not in ll)
    name=stem+(suffix or ('-rt' if clean else '-raw'))
    (a/(name+'.ll')).write_text(ll)
    with llvm.create_context() as ctx:
        with llvm.parse_assembly(ll,context=ctx) as mod:
            mod.verify()
            if clean:
                pm=llvm.create_module_pass_manager()
                pm.add_instruction_combining_pass()
                pm.add_cfg_simplification_pass()
                pm.add_gvn_pass()
                pm.add_dead_code_elimination_pass()
                pm.run(mod)
                mod.verify()
            result=str(mod)
            blob=library(mod.as_bitcode(),b'main')
    (a/(name+'-final.ll')).write_text(result)
    (a/(name+'.metallib')).write_bytes(blob)
    print(stem,name,len(blob),hashlib.sha256(blob).hexdigest()[:12],flush=True)
if __name__=='__main__':
    for h in sys.argv[1:]:generate(h)
