"""Establish heap selection in a controlled block with live alternative targets."""
from image_many import *
class Dest(Large):
    def key(self):return 'dest-'+self.shape+'-'+self.order
    def source(self):
        temp=self._replace(order='xyz')
        code=super(Dest,temp).source()
        ix=code.index('    heap.t0.write')
        return (code[:ix]+'    if (p.x<4) {\n'+code[ix:-2]+
            '    } else {\n'+f'    heap.t{self.order}.write(src[i*4+2],p.xy);\n'+'    }\n}\n')
    def inputs(self,seed):
        src,old=super(Dest,self._replace(order='xyz')).inputs(seed)
        b=bytearray(old)
        for k in range(self.slots()):
            for i in range(64):
                x=(i+seed)%8
                if x<4:continue
                j=4096+k*1024+16*(i//8*8+x)
                q=1024+64*i+32
                b[j:j+16]=src[q:q+16] if k==int(self.order) else bytes(16)
        return src,bytes(b)
def control(n,stride,k):
    return Dest(f'2fc4{n}@{stride}.0.0','w','x'*(n+1),'0'*(n+1),str(k),True)
def series():
    for stride in [1,3]:
        yield [control(68,stride,k) for k in [0,64,1,65]]
def compare(groups):
    for items in groups:
        x=items[0]
        b=text(x)
        for y in items[1:]:
            target=text(y)
            if len(b)!=len(target): print(y.key(),len(b),len(target));continue
            edits=delta(b,target)
            h=list(stores(y.body(),True))
            print(y.key(),len(h),len(edits),[(p-len(b)+len(x.body()),l,q) for p,l,q in edits[:9]])
if __name__=='__main__':
    measure('heap',itertools.chain.from_iterable(series()),sys.argv[1],2)
    compare(series())
