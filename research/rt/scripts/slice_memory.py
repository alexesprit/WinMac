"""Check the complete integer -> buffer address cone of the retained loop.
Fail closed on new operations, unknown sources, low-bit changes or misalignment.
This proof applies to this isolated loop with the explicit input-mask filter only.
"""
from mask_guard import *
from functools import lru_cache
target='9a6eb0b35e956927'
slice_dir=a/'slice'
slice_dir.mkdir(exist_ok=True)
sizes={80:131072,81:8192,25:4096}
group,bit,word='%53215','%53253','%.unpack1121211221'
roots={f'%res_heap.{k}.unpack':k for k in sizes}
def subject():
    text=file(target,'-typed.original.ll').read_text()
    g=Graph(text,True)
    x,=accepted()[target]
    assert validate(g,x)==('%53242','%53250','%53240','%53249')
    body=g.loops(x['state'],x['reduce'])
    assert len(body)==21 and '%53244' in body
    inner={k:v for k,v in g.s.items() if g.block[k] in body}
    deps={v for s in inner.values() for v in names.findall(s) if v in g.s and v not in inner}
    assert deps==set(roots)|{group,'%50427','%50430','%50524','%53085','%53216','%53217','%53218','%53240','%53242'},deps
    return text,g,body,inner
def bounds(g,body,inner):
    loads={k:s for k,s in inner.items() if s.startswith('load ')}
    assert len(loads)==70 and word in loads
    # The only dependent input reaches address arithmetic via this 9-bit index.
    assert g.users[word]=={'%55452'} and g.users['%55452']=={'%55453'}
    assert g.s['%55452']=='shl i32 '+word+', 4' and g.s['%55453']=='and i32 %55452, 8176'
    @lru_cache(None)
    def compile_int(v):
        # A tuple of dependencies and a pure evaluator. Pointer results are offsets.
        if v in (group,bit,word) or v in roots:return {v},lambda inputs:inputs[v]
        if re.fullmatch('-?[0-9]+',v):return set(),lambda _:int(v)
        s=inner[v]
        if m:=re.fullmatch(r'bitcast (?:i8|float) addrspace\(1\)\* ('+var+r') to (?:i32|float) addrspace\(1\)\*',s):
            return compile_int(m[1])
        if m:=re.fullmatch(r'zext i32 ('+var+') to i64',s):return compile_int(m[1])
        if m:=re.fullmatch(r'getelementptr (float|i8), \1 addrspace\(1\)\* ('+var+'), i64 ('+var+'|[0-9]+)',s):
            size={'float':4,'i8':1}[m[1]]
            a0,p=compile_int(m[2]);a1,i=compile_int(m[3])
            assert len(a0&roots.keys())==1 and not a1&roots.keys()
            return a0|a1,lambda t:p(t)+size*i(t)
        m=re.fullmatch(r'(shl|add|or|and|lshr exact) i32 ('+var+'), ('+var+'|-?[0-9]+)',s)
        assert m,(v,s)
        a0,p=compile_int(m[2]);a1,i=compile_int(m[3])
        assert not (a0|a1)&roots.keys()
        def calc(t):
            l,rhs=p(t),i(t)
            if m[1]=='shl':
                assert 0<=rhs<32
                return (l<<rhs)&0xffffffff
            if m[1]=='lshr exact':
                assert 0<=rhs<32 and l&((1<<rhs)-1)==0
                return l>>rhs
            if m[1]=='add':return (l+rhs)&0xffffffff
            if m[1]=='and':return l&rhs
            assert m[1]=='or'
            return l|rhs
        return a0|a1,calc
    for k,s in loads.items():
        p,=names.findall(s)
        src=audit_load(g,s,body)
        base=roots[src]
        alignment=int(s.rsplit(' ',1)[1])
        deps,f=compile_int(p)
        assert deps=={src}|{80:{group,bit},81:{word},25:set()}[base]
        if base==80:domain=[{group:i//32,bit:i%32} for i in range(8,256)]
        elif base==81:domain=[{word:i} for i in range(512)]
        else:domain=[{}]
        offsets=[f({src:0,**t}) for t in domain]
        assert all(0<=addr<=sizes[base]-4 and addr%alignment==0 for addr in offsets),(k,min(offsets),max(offsets))
        stride={80:512,81:16,25:0}[base]
        assert all(off==offsets[0]+i*stride for i,off in enumerate(offsets))
        yield k,base,alignment,len(domain),min(offsets),max(offsets),stride
def check():
    text,g,body,inner=subject()
    rows=list(bounds(g,body,inner))
    for k,size in sizes.items():
        items=[x for x in rows if x[1]==k]
        print(k,len(items),'loads, bytes',min(x[4] for x in items),'through',max(x[5] for x in items)+3,'of',size)
    with (r/'slice-loads.csv').open('w') as f:
        w=csv.writer(f);w.writerow('value root alignment points min max stride'.split());w.writerows(rows)
    print('Verified',sum(x[3] for x in rows),'addresses and alignments,',sha(file(target,'-typed.original.ll')))
    return text
if __name__=='__main__':check()
