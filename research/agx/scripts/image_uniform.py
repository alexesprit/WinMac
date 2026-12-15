"""Force live uniform values adjacent to argument-buffer descriptors."""
from image_pressure import *
from image_view import stores
class Uniform(Test):
    def bare(self):
        return Test(self.shape,'w',self.textures,self.colors)
    def source(self):
        code=self.bare().source().replace('uint i [[thread_position','constant uint4 *u [[buffer(4)]],uint i [[thread_position')
        block=['uint4 v=src[4*i];']
        for j in range(int(self.order)):
            block.append(f'v=(v^u[{j}])*(u[{j}].wxyz+1u);')
        block.append('sink[4*i]=v;')
        return code.replace('    uint4 p=pos[i];','    uint4 p=pos[i];\n    '+'\n    '.join(block))
    def inputs(self,seed):
        src,expected=self.bare().inputs(seed)
        dest=bytearray(expected)
        columns=list(struct.iter_unpack('<4I',src[:1024]))[:int(self.order)]
        for i in range(64):
            v=struct.unpack_from('<4I',src,1024+64*i)
            for vals in columns:
                v=[((x^a)*(b+1))&0xffffffff for x,a,b in zip(v,vals,vals[-1:]+vals[:-1])]
            struct.pack_into('<4I',dest,64*i,*v)
        return src,bytes(dest)
def cases():
    for n in [1,4,8,12,14,15,16,17,20,23,24,27,28,29,31,32,33,34,36,40,48,64]:
        yield Uniform('2uc4','w','0123','0123',str(n))
if __name__=='__main__':
    measure('uniform',cases(),sys.argv[1],2)
    for t in cases():
        z=list(stores(t.body(),True))
        print(t.order,len(t.body()),len(z),[h.code[8:11].hex() for h in z])
