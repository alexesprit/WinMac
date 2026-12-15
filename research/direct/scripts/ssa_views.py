"""Factorial laboratory controls for direct AIR. Explicit external binding assumptions.
Only for the two guarded matrix runners. Never infer texture format from a DX type.
"""
from ssa import *
from ssa_runs import shapes,diag,inputs,long
import sys
class View(Backend):
    def __init__(self,text,abi,features,channels):
        super().__init__(text,abi)
        self.flags=features
        self.channels=channels
        self.indices=set()
        for k,(ty,op,*fields) in self.defs.items():
            if ty=='dx.types.Handle' and fields[0]=='dx.op.annotateHandle' and self.kind(k) in [10,4106]:
                base=self.defs[fields[2]]
                need(base[2]=='dx.op.createHandleFromHeap','typed heap')
                self.indices.add(base[4])
        need(len(self.indices)==3 and channels in (1,4),'fixture views')
    def is_tag(self,k):
        row=self.defs[k]
        if row[:3]!=['i32','cast','Bitcast']:return False
        ext=self.defs[row[3]]
        if ext[:2]!=['float','extract'] or ext[3]!='0':return False
        load=self.defs[ext[2]]
        if load[1:3]!=['call','dx.op.rawBufferLoad.f32']:return False
        handle=self.defs[load[4]]
        if handle[2]!='dx.op.annotateHandle':return False
        origin=self.defs[handle[4]]
        if origin[2]!='dx.op.createHandleFromBinding' or self.record(origin[4],'ResBind')!=(255,255,1,0):return False
        scale=self.defs[load[5]]
        return (scale[:3]==['i32','bin','Mul'] and scale[3] in self.indices and self.num(scale[4])==4
            and self.num(load[7])==1 and self.num(load[8])==4)
    def op(self,k,ty,op,*a):
        if 't' in self.flags and op=='bin' and a[0]=='And' and self.is_tag(a[1]):
            need(self.num(a[2]) in (-2147483648,1073741824),'mask')
            self.count['fold-tag']+=1
            self.put(k,'add i32 0, 0')
        else:super().op(k,ty,op,*a)
    def legacy(self,k,v):
        if 'h' not in self.flags:return super().legacy(k,v)
        # Only channels of a widened FP16 view. Still narrow, never return raw bits.
        ext=self.defs[v[1:]]
        need(ext[:2]==['float','extract'] and int(ext[3])<self.channels,'channel')
        need(self.defs[ext[2]][2]=='dx.op.bufferLoad.f32','texel')
        self.count['grid']+=1
        h=self.put(k+'.h',f'fptrunc float {v} to half')
        i=self.put(k+'.i',f'bitcast half {h} to i16')
        self.put(k,f'zext i16 {i} to i32')
    def annotate(self,k,obj,prop):
        super().annotate(k,obj,prop)
        if 'p' not in self.flags or self.kind(k)!=10:return
        p=self.put(k+'.record',f'getelementptr i8, {H} %heap, i32 %{k}.step')
        self.descriptor(k+'.buffer',P,p)
        meta=self.put(k+'.meta',f'getelementptr i8, {H} {p}, i32 16')
        self.descriptor(k+'.length','i64',meta)
        n=self.put(k+'.size',f'trunc i64 %{k}.length to i32')
        self.put(k+'.width',f'lshr i32 {n}, {1 if self.channels==1 else 3}')
    def texel(self,k,handle,index):
        # Dedicated valid nonempty SRV allocation, no aliases, byte length < 2^32.
        self.count['bounded-pointer']+=1
        put=self.put
        ty='half' if self.channels==1 else '<4 x half>'
        ok=put(k+'.ok',f'icmp ult i32 {index}, %{handle}.width')
        idx=put(k+'.valid',f'select i1 {ok}, i32 {index}, i32 0')
        ptr=put(k+'.ptr',f'bitcast {P} %{handle}.buffer to {ty} addrspace(1)*')
        addr=put(k+'.at',f'getelementptr {ty}, {ty} addrspace(1)* {ptr}, i32 {idx}')
        raw=put(k+'.raw',f'load {ty}, {ty} addrspace(1)* {addr}, align {2*self.channels}')
        sel=put(k+'.half',f'select i1 {ok}, {ty} {raw}, {ty} zeroinitializer')
        if self.channels==1:
            x=self.call(k+'.x','float','convert.f.f32.f.f16',[('half',sel)],'readnone')
            put(k,f'insertelement {V} undef, float {x}, i32 0')
        else:put(k,f'fpext {ty} {sel} to {V}')
    def texture(self,k,load,args):
        handle,offset,extra,*tail=args
        if load and 'p' in self.flags and self.kind(handle)==10:
            need(self.val(extra)=='undef')
            return self.texel(k,handle,self.val(offset))
        if not load and self.channels==1 and 'r' in self.flags:
            self.count['scalar-write']+=1
            args=[handle,offset,extra,*([tail[0]]*4),tail[-1]]
        if load and 'f' in self.flags and self.kind(handle)==4106:
            # Ablation only for this replay's one-writer, one-reader product.
            i=len(self.code)
            super().texture(k,load,args)
            need('call void @air.fence_texture_buffer' in self.code[i])
            self.count['removed-product']+=1
            self.code.pop(i)
        else:super().texture(k,load,args)
    def render(self):
        if 'p' in self.flags:
            for key,row in self.defs.items():
                if row[:2]==['float','extract'] and self.defs[row[2]][2]=='dx.op.bufferLoad.f32':
                    need(int(row[3])<self.channels,'missing component')
        return super().render()
def make():
    for h in range(3):
        for features in ['t','h','th','thr','thrp','thrf','thrpf']:
            build=lambda text,abi:View(text,abi,features,1 if h==1 else 4)
            save(f'h{h}-both','inline',work/f'h{h}-view{features}',backend=build,clean=True)
if __name__=='__main__':
    series='current srcsrv ssaBRC viewt viewh viewth viewthr viewthrp viewthrf viewthrpf msl texture'
    for cmd in sys.argv[1:]:
        if cmd=='make':make()
        elif cmd in ('viewDiag','viewRev'):
            rev=cmd=='viewRev'
            cases=diag()+[(1,115,32,3,0),(2,115,32,32,0)]
            shapes(cmd,series,cases[::-1] if rev else cases,trials=11,reps=40,split=True,reverse=rev,modes=(0,1,5),chains=(1,3))
        elif cmd=='viewFull':
            shapes(cmd,'current srcsrv ssaBRC viewthr viewthrp viewthrf viewthrpf msl texture',sorted(inputs()),trials=7,split=True)
        elif cmd=='viewLong':
            long(cmd,'shapes/h0-ssaBRC','shapes/h0-viewthrp')
            long('viewStress','scope-off','shapes/h0-viewthrp',True)
        else:raise ValueError(cmd)
