"""Disentangle sampler placement from the PR71 light-list edits on a fixed graph."""
from light_air import *
class Samplers(Light):
    top=False
    eager=True
    def __init__(self,text):
        super().__init__(text)
        self.alias={}
        if self.top:self.entry=self.entry.replace(') {',f', {H} %samplers) {{')
    def val(self,k):
        if k in self.alias:return '%static'+str(self.alias[k])
        return super().val(k)
    def fetch(self,k,index):
        p=self.put(k+'.slot',f'getelementptr i8, {H} %samplers, i32 {index*24}')
        self.descriptor(k,SAMPLER,p)
    def annotate(self,k,obj,prop):
        kind,bits=self.record(prop,'ResourceProperties')
        if kind not in (14,32782):return super().annotate(k,obj,prop)
        ty,op,fn,_,*args=self.defs[obj]
        index=self.num(args[1])
        need(fn=='dx.op.createHandleFromBinding' and index in range(4)
            and self.record(args[0],'ResBind')==(index,index,0,3) and bits==0,'sampler contract')
        if self.eager:self.alias[k]=index
        else:self.fetch(k,index)
    def render(self):
        if not self.top:
            self.put('base40',f'getelementptr i8, {H} %root, i32 40')
            self.descriptor('samplers',H,'%base40')
        if self.eager:
            for i in range(4):self.fetch('static'+str(i),i)
        first=self.code
        self.code=[]
        text=super().render()
        if self.eager:need(set(self.alias.values())=={0,1,2,3},'all slots in ABI')
        text=text.replace('b0:\n','b0:\n'+'\n'.join(first)+'\n')
        if self.top:
            text=text.replace('i32, i32)* @main',f'i32, i32, {H})* @main')
            text=text.replace('!8, !10}', '!8, !10, !11}')
            text+='!11 = !{i32 5, !"air.indirect_buffer", !"air.location_index", i32 1, i32 1, !"air.read", !"air.address_space", i32 2, !"air.struct_type_info", !3, !"air.arg_type_name", !"SamplerTable", !"air.arg_name", !"samplers"}\n'
        return text
class Top(Samplers):top=True
class Late(Samplers):eager=False
class TopLate(Top):eager=False
if __name__=='__main__':
    for tag,cls in [('eager',Samplers),('top',Top),('late',Late),('table',TopLate)]:
        compile_air('light-hair-2','-'+tag,True,cls)
