"""Strict GPU and native equality checks for retagged and attribute-only controls."""
from bank_air import *
from container_air import get
invoke_lib=FunctionType(execute.__code__,dict(vars(mem_case),exe=mlib))
def blocks(p):
    b=p.read_bytes();o=get(b,72);pos=o+get(b,80)
    tables={}
    for tag in [b'HSRP',b'HDYN',b'RLST',b'SLST']:
        i=b.index(tag+b'\x10\0',88,o)+6
        assert get(b,i)==pos
        length=get(b,i+8)
        tables[tag.decode()]=b[pos:pos+length];pos+=length
    assert pos==len(b)
    return tables
def pair(task,n,tag):
    ex=lib_example(n,tag)
    a=example(n);b=example(n,region='device')
    v=ex.path('metallib')
    y=lib_example(n,'as1').path('metallib')
    assert blocks(v)==blocks((b if tag=='as1' else a).path('metallib'))
    changed=sorted(k for k,x in blocks(v).items() if x!=blocks(y)[k])
    arc=ex.path('archive')
    inputs_hash=[]
    for j in [0,1]:
        o=ex.path(str(j)+'.out')
        if task=='run' and not o.exists():
            invoke_lib(ex,arc,'write' if j==0 else 'load',j,o)
        assert exact(o,ex,j)==sha(a.path(str(j)+'.out'))==sha(b.path(str(j)+'.out'))
        inputs_hash.append(sha(o))
    if task=='run' and not ex.path('bin').exists():extract(arc)
    obj=sections(ex)
    assert arc.read_bytes().count(obj['obj'])==1
    f0,f1,f3,f14,*_=meta.decode(obj['__GPU_METADATA'])
    checks=[]
    for target in [a,b]:
        other=sections(target)
        checks.extend(int(obj[k]==other[k]) for k in ('main','prefix','__GPU_METADATA','relocs'))
    match=tag in ('change','as1')
    assert (unwrap(v.read_bytes())==unwrap(y.read_bytes()))==match
    assert all(checks[4*int(match):4*int(match)+4])
    assert not checks[4*int(not match)+1]
    return [n,tag,sha(v),sha(arc),sha(unwrap(v.read_bytes())),int(unwrap(v.read_bytes())==unwrap(y.read_bytes())),
            ','.join(changed),*inputs_hash,f0,f1,f3,f14,len(obj['prefix']),len(obj['main']),*checks]
def review(task,nums):
    data=[]
    for n in nums:
        for tag in variants(n):
            q=pair(task,n,tag)
            data.append(q);print(n,tag,*q[5:7],*q[9:],flush=True)
    if nums==primary:
        save(logs/'bank-library.csv','count case lib archive bitcode equal_bc trailers out0 out1 f0 f1 f3 f14 prefix main c_main c_prefix c_md c_reloc d_main d_prefix d_md d_reloc',data,task)
if __name__=='__main__':
    task=sys.argv[1];review(task,primary if len(sys.argv)==2 else list(map(int,sys.argv[2:])))
