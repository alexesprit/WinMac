"""Fixture-only view-sign experiments. Require equality of tag and both descriptor indices."""
from corpus_make import root,local,record,rows,write,sha,sys,sp,Path
from collections import Counter
import re,json
dest=root/'air/artifacts/views'
log=root/'air/raw/views'
for path in [dest,log]:path.mkdir(exist_ok=True)
var=r'%[-.$\w]+'
class Unknown(Exception):pass
def require(test,why):
    if not test:raise Unknown(why)
def match(s,p):
    z=re.fullmatch(p.replace('@V','('+var+')'),s)
    if z is None:raise Unknown(s.split(' ',1)[0]+' vs '+p[:36])
    return z.groups()
img='%struct._texture_buffer_1d_t addrspace(1)*'
def pointer(x):
    return re.escape(x)
class Proof:
    def __init__(self,t):
        self.text=t
        sig,=re.findall(r'^define void @main\((.*)\) [^\n]*\{$',t,re.M)
        self.args=sig.split(', ')
        self.slots={int(slot):self.args[int(idx)].split()[-1] for idx,slot in re.findall(
            r'^!\d+ = !\{i32 (\d+), !"air.indirect_buffer", !"air.location_index", i32 (\d+), i32 1, !"air.read", !"air.address_space", i32 2,',t,re.M)}
        require(2 in self.slots and 0 in self.slots,'missing root arguments')
        self.body=t[t.index('\ndefine void @main('):].split('\n}\n',1)[0]
        self.defs={};self.calls={};self.branch=[]
        blk=None
        for line in self.body.splitlines():
            if not line.startswith('  '):
                if ':' in line:blk='%'+line.split(':')[0]
                continue
            if line.startswith('  %'):
                k,_,ins=line[2:].partition(' = ')
                self.defs[k]=ins
            if '@air.' in line and '_texture_buffer_1d.' in line and 'fence_texture_buffer' not in line:
                self.calls.setdefault(blk,[]).append(line)
            if line.startswith('  br i1 '):
                m=re.match('  br i1 ('+var+'), label ('+var+'), label ('+var+')',line)
                if m:self.branch.append(m.groups())
    def op(self,k):return self.defs.get(k,'unknown')
    def req(self,k,pat):return match(self.op(k),pat)
    def check_base(self,p,slot):
        if p==self.slots[slot]:return
        name='top_level_global_ab' if slot==2 else 'res_desc_heap_ab'
        q,=self.req(p,r'bitcast %struct\.'+name+r' addrspace\(2\)\* @V to (?:i8|i32) addrspace\(2\)\*')
        require(q==self.slots[slot],'argument provenance')
    def root_offset(self,p):
        if self.op(p).startswith('bitcast i8 addrspace(2)*'):
            p,=self.req(p,r'bitcast i8 addrspace\(2\)\* @V to (?:i8 addrspace\(1\)\*|<4 x i32>|i32) addrspace\(2\)\*')
        typ,q,off=self.req(p,r'getelementptr(?: inbounds)? (i8|i32), (?:i8|i32) addrspace\(2\)\* @V, i64 (\d+)')
        self.check_base(q,2)
        return int(off)*(4 if typ=='i32' else 1)
    def root_value(self,k):
        if self.op(k).startswith('extractelement'):
            vec,lane=self.req(k,r'extractelement <4 x i32> @V, i64 ([0-3])')
            addr,=self.req(vec,r'load <4 x i32>, <4 x i32> addrspace\(2\)\* @V, align 4')
            offset=self.root_offset(addr)+4*int(lane)
        else:
            addr,=self.req(k,r'load i32, i32 addrspace\(2\)\* @V, align 4')
            offset=self.root_offset(addr)
        require(offset in (16,20),'not a heap base')
        return offset//4
    def slot(self,k):
        if self.op(k).startswith('select'):
            flag,t=self.req(k,r'select i1 @V, i32 @V, i32 2097151')
            test,=self.req(flag,r'icmp ult i32 @V, 2097151')
            require(test==t,'mismatched saturation')
        else:t,=self.req(k,r'(?:tail )?call i32 @llvm\.umin\.i32\(i32 @V, i32 2097151\)')
        src,=self.req(t,r'lshr i32 @V, 5')
        if self.op(src).startswith('add '):
            reg,val=self.req(src,r'add i32 @V, (-?\d+)')
        else:reg,val=src,'0'
        return self.root_value(reg),int(val)
    def tag(self,k):
        test,word,num=self.req(k,r'icmp (sgt|slt) i32 @V, (-?\d+)')
        require((test,num) in [('sgt','-1'),('slt','0')],'not a sign bit')
        p,=self.req(word,r'load i32, i32 addrspace\(1\)\* @V, align 4')
        typ,g=self.req(p,r'bitcast (float|i8) addrspace\(1\)\* @V to i32 addrspace\(1\)\*')
        q,z=self.req(g,r'getelementptr(?: inbounds)? '+typ+', '+typ+r' addrspace\(1\)\* @V, i64 @V')
        index,=self.req(z,'zext i32 @V to i64')
        if typ=='float':
            q,=self.req(q,r'bitcast i8 addrspace\(1\)\* @V to float addrspace\(1\)\*')
        else:index,=self.req(index,r'shl (?:nuw )?(?:nsw )?i32 @V, 2')
        at,=self.req(q,r'load i8 addrspace\(1\)\*, i8 addrspace\(1\)\* addrspace\(2\)\* @V, align 8')
        require(self.root_offset(at)==32,'not view pointer at 32')
        return test,index
    def descriptor(self,k):
        p,=self.req(k,'load '+pointer(img+', '+img+' addrspace(2)* ')+r'@V, align 8')
        g,=self.req(p,'bitcast '+pointer('i8 addrspace(2)* ')+r'@V to '+pointer(img+' addrspace(2)*'))
        t,=self.req(g,r'getelementptr(?: inbounds)? i8, i8 addrspace\(2\)\* @V, i64 8')
        base,off=self.req(t,r'getelementptr(?: inbounds)? i8, i8 addrspace\(2\)\* @V, i64 @V')
        self.check_base(base,0)
        prod,=self.req(off,r'zext i32 @V to i64')
        ix,=self.req(prod,r'mul (?:nuw )?(?:nsw )?i32 @V, 24')
        return ix
    def access(self,label):
        lines=self.calls.get(label,[])
        require(len(lines)==1,'access count')
        op,ty,p,idx,mode=match(lines[0],r'.*?call .*?@air\.(read|write)_texture_buffer_1d\.(v4f32|s\.v4i32)\('+pointer(img)+r' @V, i32 ([-.%\w]+), .*?i32 ([03])\)')
        return (op,idx,mode),ty,self.descriptor(p)
    def pairs(self):
        for k,l,r in self.branch:
            branch=(k,l,r)
            if not (l in self.calls and r in self.calls):continue
            try:
                test,ix=self.tag(k)
                if test=='slt':l,r=r,l
                a,x,i=self.access(l);b,y,j=self.access(r)
                require(x=='v4f32' and y=='s.v4i32' and a==b,'different typed access')
                where=self.slot(ix)
                require(where==self.slot(i)==self.slot(j),'view mismatch')
                yield branch,test,a,where,'ok'
            except Unknown as e:yield branch,None,None,None,str(e)
def evaluate(where,roots):
    param,bias=where
    raw=roots[param]*32+bias
    require(0<=raw<1<<32,'fixture overflow')
    return min(raw>>5,2097151)
if __name__=='__main__':
    for f in sys.argv[1:]:
        p=Proof(Path(f).read_text());q=list(p.pairs())
        print(f,len(q),Counter(i[4] for i in q),Counter(i[3] for i in q),flush=True)
