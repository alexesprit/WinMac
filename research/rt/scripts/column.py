"""Controlled AIR intervention on the final volume loop in two local Gather builds.
Use only with independent, write-only output columns and the referenced fixtures.
"""
from gather_flow import *
from whole_device import lib
sys.path.insert(0,str(root/'air/scripts'))
from passes import optimize
def name(h,route,kind):
    return out/(h+'-'+route+'-'+kind+'.metallib')
def source(h,route):
    assert h in (g,other) and route in ('msc','direct')
    src=file(h,'-typed.original.ll') if route=='msc' else direct/(h+'-rt-final.ll')
    return src.read_text()
def one(string,exp):
    matches=re.findall(exp,string,re.M);assert len(matches)==1,(exp,matches)
    return matches[0]
def swap(s,mapping):
    return re.sub(r'%[\w.]+',lambda m:mapping.get(m[0],m[0]),s)
class Column:
    def __init__(self,s):
        self.s=s
        loc=list(re.finditer(r'^([\w.]+):',s,re.M))
        ls=[x[1] for x in loc]
        blocks=[s[m.start():n.start()] for m,n in zip(loc,loc[1:])]
        hits=[i for i,b in enumerate(blocks) if b.count('call void @air.write_texture_3d')==2]
        assert len(hits)==2
        i=hits[-1]
        self.from0,self.from1,self.setup,self.start,self.back,ret,self.stop=['%'+x for x in ls[i-3:i+4]]
        assert ret=='%common.ret'
        get=lambda n:blocks[i+n]
        loop=get(0)
        assert len(re.findall(' = phi ',loop))==2
        assert all(self.stop in get(j).strip().splitlines()[-1] for j in (-3,-2,0))
        assert ' = phi ' not in get(3)
        assert get(-1).strip().endswith('br label '+self.start)
        self.z,self.initial=one(loop,r'^  (%\w+) = phi i32 \[ (%\w+), '+self.setup)
        self.limit=one(loop,r'icmp sgt i32 '+self.z+r', (%\w+)')
        incr=one(loop,r'  (%\w+) = add i32 '+self.z+', 1')
        assert 'icmp eq i32 '+incr+', 68' in loop and ', 16384' in get(1)
        assert 'i32 '+self.initial+', 68' in get(-2)
        self.loop=loop;self.setupbody=get(-1)
        self.entry=get(-3)+get(-2)+get(-1)+loop
        rows=loop.splitlines(keepends=True)
        self.core=''.join(rows[3:next(k for k,line in enumerate(rows) if line.startswith('  '+incr+' = '))])
        self.local=re.findall(r'^  (%[\w.]+) = ',self.core,re.M)
        assert self.core.count(' call ')==2 and ' = phi' not in self.core
        # Collect original external coordinates, color and threshold by type.
        self.args={self.limit:'i32'}
        for val in re.finditer(r' = insertelement <[34] x \w+> (?:undef|%[\w.]+), (i32|float) (%[\w.]+), i64 ([0123])',self.core):
            if val[2] in self.local or val[2]==self.z:continue
            self.args[val[2]]=val[1]
        assert Counter(self.args.values())=={'i32':6,'float':3},self.args
        self.tex=re.findall(r'call void @air.write_texture_3d.v4f32\(%struct._texture_3d_t addrspace\(1\)\* (%[\w.]+)',self.core)
        assert len(set(self.tex))==2
        assert set(re.findall(r'%[\w.]+',self.core))==set(self.args)|set(self.local)|set(self.tex)|{'%struct._texture_3d_t',self.z}
        self.end=get(-3)+get(-2)+get(-1)
    def gen(self,prefix,z,values=None):
        d={v:'%col.'+prefix+'.'+str(j) for j,v in enumerate(self.local)}
        d[self.z]=z;d.update(values or {})
        return swap(self.core,d)
    def simple(self,n):
        assert n in (1,2,4)
        code=self.setupbody.replace('  br label '+self.start,f'''  %col.zero = icmp eq i32 {self.initial}, 0
  br i1 %col.zero, label %col.unroll, label {self.start}

col.unroll:
  %col.w = phi i32 [ 0, {self.setup} ], [ %col.next, %col.unroll ]
@@  %col.next = add i32 %col.w, {n}
  %col.done = icmp eq i32 %col.next, 68
  br i1 %col.done, label {self.stop}, label %col.unroll''')
        template=''
        for i in range(n):
            template+=f'  %col.z{i} = add i32 %col.w, {i}\n'+self.gen('z'+str(i),'%col.z'+str(i))
        return self.s.replace(self.setupbody,code.replace('@@',template))
def build(h,route,kind,mode):
    sub=Column(source(h,route))
    if kind in ('switch','squad'):
        from column_toggle import toggle
        from column_share import share
        text=toggle(sub.s if kind=='switch' else share(sub,'team',route),route)
    elif kind in ('noop-axis','team-axis'):
        from column_axes import rotate
        from column_share import share
        text=rotate(sub.s if kind=='noop-axis' else share(sub,'team',route))
    elif kind=='noop':text=sub.s
    elif kind.startswith('u'):text=sub.simple(int(kind[1:]))
    else:
        from column_share import share
        text=share(sub,kind,route)
    p=name(h,route,kind);plain=p.with_suffix('.ll')
    if mode=='audit':
        assert plain.read_text()==text
        assert p.with_suffix('.sha').read_text()==sha(plain)+' '+sha(p)+'\n'
        return
    body=lib(h,route).read_bytes()
    if route=='direct':
        from container_air import pack
        bits=sp.check_output(['metal-as','-','-o','-'],input=text.encode())
        if bits[:4]==bytes.fromhex('dec0170b'):bits=bits[20:20+struct.unpack_from('<I',bits,12)[0]]
        b,actual=pack(body,bits),text
    else:b,actual=optimize(body,'verify',text)
    if p.exists():assert b==p.read_bytes() and plain.read_text()==text
    else:
        plain.write_text(text)
        p.with_suffix('.checked.ll').write_text(actual)
        p.write_bytes(b)
        p.with_suffix('.sha').write_text(sha(plain)+' '+sha(p)+'\n')
    print(h[:4],route,kind,len(b),actual.count('call void @air.write_texture_3d'),flush=True)
if __name__=='__main__':
    for h in [g,other]:
        for route in ['msc','direct']:
            for kind in sys.argv[2:]:build(h,route,kind,sys.argv[1])
