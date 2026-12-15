from image_layout import *
class Mips(Layout):
    def source(self):return self._replace(shape=self.shape[:-1]).original()
    def original(self):return super().source()
    def level(self):return int(self.shape[-2])
    def inputs(self,seed):
        src,old=super().inputs(seed)
        pieces=[old[:4096]]
        rank=int(self.shape[0])
        assert self.shape[1]=='f' and rank in (2,3)
        data=memoryview(old)[4096:]
        for tex in range(4):
            for mip in range(3):
                width=32>>mip
                layer=bytearray(width**rank*16)
                if mip==self.level():
                    for i in range(8**rank):
                        z,j=divmod(i,64);y,x=divmod(j,8)
                        k=(z*width+y)*width+x
                        first=16*(tex*8**rank+i)
                        layer[k*16:k*16+16]=data[first:first+16]
                pieces.append(layer)
        return src,b''.join(pieces)
def groups():
    for rank,abi in itertools.product('23','tc'):
        yield [Mips(rank+'f'+abi+f'44@1.0.{n}+','w','0123','0123') for n in range(3)]
def execute(mode):
    with (r/'mip-edits.csv').open('w',buffering=1) as f:
        w=csv.writer(f)
        w.writerow('src donor count archive count0 output0 count1 output1'.split())
        for group in groups():
            for x,y in itertools.permutations(group,2):
                b=bytearray(text(x))
                before=len(b)-len(x.body())
                for hit in stores(x.body()):
                    b[before+hit.pc+14]^=(x.level()^y.level())<<5
                assert len(delta(text(x),b))==4
                result=patch(x,y,bytes(b),'level',mode=='run')
                w.writerow([x.key(),y.key(),4,*result])
    print('24 mip edits with 2 seeds')
if __name__=='__main__':
    measure('mips',itertools.chain.from_iterable(groups()),sys.argv[1],2)
    execute(sys.argv[1])
