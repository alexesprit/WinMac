"""Hold destination pixels fixed while varying level, access and descriptor spacing."""
from image_pressure import *
from image_view import stores
class Layout(Test):
    def source(self):
        stride,pad,mip=map(int,self.shape.split('@')[1].split('.'))
        code=super().source()
        if self.hold:code=code.replace('access::write','access::read_write')
        if self.shape[2]!='t' and (stride==3 or pad):
            lines=[]
            if pad:lines.append(f'    ulong head[{pad}];')
            for j in range(self.slots()):
                if stride==3:lines.append(f'    ulong address{j};')
                lines.append(next(q for q in code.splitlines() if f' t{j} [[id' in q).split(' [[')[0]+';')
                if stride==3:lines.append(f'    ulong meta{j};')
            code=code[:code.index('struct Heap')]+'struct Heap {\n'+'\n'.join(lines)+'\n};\n'+code[code.index('kernel void'):]
        if mip:
            assert self.shape[0] in '23' and not self.hold
            code=code.replace('p.xy);',f'p.xy,{mip});').replace('p.xyz);',f'p.xyz,{mip});')
        return code
def suite():
    for dim,abi in itertools.product('23b','tc'):
        for rw,mip in [(False,0),(True,0)]+([] if dim=='b' else [(False,1),(False,2)]):
            yield Layout(dim+'f'+abi+f'44@1.0.{mip}','w','0123','0123','xyz',rw)
    for dim,pad,rw in itertools.product('23b',[0,32,96,192,384,768],[False,True]):
        yield Layout(dim+f'fc44@3.{pad}.0','w','0123','0123','xyz',rw)
def report(tests):
    with (r/'layout-codes.csv').open('w') as f:
        w=csv.writer(f);w.writerow('shape rw n pc bytes'.split())
        for t in tests:
            z=list(stores(t.body(),True))
            for j,q in enumerate(z):w.writerow([t.shape,int(t.hold),j,q.pc,q.code.hex()])
            print(t.shape,int(t.hold),len(z),z[0].code.hex() if z else '-')
if __name__=='__main__':
    measure('layout',suite(),sys.argv[1],2)
    report(suite())
