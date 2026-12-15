"""Index uniformly bounded permutations on their own domain. Never accept arbitrary input."""
from lane_pool import *
def make(seed):
    values=list(range(16384))
    random.Random(seed).shuffle(values)
    assert sorted(values)==list(range(16384))
    return struct.pack('<16384I',*values)
data0=[make(seed) for seed in [2527,86321]]
def safe(j):
    b=(dest/f'chase-input-{j}').read_bytes()
    assert b==data0[j]
    return b
run_host=FunctionType(execute.__code__,dict(vars(mem_case),inputs=safe))
compare=FunctionType(exact.__code__,dict(vars(mem_case),inputs=safe))
build_chase=FunctionType(generate.__code__,dict(vars(mem_case),execute=run_host,exact=compare))
replace_chase=FunctionType(exchange.__code__,dict(vars(mem_swap),execute=run_host,exact=compare),argdefs=exchange.__defaults__)
def values(task):
    for j,b in enumerate(data0):
        p=dest/f'chase-input-{j}'
        if task=='run' and not p.exists():p.write_bytes(b)
        assert safe(j)==b
def get_value(b,j):
    assert 0<=j<16384
    return struct.unpack_from('<I',b,j*4)[0]
def linked(start,length,pad):
    expr='i' if not start else f'i+{start}'
    for _ in range(length):expr=f'x[{expr}]'
    t=source('out[i]='+('uint4('+expr+',0,0,0)' if pad else expr)+';',output='device '+('uint4' if pad else 'uint')+' *out')
    def cpu(i,b):
        n=i+start
        for _ in range(length):n=get_value(b,n)
        yield i*(16 if pad else 4),struct.pack('<I',n)+(bytes(12) if pad else b'')
    return Example(f'chase-{start}-{length}-{int(pad)}',t,cpu)
def multiple(axis,order='vxyz',kind='bar'):
    marker='uint3 a=uint3(x[i],x[i+64],x[i+128]);'
    gap=dict(bar='out[i+64]=uint4(a,i);threadgroup_barrier(mem_flags::mem_device);',
             guard='if((a.x^a.y^a.z)!=0){',live='')
    body=marker+gap[kind]+f'uint v=x[a.{axis}];out[i]=uint4('+','.join(('v' if c=='v' else 'a.'+c) for c in order)+');'
    if kind=='guard':body+='}'
    t=source(body,output='device uint4 *out')
    def cpu(i,b):
        a=[get_value(b,i+o) for o in (0,64,128)]
        if kind=='bar':yield 16*(i+64),struct.pack('<4I',*a,i)
        elif kind=='guard' and a[0]^a[1]^a[2]==0:return
        m=dict(zip('xyz',a))
        m['v']=get_value(b,m[axis])
        yield 16*i,struct.pack('<4I',*[m[c] for c in order])
    return Example(f'chase-{kind}-{order}-{axis}',t,cpu)
def singles():
    for s in (0,397):
        for n in (1,2,3,4,5,8,16):
            for p in (False,True):yield linked(s,n,p)
def mixed():
    for kind in ['live','guard','bar']:
        for order in orders:
            for c in 'xyz':yield multiple(c,order,kind)
def jobs():
    yield from singles()
    yield from mixed()
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    values(task);build_chase(task,'grid-chase',jobs())
    details(task,'grid-chase',list(mixed()))
