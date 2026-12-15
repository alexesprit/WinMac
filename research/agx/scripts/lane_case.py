"""Expose three independent grid coordinates in live device read operands."""
from mem_swap import *
import mem_case,mem_swap
from types import FunctionType
grid=dest/'grid-probe'
def host(task):
    src=exe.with_suffix('.m');old=src.read_text()
    marker='threadsPerThreadgroup:MTLSizeMake(64, 1, 1)'
    assert old.count(marker)==1
    body=old.replace(marker,'threadsPerThreadgroup:MTLSizeMake(4, 4, 4)')
    p=grid.with_suffix('.m')
    if task=='run' and not grid.exists():
        p.write_text(body)
        sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',p,'-o',grid],check=True)
    assert p.read_text()==body
    save(logs/'grid-host.csv','base source exe',[[sha(src),sha(p),sha(grid)]],task)
caller=FunctionType(execute.__code__,dict(vars(mem_case),exe=grid))
builder=FunctionType(generate.__code__,dict(vars(mem_case),execute=caller))
substitute=FunctionType(exchange.__code__,dict(vars(mem_swap),execute=caller),argdefs=exchange.__defaults__)
def coords(i):
    return (i%4,(i//4)%4,i//16)
def shader(body,t='uint',out='uint4',kind='device'):
    return source('uint i=g.x+4*g.y+16*g.z;'+body,kind+' const '+t+' *x','device '+out+' *out').replace('uint i [[thread_position','uint3 g [[thread_position')
def scalar(axis,order='vxyz',step=1,bias=0):
    index='g.'+axis
    perm=','.join('v' if c=='v' else 'g.'+c for c in order)
    t=shader(f'uint v=x[{step}*{index}+{bias}];out[i]=uint4({perm});')
    def cpu(i,b):
        values=dict(zip('xyz',coords(i)))
        p=4*(values[axis]*step+bias)
        values['v']=struct.unpack_from('<I',b,p)[0]
        yield 16*i,struct.pack('<4I',*[values[c] for c in order])
    return Example(f'xyz-{order}-{axis}-{step}-{bias}',t,cpu)
def initial():
    for n in ['vxyz','xvyz','xyvz','xyzv']:
        for c in 'xyz':yield scalar(c,n)
    for step,bias in ((1,397),(4,0),(4,397)):
        for c in 'xyz':yield scalar(c,'vxyz',step,bias)
if __name__=='__main__':
    task,*actions=sys.argv[1:]
    assert task in ('run','audit')
    for action in actions:
        if action=='host':host(task)
        elif action=='initial':builder(task,'grid-initial',initial())
        else:raise ValueError(action)
