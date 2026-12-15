"""AIR prototype for the two prequalified graphs. Preserve execution order on
overflow by marking the in-place suffix. Requires a unique owner for each
column, no intermediate readers, disjoint volumes and scratch, and valid XY.
"""
from depth_tail import *
stride=3712
def emit(prefix,route,n,pixel,rgb,lo,hi,cut,orig,stop):
    x,y=pixel
    heap='i8 addrspace(2)* %heap' if route=='direct' else '%struct.res_desc_heap_ab addrspace(2)* %6'
    # All invocations on one column are by the same lane. The first late
    # fallback sets bit 31 and disallows any further appending by that lane.
    lead=f'''@P@.enter:
  %P.raw = bitcast {heap} to i8 addrspace(2)*
  %P.slot = getelementptr i8, i8 addrspace(2)* %P.raw, i64 {319*24}
  %P.tab = bitcast i8 addrspace(2)* %P.slot to <4 x i32> addrspace(1)* addrspace(2)*
  %P.base = load <4 x i32> addrspace(1)*, <4 x i32> addrspace(1)* addrspace(2)* %P.tab, align 8
  %P.y = mul i32 {y}, 86
  %P.i = add i32 %P.y, {x}
  %P.head = getelementptr <4 x i32>, <4 x i32> addrspace(1)* %P.base, i32 %P.i
  %P.count = bitcast <4 x i32> addrspace(1)* %P.head to i32 addrspace(1)*
  %P.n = load i32, i32 addrspace(1)* %P.count, align 16
  %P.capacity = icmp ult i32 %P.n, {n}
  %P.lo = icmp ult i32 {lo}, 68
  %P.hi = icmp ule i32 {hi}, 68
  %P.range = and i1 %P.lo, %P.hi
  %P.valid = and i1 %P.range, %P.capacity
  br i1 %P.valid, label %P.save, label %P.legacy

@P@.save:
  %P.offset = mul i32 %P.n, {2*stride}
  %P.pos = add i32 %P.offset, %P.i
  %P.end = shl i32 {hi}, 16
  %P.packed = or i32 %P.end, {lo}
'''
    vals=[]
    for j,(ty,v) in enumerate(rgb):
        if ty=='float':
            lead+=f'  %P.bits{j} = bitcast float {v} to i32\n'
            v=f'%P.bits{j}'
        vals.append(v)
    assert len(vals)==6
    for j,fields in enumerate((vals[:3]+['%P.packed'],vals[3:]+[cut])):
        tmp='undef'
        for i,val in enumerate(fields):
            target=f'%P.v{j}_{i}'
            lead+=f'  {target} = insertelement <4 x i32> {tmp}, i32 {val}, i64 {i}\n'
            tmp=target
        lead+=f'''  %P.off{j} = add i32 %P.pos, {(1+j)*stride}
  %P.addr{j} = getelementptr <4 x i32>, <4 x i32> addrspace(1)* %P.base, i32 %P.off{j}
  store <4 x i32> {tmp}, <4 x i32> addrspace(1)* %P.addr{j}, align 16
'''
    lead+=f'''  %P.next = add i32 %P.n, 1
  store i32 %P.next, i32 addrspace(1)* %P.count, align 16
  br label {stop}

@P@.legacy:
  %P.blocked = or i32 %P.n, -2147483648
  store i32 %P.blocked, i32 addrspace(1)* %P.count, align 16
  br label {orig}

'''
    return lead.replace('@P@',prefix).replace('%P.','%'+prefix+'.')
def mark(prefix,z):
    return f'''  %P.real = icmp ult i32 {z}, 68
  %P.local = select i1 %P.real, i32 {z}, i32 0
  %P.word = lshr i32 %P.local, 5
  %P.index = add i32 %P.word, 1
  %P.maskptr = getelementptr i32, i32 addrspace(1)* %P.count, i32 %P.index
  %P.mask = load i32, i32 addrspace(1)* %P.maskptr, align 4
  %P.one = zext i1 %P.real to i32
  %P.shift = and i32 %P.local, 31
  %P.bit = shl i32 %P.one, %P.shift
  %P.update = or i32 %P.bit, %P.mask
  store i32 %P.update, i32 addrspace(1)* %P.maskptr, align 4
'''.replace('%P.','%'+prefix+'.')
def original(c,early):
    s=c.s
    labels=list(re.finditer(r'^([\w.]+):',s,re.M))
    blocks=[s[m.start():n.start()] for m,n in zip(labels,labels[1:])]
    hit=[i for i,b in enumerate(blocks) if b.count('call void @air.write_texture_3d')==2]
    assert len(hit)==2
    i=hit[0 if early else 1]
    body=blocks[i]
    prev='%'+labels[i-1][1];current='%'+labels[i][1]
    entry=blocks[i-1]
    origbranch=entry.rstrip().splitlines()[-1]
    assert 'label '+current in origbranch and '16384' in blocks[i+1]
    x,y=list(c.args)[1:3]
    if early:
        end='%'+labels[i+2][1]
        assert origbranch.endswith('label '+current+', label '+end) and ' = phi ' not in blocks[i+2]
        cond=one(origbranch,r'br i1 (%\w+)')
        lo,hi=one(entry,r'^  '+cond+r' = icmp slt i32 (%\w+), (%\w+)')
        z=one(body,r'^  (%\w+) = phi i32 .*?\[ '+lo+', '+prev+r' \]')
        assert re.search(r' = icmp eq i32 %\w+, '+hi,body)
        cut='2147483647'
        vals=re.findall(r' = insertelement <4 x float> .*?, float (%[\w.]+), i64 [012]$',body,re.M)
        assert len(vals)==6
        rgb=[('float',v) for v in vals]
        assert 'float 0.000000e+00>' in body and 'float 1.000000e+00>' in body
        assert all(f'i32 {v}, i64 {j}' in body for j,v in enumerate((x,y,z)))
        assert all(v in body for v in c.tex)
    else:
        lo,hi,z,cut,end=c.initial,'68',c.z,c.limit,c.stop
        rgb=[(ty,x) for x,ty in list(c.args.items())[3:]]
        assert current==c.start and prev==c.setup and body==c.loop
    return entry,origbranch,body,prev,current,end,(x,y),rgb,lo,hi,z,cut
def rewrite(c,route,n):
    assert 1<=n<=8
    s=c.s
    for early in [True,False]:
        entry,branch,body,prev,current,end,xy,rgb,lo,hi,z,cut=original(c,early)
        prefix='before' if early else 'after'
        replacement=emit(prefix,route,n,xy,rgb,lo,hi,cut,current,end)
        gate=entry.replace(branch,branch.replace('label '+current,'label %'+prefix+'.enter'))
        loop=swap(body,{prev:'%'+prefix+'.legacy'})
        start=one(loop,r'^  %\w+ = add i32 '+z+', 1$')
        loop=loop.replace(start,mark(prefix,z)+start)
        assert s.count(entry+body)==1
        s=s.replace(entry+body,gate+replacement+loop)
    return s
if __name__=='__main__':
    for h in (g,other):
        for r in ('msc','direct'):
            c=Column(source(h,r))
            text=rewrite(c,r,6)
            print(h[:4],r,len(text)-len(c.s))
