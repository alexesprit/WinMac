"""Reject faulty proofs without compiling or dispatching the deliberately inconsistent mock records."""
from view_build import *
from copy import copy
def run(task):
    h=lp.targets[0];data=[]
    for stage in compilers:
        src=source(h,stage)[1].read_text()
        p=Proof(src)
        valid=choose(h,src)
        branch,test,op,mode,offset,slot,elem=valid[0]
        k,l,r=branch;assert test=='sgt'
        x=p.access(l)[-1]
        where=next(key for key,op in p.defs.items() if op.startswith('getelementptr') and 'addrspace(2)' in op and op.endswith('i64 32'))
        tag,=p.req(k,'icmp sgt i32 @V, -1')
        handle=re.search(pointer(img)+' ('+var+'),',p.calls[l][0])[1]
        ptr,=p.req(handle,'load '+pointer(img+', '+img+' addrspace(2)* ')+r'@V, align 8')
        gep,=p.req(ptr,'bitcast '+pointer('i8 addrspace(2)* ')+r'@V to '+pointer(img+' addrspace(2)*'))
        base,=p.req(gep,r'getelementptr(?: inbounds)? i8, i8 addrspace\(2\)\* @V, i64 8')
        parent,z=p.req(base,r'getelementptr(?: inbounds)? i8, i8 addrspace\(2\)\* @V, i64 @V')
        product,=p.req(z,'zext i32 @V to i64')
        other=next(p.tag(q[0][0])[1] for q in valid if q[5]!=slot)
        def attempt(name,record):
            v=next(rec for rec in record.pairs() if rec[0]==branch)
            assert v[-1]!='ok',(stage,name,v)
            data.append([stage,name,v[-1]])
        for name,token,new in [('root location',where,p.op(where)[:-2]+'40'),('volatile word',tag,p.op(tag).replace('load ','load volatile ')),
                                ('threshold',k,p.op(k)[:-2]+'0'),('clamp ceiling',x,p.op(x).replace('2097151','2097150')),
                                ('view field',gep,p.op(gep)[:-1]+'0'),('record size',product,p.op(product)[:-2]+'32'),
                                ('other typed view',product,p.op(product).replace(' '+x+',',' '+other+','))]:
            assert new!=p.op(token)
            mutated=copy(p);mutated.defs=dict(p.defs);mutated.defs[token]=new
            attempt(name,mutated)
        for name,new in [('mode',[p.calls[l][0].replace(', i32 0)',', i32 3)')]),
                         ('position',[p.calls[l][0].replace(' '+elem+',',' 44,')]),
                         ('extra call',p.calls[l]*2),('same kind',p.calls[r])]:
            assert new!=p.calls[l]
            mutated=copy(p);mutated.calls=dict(p.calls);mutated.calls[l]=new
            attempt(name,mutated)
        for i in [0,2]:
            mutated=copy(p);mutated.slots=dict(p.slots);mutated.slots[i]='%elsewhere'
            attempt('binding '+str(i),mutated)
        unedited=[item[0] for item in p.pairs() if item[-1]!='ok']
        assert len(unedited)==3
        new=apply(src,valid)
        for q in unedited:
            assert '  br i1 '+', label '.join(q)+'\n' in new
        # A malformed test record must never change the decision for a different branch.
        for choice in valid:
            if sum(x[0][0]==choice[0][0] for x in valid)>1:
                one=apply(src,[choice])
                assert one.count('  br i1 '+choice[0][0]+',')==src.count('  br i1 '+choice[0][0]+',')-1
    write(log/'negative.csv','stage changed rejection',data,task)
    print('rejected',len(data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    run(task)
