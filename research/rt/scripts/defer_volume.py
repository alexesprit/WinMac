"""Guarded two-stage intervention for two checked fixture graphs. Host must
qualify outputs and allocate unique records before selecting this library.
"""
from store_records import *
tmp=buf.parent/'defer';result=evidence.parent/'defer'
for d in tmp,result:d.mkdir(exist_ok=True)
def remap(c,route,kind):
    assert kind in ('emit','half','first')
    assert list(c.args.values())==['i32']*6+['float']*3
    cut,x,y,*rgb=c.args
    assert cut==c.limit
    # Current observations admit only separate write-only textures, the
    # same coordinate twice, zero first depth and a nonnegative cutoff.
    assert c.core.count(f', i32 {x}, i64 0')==c.core.count(f', i32 {y}, i64 1')==c.core.count(f', i32 {c.z}, i64 2')
    assert 'i32 0, i32 1065353216' in c.core
    assert [v for v in re.findall(r', i32 (%[\w.]+), i64 [012]',c.core) if v not in (x,y,c.z)]==rgb[:3]
    assert re.findall(r', float (%[\w.]+), i64 [012]',c.core)==rgb[3:]
    assert 'float 0.000000e+00, i64 3' in c.core
    heap='i8 addrspace(2)* %heap' if route=='direct' else '%struct.res_desc_heap_ab addrspace(2)* %6'
    limit={'emit':86,'first':1,'half':86}[kind]
    pos=f'''  %emit.zero = icmp eq i32 {c.initial}, 0
  %emit.x = icmp ult i32 {x}, {limit}
  %emit.y = icmp ult i32 {y}, 43
  %emit.cut = icmp sge i32 {cut}, 0
  %emit.xy = and i1 %emit.x, %emit.y
  %emit.zc = and i1 %emit.zero, %emit.cut
  %emit.fit = and i1 %emit.xy, %emit.zc
'''
    allow='%emit.fit'
    if kind=='half':
        pos+=f'''  %emit.bit = and i32 {x}, 1
  %emit.even = icmp eq i32 %emit.bit, 0
  %emit.take = and i1 %emit.even, %emit.fit
'''
        allow='%emit.take'
    pos+=f'''  br i1 {allow}, label %emit.send, label {c.start}

emit.send:
  %emit.heap = bitcast {heap} to i8 addrspace(2)*
  %emit.slot = getelementptr i8, i8 addrspace(2)* %emit.heap, i64 {319*24}
  %emit.ptr = bitcast i8 addrspace(2)* %emit.slot to <4 x i32> addrspace(1)* addrspace(2)*
  %emit.base = load <4 x i32> addrspace(1)*, <4 x i32> addrspace(1)* addrspace(2)* %emit.ptr, align 8
  %emit.row = mul i32 {y}, 86
  %emit.index = add i32 %emit.row, {x}
  %emit.offset = mul i32 %emit.index, 3
'''
    for j,v in enumerate(rgb[3:]):pos+=f'  %emit.b{j} = bitcast float {v} to i32\n'
    for i,values in enumerate([[x,y,cut,'1'],rgb[:3]+['0'],['%emit.b0','%emit.b1','%emit.b2','0']]):
        v='undef'
        for j,t in enumerate(values):
            n=f'%emit.v{i}_{j}'
            pos+=f'  {n} = insertelement <4 x i32> {v}, i32 {t}, i64 {j}\n'
            v=n
        pos+=f'''  %emit.addr{i} = add i32 %emit.offset, {i}
  %emit.dst{i} = getelementptr <4 x i32>, <4 x i32> addrspace(1)* %emit.base, i32 %emit.addr{i}
  store <4 x i32> {v}, <4 x i32> addrspace(1)* %emit.dst{i}, align 16
'''
    pos+=f'  br label {c.stop}'
    node=c.setupbody.replace('  br label '+c.start,pos)
    assert node!=c.setupbody
    return c.s.replace(c.setupbody,node)
def path(h,route,kind):return tmp/f'{h}-{route}-{kind}.metallib'
def create(h,route,kind,phase):
    sub=Column(source(h,route))
    text=remap(sub,route,kind)
    dest=path(h,route,kind)
    if phase=='build':
        orig=lib(h,route).read_bytes()
        if route=='direct':
            from container_air import pack
            bits=sp.check_output(['metal-as','-','-o','-'],input=text.encode())
            if bits[:4]==bytes.fromhex('dec0170b'):bits=bits[20:20+struct.unpack_from('<I',bits,12)[0]]
            data=pack(orig,bits)
        else:data=optimize(orig,'verify',text)[0]
        if dest.is_file():assert data==dest.read_bytes()
        else:
            dest.write_bytes(data);dest.with_suffix('.ll').write_text(text)
            dest.with_suffix('.sha').write_text(sha(dest)+' '+sha(dest.with_suffix('.ll'))+'\n')
    assert text==dest.with_suffix('.ll').read_text()
    assert dest.with_suffix('.sha').read_text()==sha(dest)+' '+sha(dest.with_suffix('.ll'))+'\n'
    return sha(dest)
if __name__=='__main__':
    for h in (g,other):
        for route in ('msc','direct'):
            for kind in ('emit','half','first'):print(h[:4],route,kind,create(h,route,kind,sys.argv[1])[:12])
