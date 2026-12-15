"""Check the two sides of the candidate list relation as 32-bit bit vectors.
This proves a necessary address/key relation for our explicit binding map.
No inferred identity between resources of independent real dispatches.
"""
from class_compile import *
import z3
from functools import lru_cache
if not __debug__:raise RuntimeError('requires assertions')
x,y,w,h,j,lane,flat,key,bucket_id,reserved,otherbits=z3.BitVecs('x y w h j lane flat key cls pos payload',32)
def lit(a):return z3.BitVecVal(a,32)
def select(p,op):return [(k,q) for k,q in p.d.items() if q[2:3]==['dx.op.'+op]]
def uses(p,k):
    return [a for a,q in [*p.d.items(),*p.br.items()] if k in q]
def fixed(p,k):
    return p.lit(k)&0xffffffff
def solve(f,premises,checks,expect=False):
    solver=z3.Solver();solver.set(timeout=5000)
    solver.add(*premises)
    solver.add(z3.Or(*[z3.simplify(a!=b,som=True) for a,b in checks]))
    result=solver.check()
    assert result==(z3.sat if expect else z3.unsat),(str(f),result,solver.sexpr()[:500])
    if expect:value=str(solver.model())
    else:value='unsat'
    text=solver.to_smt2()
    if expect:text+='(get-model)\n'
    if f:
        if not f.exists():f.write_text(text)
        else:
            m=z3.Solver();m.set(timeout=5000);m.from_string(f.read_text().split('(check-sat)')[0])
            assert m.check()==result
    return value
class Slice:
    def __init__(self,p,inputs,gids):
        self.p=p;self.b=p.handles();self.gids=gids;self.args=dict(inputs);self.loads=set()
        self.valid=[];self.expr=lru_cache(None)(self.translate)
    def translate(self,k):
        if k in self.args:return self.args[k]
        p=self.p;q=p.d[k];e=self.expr
        ty,op,*a=q
        if op=='int':
            if ty=='i1':return z3.BoolVal(int(a[0])!=0)
            assert ty=='i32'
            return lit(int(a[0]))
        if op=='bin':
            fn,left,right=a;u,v=e(left),e(right)
            assert ty=='i32'
            if fn in ('Shl','LShr'):self.valid.append((z3.ULT(v,32),True))
            if fn in ('UDiv','URem'):self.valid.append((v!=0,True))
            return {'Add':lambda:u+v,'And':lambda:u&v,'Or':lambda:u|v,'Mul':lambda:u*v,
                    'Sub':lambda:u-v,'Shl':lambda:u<<v,'LShr':lambda:z3.LShR(u,v),
                    'UDiv':lambda:z3.UDiv(u,v),'URem':lambda:z3.URem(u,v)}[fn]()
        if op=='cmp':
            fn,l,r=a;u,v=e(l),e(r)
            return {'32':u==v,'33':u!=v,'34':z3.UGT(u,v),'35':z3.UGE(u,v)}[fn]
        if op=='select':return z3.If(*map(e,a))
        if op=='cast':
            assert a[0]=='Bitcast'
            return e(a[1])
        if op=='phi':
            # The two mutually exclusive typed reads are the same 32 payload bits.
            assert len(a)==4 and a[1]!=a[3] and p.br[a[1]]==p.br[a[3]]==['br',p.at[k]]
            exprs=list(map(e,a[::2]));self.valid.append(tuple(exprs))
            return exprs[0]
        if op=='extract':
            value,field=a;t=p.d[value];n=int(field)
            assert t[1]=='call'
            binding=self.b[t[4]]
            if t[2]=='dx.op.rawBufferLoad.f32':
                assert binding==('heap',117,11,0) and fixed(p,t[7])&(1<<n) and fixed(p,t[8])==4
                off=p.addr(t[5])+n*4;self.loads.add(off)
                return {2416:w,2420:h}[off]
            assert t[2] in ('dx.op.bufferLoad.f32','dx.op.bufferLoad.i32') and binding[:3]==('heap',273,10) and n==0
            return key
        assert op=='call',(k,q)
        if a[0]=='dx.op.groupId.i32':return self.gids[fixed(p,a[2])]
        if a[0]=='dx.op.threadIdInGroup.i32':return (lane&7,z3.LShR(lane,3))[fixed(p,a[2])]
        if a[0]=='dx.op.waveGetLaneIndex':return lane
        if a[0]=='dx.op.flattenedThreadIdInGroup.i32':return flat
        if a[0]=='dx.op.waveReadLaneFirst.i32':
            # Evaluate only lane-uniform payload reads, or an arbitrary flat lane 0..31.
            value=e(a[2]);assert z3.eq(value,key) or z3.eq(value,flat)
            return value
        raise ValueError((k,q))
def consumer(p,ordinal):
    assert p.code.splitlines()[0].split()[1:4]==['8','4','1']
    s=Slice(p,{},[j]);e=s.expr
    ((gid,q),)=select(p,'groupId.i32')
    assert fixed(p,q[4])==0 and not select(p,'threadId.i32')
    reads=[(k,q) for kind in ('f32','i32') for k,q in select(p,'bufferLoad.'+kind) if s.b[q[4]][:3]==('heap',273,10)]
    assert len(reads)==2 and [s.b[q[4]][3] for _,q in reads]==[1033,1028]
    idx=reads[0][1][5]
    assert all(q[5]==idx and p.lit(q[6])==None for _,q in reads)
    assert set(uses(p,idx))==set(k for k,q in reads)
    if idx!=gid:assert uses(p,gid)==[idx]
    else:assert ordinal==0
    xy=next(q[6:8] for k,q in select(p,'textureLoad.f32') if s.b[q[4]][:2]==('heap',277))
    checks=[(e(idx),j+w*h*ordinal),(e(xy[0]),(key&255)*8+(lane&7)),
            (e(xy[1]),(z3.LShR(key,8)&255)*4+z3.LShR(lane,3))]
    assert s.loads==({2416,2420} if ordinal else set())
    return [z3.ULT(lane,32),z3.ULT(flat,32)],checks+s.valid,idx,xy
def package(p,slot):
    b=p.handles()
    akey,atomic=next((k,q) for k,q in select(p,'atomicBinOp.i32') if b[q[4]]==('heap',slot,4107,0))
    assert fixed(p,atomic[5])==0 and fixed(p,atomic[-1])==1 and p.lit(atomic[7])==p.lit(atomic[8])==None
    stores=[(k,q) for kind in ('f32','i32') for k,q in select(p,'bufferStore.'+kind) if b[q[4]][:3]==('heap',{281:280,278:279}[slot],4106)]
    assert len(stores)==2 and all(fixed(p,q[11])==15 for k,q in stores)
    assert [b[q[4]][3] for k,q in stores]==[1033,1028]
    assert [p.at[k] for k,q in stores]==p.br[p.at[akey]][2:][::-1]
    assert p.br[p.at[stores[0][0]]]==p.br[p.at[stores[1][0]]]
    idx=stores[1][1][5];val=stores[1][1][7]
    assert stores[0][1][5]==idx and p.d[stores[0][1][7]]==['float','cast','Bitcast',val]
    assert p.d[idx][1:3]==['bin','Add'] and p.d[idx][-1]==akey
    assert p.d[val][1:3]==['bin','Or']
    hi=p.d[val][-1];assert p.d[hi][1:3]==['bin','Or']
    shifted=p.d[hi][-1];assert p.d[shifted][1:3]==['bin','Shl']
    payload=p.d[shifted][3]
    field=p.d[p.d[idx][3]][3];cls=p.d[field][4]
    assert p.d[cls][2]=='dx.op.waveActiveBit.i32' and fixed(p,p.d[cls][-1])==1
    s=Slice(p,{payload:otherbits,akey:reserved,cls:bucket_id},[x,y]);e=s.expr
    first=next(k for k,q in select(p,'atomicBinOp.i32') if b[q[4]][1]==281)
    fork,=[q for q in p.br.values() if q[0]=='cond' and q[2]==p.at[first]]
    checks=[(e(idx),w*h*bucket_id+reserved),(e(atomic[6]),32*bucket_id),
        (e(val),(otherbits<<16)|(y<<8)|x),(e(fork[1]),lane==0)]
    assert s.loads=={2416,2420}
    return [z3.ULT(lane,32),z3.ULT(flat,32),z3.ULT(x,256),z3.ULT(y,256)],checks+s.valid,idx,cls
def relation(mode):
    tests=cr/'relation'
    if mode=='run':tests.mkdir(exist_ok=True)
    out=[]
    for ordinal,hh in enumerate(allclasses):
        p=load(hh);prem,checks,idx,xy=consumer(p,ordinal)
        f=tests/(hh+'.smt2')
        solve(f,prem,checks)
        out.append([hh,'consumer',ordinal,idx,' '.join(xy),len(checks),sha(f)])
    p=load(classify)
    for slot in [281,278]:
        prem,checks,idx,cls=package(p,slot)
        f=tests/f'{classify}-{slot}.smt2'
        solve(f,prem,checks)
        out.append([classify,'producer',slot,idx,cls,len(checks),sha(f)])
    store_table(cr/'relation.csv','hash kind class_or_counter index fields checks smt',out,mode)
    print('proved',len(out),'slices',sum(q[-2] for q in out),'equalities and definedness checks')
if __name__=='__main__':relation(sys.argv[1])
