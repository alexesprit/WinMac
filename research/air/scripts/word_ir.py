"""Narrow, provenance-checked read lowering for host-certified nonempty R32Uint bindings."""
from word_probe import *
from collections import defaultdict

def storage(h):
    return area/h,raw/h
def strict_inputs(h):
    views=rows(stems(h)[1]/'views.csv')
    out={}
    for v in views:
        slot,tag,n=map(int,[v['slot'],v['tag'],v['words']])
        # Tag alone cannot prove this format. The retained runner actually
        # constructs R32Uint, and exposes an exact-length nonempty backing.
        require(tag==1<<31 and 0<n<1<<30,'not the certified unsigned layout')
        require(out.setdefault(slot,n)==n,'width drift')
    return out
def uses(body):
    table=defaultdict(list)
    for ln in body.splitlines():
        rhs=ln.split(' = ')[-1].split(';')[0]
        for value in re.findall(var,rhs):table[value].append(ln)
    return table
def scalar(table,raw_value):
    first=table[raw_value]
    require(len(first)==1,'aggregate use')
    vec,src=match(first[0],r'  @V = extractvalue \{ <4 x i32>, i8 \} @V, 0')
    require(src==raw_value,'aggregate result')
    take=table[vec]
    require(len(take)==1,'vector or shared read')
    key,original=match(take[0],r'  @V = extractelement <4 x i32> @V, i64 0')
    require(original==vec,'channel source')
    return key
def record_address(p,handle):
    ptr,=p.req(handle,'load '+pointer(img+', '+img+' addrspace(2)* ')+r'@V, align 8')
    member,=p.req(ptr,'bitcast '+pointer('i8 addrspace(2)* ')+r'@V to '+pointer(img+' addrspace(2)*'))
    base,=p.req(member,r'getelementptr(?: inbounds)? i8, i8 addrspace\(2\)\* @V, i64 8')
    return base
def facts(h,t):
    widths=strict_inputs(h)
    proof=Proof(t);table=uses(proof.body)
    selected=choose(h,t)
    forbidden={x[5]for x in selected if x[2]=='write'}|{302}
    for (flag,l,r),test,op,mode,where,slot,index in selected:
        if op!='read':continue
        require(slot not in forbidden and mode=='0','written, alias or non-reader')
        block=l if test=='slt' else r
        line,=proof.calls[block]
        raw_v,texture,i=match(line,r'  @V = (?:tail )?call \{ <4 x i32>, i8 \} @air\.read_texture_buffer_1d\.s\.v4i32\('+pointer(img)+r' @V, i32 ([-.%\w]+), i32 0\)')
        require(proof.slot(proof.descriptor(texture))==where and i==index,'wrong address')
        record=record_address(proof,texture)
        try:
            scalar(table,raw_v);why='x'
        except Unknown as e:why=str(e)
        yield (slot,widths[slot],raw_v,index,record,line,why)
def plan(task,h):
    a,r=storage(h)
    for d in (a,r):
        if task=='run':d.mkdir(exist_ok=True)
    data=[];first=None
    for stage in compilers:
        t=source(h,stage)[1].read_text()
        items=list(facts(h,t))
        count=Counter((z[0],z[1],z[-1]) for z in items)
        assert first is None or count==first
        first=count
        assert {z[0] for z in items if z[-1]!='x'}=={51}
        assert all(z[0] not in (290,292,302) for z in items)
        data.extend([stage,slot,n,raw_v,index,base,why]for slot,n,raw_v,index,base,_,why in items)
        print(h[:4],stage,len(items),sum(x[-1]=='x' for x in items),sum(x[0]in(67,95)for x in items),flush=True)
    write(r/'proof.csv','stage slot width result index base reason',data,task)
if __name__=='__main__':
    task,subset=sys.argv[1:];assert task in ('run','audit')
    for h in target_set(subset):plan(task,h)
