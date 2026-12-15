"""Repeat selector tests on 3D, half, integer, and texture-buffer controls."""
from image_select import *

class Spine(Reverse):
    def key(self):return 'spine-'+self.shape+'-'+self.order
    def source(self):
        return super().source().replace('p.xy)',{'3':'p.xyz)','b':'p.w)','2':'p.xy)'}[self.shape[0]])
    def inputs(self,seed):
        src,_=Test(self.shape,'w','0','0','xyz',True).inputs(seed)
        unit=8 if self.shape[1]=='h' else 16
        pixels=512 if self.shape[0]=='3' else 64
        first=256*unit
        b=bytearray(src[1024:])+bytearray(self.slots()*pixels*unit)
        mapping=self.mapping()
        seen=set()
        for i in range(64):
            x,y,z,j=struct.unpack_from('<4I',src,16*i)
            p={'2':x+8*y,'3':x+8*y+64*z,'b':j}[self.shape[0]]
            for k in range(self.slots()):
                slot=mapping[k] if x<4 else k
                assert (p,slot) not in seen
                seen.add((p,slot))
                offset=first+(slot*pixels+p)*unit
                q=1024+unit*(4*i+(self.alt(k) if x<4 else k%4))
                b[offset:offset+unit]=src[q:q+unit]
        return src,bytes(b)

def samples():
    for dim,fmt,stride,n in [('2','f',3,68),('3','f',3,72),('2','h',1,76),('3','u',1,80),('b','f',3,76),('2','i',3,88)]:
        yield Spine(dim+fmt+'c4'+str(n)+f'@{stride}.0.0','w','x'*(n*2),'0'*(n*2),'base',True)
def arms(x):
    n=x.slots()
    hits=list(stores(x.body(),True))
    picks=[x]
    if len(hits)!=n*2 or any(q.uniform is None for q in hits) or len(set(q.uniform for q in hits))!=n:
        return picks
    for bit in (1,2,4,8,16,32,64):
        pair=next(((i,j) for i,j in itertools.combinations(range(n),2)
                   if hits[i].uniform^hits[j].uniform==bit and x.alt(i)!=x.alt(j)),None)
        if pair:picks.append(x._replace(order='%s_%s'%pair))
    return picks
def run_all(mode):
    measure('spine',samples(),mode,2)
    groups=[arms(t) for t in samples()]
    print([(x[0].shape,len(x)-1) for x in groups],flush=True)
    measure('spine-targets',[y for g in groups for y in g[1:]],mode,2)
    report(groups,mode,'seven')
if __name__=='__main__':run_all(sys.argv[1])
