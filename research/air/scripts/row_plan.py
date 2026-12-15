"""8c99 in-fixture tests only. Slot 65 is valid, read-only and stable in the host."""
from row_case import *
def renumber(s):
    # Preserve unnamed blocks. A named entry can independently alter the archive.
    entry,=re.findall(r'^define void @main\([^\n]+',s,re.M)
    assert re.findall(r'%(\d+)\b',entry)==list(map(str,range(9)))
    ids={str(i):str(i) for i in range(10)}
    for var,block in re.findall(r'^(?:  %(\d+) = |(\d+):)',s,re.M):
        key=var or block
        assert key not in ids
        ids[key]=str(len(ids))
    s=re.sub(r'%(\d+)\b',lambda m:'%'+ids[m[1]],s)
    return re.sub(r'^(\d+):',lambda m:ids[m[1]]+':',s,flags=re.M)
def site(g,b,base):
    v=g.lines[b]
    assert len(v)==10
    head,=g.pred[b]
    out,=names.findall(g.s[v[-1]])
    assert g.pred[out]=={b,head}
    pred,a,c=names.findall(g.s[g.lines[head][-1]])
    assert (a,c)==(b,out)
    sel,gate,br=g.lines[out]
    cond,latch,exit=names.findall(g.s[br])
    assert cond==gate and g.pred[exit]=={out} and g.pred[latch]=={out}
    assert g.s[sel]==f'phi i32 [ {v[8]}, {b} ], [ 0, {head} ]'
    assert g.s[gate]==f'icmp eq i32 {sel}, -1'
    assert g.s[v[1]]==f'bitcast i8 addrspace(1)* {v[0]} to i32 addrspace(1)*'
    assert g.s[v[2]]==f'load i32, i32 addrspace(1)* {v[1]}, align 4'
    assert g.s[v[3]]==f'add i32 {v[2]}, -1'
    idx=names.findall(g.s[v[4]])[-1]
    assert g.s[v[4]]==f'icmp ugt i32 {v[3]}, {idx}'
    assert g.s[v[6]].replace(v[5],names.findall(g.s[pred])[0])==g.s[pred]
    assert g.s[v[5]]==g.s[names.findall(g.s[pred])[0]]
    assert g.s[v[7]]==f'and i1 {v[4]}, {v[6]}'
    assert g.s[v[8]]==f'sext i1 {v[7]} to i32'
    pre,=g.pred[head]-{latch}
    assert g.s[g.lines[pre][-1]]=='br label '+head
    l=g.lines[latch]
    assert g.s[l[0]]==f'add i32 {idx}, 1' and g.s[l[1]]==f'shl i32 {l[0]}, 4'
    cap,h,_=names.findall(g.s[l[-1]])
    assert h==head
    nxt,=names.findall(g.s[cap])
    count,=names.findall(g.s[nxt])
    assert g.s[cap]==f'icmp ult i32 {nxt}, 16384' and g.s[nxt]==f'add i32 {count}, 1'
    for k,t in [(count,nxt),(idx,l[0])]:
        assert g.s[k]==f'phi i32 [ 0, {pre} ], [ {t}, {latch} ]'
    # The 16,384 trip cap keeps all these byte offsets below 2^32.
    # These four words execute together, without speculating any additional bytes.
    assert g.s[l[3]]==f'add i32 {l[1]}, 1680'
    ix=4;loads=[]
    for i in range(4):
        offset=l[2] if not i else l[ix]
        if i:ix+=1
        assert g.s[offset]==f'add i32 {l[1]}, {1588+4*i}'
        cast,shr,ext,ptr=l[ix:ix+4]
        assert g.s[cast]==f'bitcast i8 addrspace(1)* {base} to float addrspace(1)*'
        assert g.s[shr]==f'lshr exact i32 {offset}, 2'
        assert g.s[ext]==f'zext i32 {shr} to i64'
        assert g.s[ptr]==f'getelementptr float, float addrspace(1)* {cast}, i64 {ext}'
        if not i:first_ptr=ptr
        ix+=4
        ty='float'
        if g.s[l[ix]]==f'bitcast float addrspace(1)* {ptr} to i32 addrspace(1)*':
            ty='i32';ptr=l[ix];ix+=1
        ld=l[ix]
        assert g.s[ld]==f'load {ty}, {ty} addrspace(1)* {ptr}, align 4'
        loads.append((ld,ty));ix+=1
    return dict(b=b,v=v,head=head,pre=pre,pred=pred,sel=sel,gate=gate,br=br,out=out,latch=latch,
                loads=loads,l=l,start=first_ptr,end=ix)
class Plan:
    def __init__(self,s):
        self.text=strip(s)
        g=self.g=Graph(self.text,True)
        self.src=self.text.splitlines()
        self.offset={}
        for i,line in enumerate(self.src):
            m=defn.match(line);k=block_label.match(line)
            if k:self.offset['%'+k[2]]=i
            if m:self.offset[m[1]]=i
            if line.startswith('  ') and not m:self.offset['#'+str(i)]=i
        base='%res_heap.34.unpack'
        assert re.search('^  '+re.escape(base)+r' = load i8 addrspace\(1\)\*',s,re.M)
        seek=f'getelementptr i8, i8 addrspace(1)* {base}, i64 1840'
        self.plans=[site(g,g.block[x],base) for x,t in g.s.items() if t==seek and g.lines[g.block[x]][0]==x]
        assert len(self.plans)==5
        assert renumber(self.text)==self.text
    def __call__(self,key):
        assert key in ['control','hoist','flat','wide','joint']
        src=self.src.copy();g=self.g;offset=self.offset;rename={}
        for arg in self.plans:
            b,v,head,pre,pred,sel,gate,br,out,latch,loads,l,start,end=arg.values()
            if key in ('hoist','flat','joint'):
                limit=offset[g.lines[pre][-1]]
                # Move the load and wrapping minus-one to the sole incoming edge.
                # This proof depends on the fixture's valid, stable, separate inputs.
                lo=offset[v[0]];hi=offset[v[4]]
                src[limit]='\n'.join(src[lo:hi]+[src[limit]])
                for i in range(lo,hi):src[i]=''
            if key in ('flat','joint'):
                # If pred is false, bypass the read condition. It has no other side effects.
                # On the true edge sext(pred & test) == -1 exactly when test holds.
                index=offset[g.lines[head][-1]]
                t=src[offset[v[4]]]
                branch=src[offset[br]]
                for i in range(index,offset[br]+1):src[i]=''
                src[index]=f'{t}\n  {gate} = select i1 {pred}, i1 {v[4]}, i1 false\n{branch}'
                rename[out]=head
            if key in ('wide','joint'):
                ptr=l[8] if l[8] not in dict(loads) else l[9]
                val=l[10]
                assert not ({ptr,val}&set(dict(loads)))
                lines=[f'  {ptr} = bitcast float addrspace(1)* {start} to <4 x i32> addrspace(1)*',
                       f'  {val} = load <4 x i32>, <4 x i32> addrspace(1)* {ptr}, align 4']
                for i,(id,ty) in enumerate(loads):
                    temp=id if ty=='i32' else l[11+i]
                    lines.append(f'  {temp} = extractelement <4 x i32> {val}, i32 {i}')
                    if temp!=id:lines.append(f'  {id} = bitcast i32 {temp} to float')
                for i in range(offset[l[8]],offset[l[end]]):src[i]=''
                src[offset[l[8]]]='\n'.join(lines)
        z='\n'.join(s for s in src if s)+'\n'
        if rename:z=names.sub(lambda m:rename.get(m[0],m[0]),z)
        return renumber(z)
if __name__=='__main__':
    task,action=sys.argv[1:]
    table(task,action,['control','hoist','flat','wide','joint'],Plan,'plans')

