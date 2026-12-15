"""Retain all final-arm accesses, vary destinations in the initial arm."""
from image_balance import *
class Reverse(Balanced):
    def key(self):return 'fixed-'+self.shape+'-'+self.order
    def source(self):
        code=super().source()
        a,b=code.split('    if (p.x<4) {\n')
        first,second=b.split('    } else {\n')
        return a+'    if (p.x<4) {\n'+second.split('    }\n')[0]+'    } else {\n'+first+'    }\n}\n'
    def inputs(self,seed):
        src,old=super(Balanced,self._replace(order='xyz')).inputs(seed)
        b=bytearray(old)
        for k,slot in enumerate(self.mapping()):
            for i in range(64):
                x=(i+seed)%8
                if x>=4:continue
                j=4096+slot*1024+16*(i//8*8+x)
                q=1024+64*i+16*self.alt(k)
                b[j:j+16]=src[q:q+16]
        return src,bytes(b)
def pairs():
    for group in testcases():
        yield [Reverse(*t) for t in group]
if __name__=='__main__':
    measure('fixed',itertools.chain.from_iterable(pairs()),sys.argv[1],2)
    compare(pairs())
