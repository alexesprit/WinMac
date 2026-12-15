"""Large heap control, separate resources and checked outputs throughout."""
from image_layout import *
class Large(Layout):
    def key(self):return 'large-'+self.shape
    def source(self):
        temp=self._replace(textures='0123',colors='0123')
        s=super(Large,temp).source()
        s=s[:s.index('    heap.t0.write')]
        for k in range(self.slots()):
            s+=f'    heap.t{k}.write(src[i*4+{k%4}],p.xy);\n'
        return s+'}\n'
    def inputs(self,seed):
        temp=self._replace(textures='0123',colors='0123')
        src,out=super(Large,temp).inputs(seed)
        return src,out[:4096]+out[4096:8192]*(self.slots()//4)
def large(n,stride):
    return Large(f'2fc4{n}@{stride}.0.0','w','x'*n,'0'*n,'xyz',True)
def tests():
    for n in [40,56,64,72,80,96,112,128]:
        for stride in (1,3):yield large(n,stride)
def inspect(t):
    z=list(stores(t.body(),True))
    print(t.shape,len(z),Counter((q.code[9],q.code[10]>>4) for q in z))
if __name__=='__main__':
    measure('large',tests(),sys.argv[1],2)
    for t in tests():inspect(t)
