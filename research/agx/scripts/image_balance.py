"""Equal use counts in both branches. Swap two writes in only one arm."""
from image_heap import *
class Balanced(Large):
    def key(self):return 'twice-'+self.shape+'-'+self.order
    def mapping(self):
        slots=list(range(self.slots()))
        if self.order!='base':
            i,j=map(int,self.order.split('_'))
            slots[i],slots[j]=slots[j],slots[i]
        return slots
    def alt(self,k):
        return (k//64+k%3+1)%4 if k>=64 else (k%3+1)%4
    def source(self):
        temp=self._replace(order='xyz')
        code=super(Balanced,temp).source()
        ix=code.index('    heap.t0.write')
        lines=[code[:ix],'    if (p.x<4) {',code[ix:-2],'    } else {']
        for i,slot in enumerate(self.mapping()):lines+= [f'    heap.t{slot}.write(src[i*4+{self.alt(i)}],p.xy);']
        return '\n'.join(lines+['    }','}',''])
    def inputs(self,seed):
        src,old=super(Balanced,self._replace(order='xyz')).inputs(seed)
        b=bytearray(old)
        for k,slot in enumerate(self.mapping()):
            for i in range(64):
                x=(i+seed)%8
                if x<4:continue
                j=4096+slot*1024+16*(i//8*8+x)
                q=1024+64*i+16*self.alt(k)
                b[j:j+16]=src[q:q+16]
        return src,bytes(b)
def testcases():
    for n,stride in [(68,1),(68,3)]:
        x=Balanced(f'2fc4{n}@{stride}.0.0','w','x'*(n*2),'0'*(n*2),'base',True)
        yield [x]+[x._replace(order=f'{i}_{i+64}') for i in [0,1,2]]
if __name__=='__main__':
    measure('balanced',itertools.chain.from_iterable(testcases()),sys.argv[1],2)
    compare(testcases())
