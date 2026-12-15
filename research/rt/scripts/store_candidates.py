"""Screen each live buffer payload and offset, independent of program name.
An arithmetic match is a lead. It does not imply the consumer sees that resource.
"""
from compute_more import *
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
class Edges:
    def __init__(self,p):
        self.p=p
        @lru_cache(None)
        def const(k):
            if not k.startswith(('c','v')) or k not in p.d:return
            q=p.d[k]
            if q[0]!='i32':return
            if q[1]=='int':return int(q[2])&0xffffffff
            if q[1]!='bin':return
            a,b=map(const,q[3:5])
            if a is None or b is None:return
            return {'Add':(a+b)&0xffffffff,'Mul':a*b&0xffffffff,'And':a&b,'Or':a|b,'Shl':a<<(b&31)&0xffffffff,
                    'Sub':(a-b)&0xffffffff,'LShr':a>>(b&31),'Xor':a^b}.get(q[2])
        self.const=const
    def uncast(self,k):
        while self.p.d[k][1:3]==['cast','Bitcast']:k=self.p.d[k][3]
        return k
    def shift(self,k):
        q=self.p.d[k]
        if q[1:3]==['bin','Shl']:return self.const(q[4]),q[3]
        if q[1:3]==['bin','Mul']:
            for x,y in [q[3:5],q[4:2:-1]]:
                n=self.const(x)
                if n and (n&(n-1))==0:return n.bit_length()-1,y
        return None,None
    def nearby(self,k,limit):
        todo=[(k,0)];seen=set()
        for key,depth in todo:
            if key in seen or depth>limit or not key.startswith('v'):continue
            seen.add(key);q=self.p.d[key]
            yield depth,key,q
            if q[1] in ('load','gep','atomic','cmpxchg'):continue
            if q[1]=='call' and not q[2].startswith(('dx.op.waveRead','dx.op.tertiary','dx.op.quaternary','dx.op.binary')):continue
            for z in q[2:]:
                if z.startswith('v'):todo.append((z,depth+1))
    def packing(self,k,limit=5):
        found={}
        for n,t,q in self.nearby(k,limit):
            if q[1]=='bin' and q[2] in ('Add','Or','Xor'):
                for x,y in [q[3:5],q[4:2:-1]]:
                    shift,value=self.shift(x)
                    if shift in (8,16) and self.const(y) is None:
                        found.setdefault(shift,(n,t,q[2],value,y))
            if q[1]=='call' and q[2]=='dx.op.tertiary.i32':
                for x,y in [q[4:6],q[5:3:-1]]:
                    fac=self.const(x)
                    if fac in (256,65536):found.setdefault(fac.bit_length()-1,(n,t,'mad',y,q[6]))
        return found
def screen(entry):
    p=load_all(entry);e=Edges(p);out=[]
    for k,q in p.d.items():
        if q[1]!='call' or q[2].split('.')[2] not in ('bufferStore','rawBufferStore'):continue
        used=p.lit(q[11])
        assert 0<used<16
        index=next(((d,t) for d,t,w in e.nearby(q[5],10) if w[2:3]==['dx.op.atomicBinOp.i32']),('',''))
        seen=set()
        for i,x in enumerate(q[7:11]):
            if not (used&(1<<i)):continue
            v=e.uncast(x)
            if v in seen:continue
            seen.add(v)
            fields=e.packing(v)
            out.append([entry['hash'],entry['name'],entry['prior_ms'],k,q[2].split('.')[2],i,used,q[4],q[5],v,*index,
                        *fields.get(8,['']*5),*fields.get(16,['']*5)])
    assert len(out)>=int(entry['typed'])+int(entry['raw'])
    return out
def main(mode):
    entries=[q for q in read(cr/'graphs-all.csv') if int(q['typed'])+int(q['raw'])]
    assert len(entries)==1490
    table=[];header='hash name prior_ms site kind lane mask handle index value reservation_depth reservation d8 op8 pack8 y8 x8 d16 op16 pack16 y16 x16'
    with ProcessPoolExecutor(3) as pool:
        for i,payload in enumerate(pool.map(screen,entries,chunksize=4),1):
            table.extend(payload)
            if i%300==0:print(i,len(table),flush=True)
    store_table(cr/'stores.csv',header,table,mode)
    for bit in [12,17]:
        hits=[q for q in table if q[bit]!='']
        print(len(table),'hits',len(hits),'programs',len({q[0] for q in hits}),'atomic index',len({q[0] for q in hits if q[11]}))
if __name__=='__main__':main(sys.argv[1])
