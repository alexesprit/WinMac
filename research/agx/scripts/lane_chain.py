"""Predict a dependent selector from the result of a preceding scalar or vector read."""
from lane_depend import *
def packed(axis,order,offset=0):
    body=f'uint4 a=x[i+{offset}];uint v=((device const uint*)x)[a.{axis}];'
    body+='out[i]=uint4('+','.join(('v' if c=='v' else 'a.'+c) for c in order)+');'
    src=source(body,'device const uint4 *x','device uint4 *out')
    def cpu(i,b):
        vals=dict(zip('xyzw',struct.unpack_from('<4I',b,16*(i+offset))))
        vals['v']=get_value(b,vals[axis])
        yield 16*i,struct.pack('<4I',*[vals[c] for c in order])
    return Example(f'pack-{offset}-{order}-{axis}',src,cpu)
def vectors():
    for ofs in [0,91]:
        for order in orders:
            for c in 'xyzw':yield packed(c,order,ofs)
def scalar_tests(task):
    rows=[]
    for e in mixed():
        tag,kind,order,c=e.name.split('-')
        if kind=='live':continue
        b=sections(e)['main']
        *src,(pc,target)=windows(b)
        assert len(src)==3 and target[4:]==bytes.fromhex('180210c0') and b[pc+8:pc+14]==bytes.fromhex('410080000000')
        regs=dict(zip('xyz',[x[0]>>4 for _,x in src]))
        assert len(set(regs.values()))==3 and target[3]==2*regs[c] and target[0]>>4==order.index('v')
        for t in 'xyz':
            if t==c:continue
            y=multiple(t,order,kind);k=pc+3
            desired=b[:k]+bytes([2*regs[t]])+b[k+1:]
            rows.append(replace_chase(task,'link',e,y,'main',b,desired,['main','__TEXT']))
    save(logs/'grid-dependent-swaps.csv',spec,rows,task)
if __name__=='__main__':
    task,*actions=sys.argv[1:];assert task in ('run','audit')
    values(task)
    for action in actions:
        if action=='vectors':
            build_chase(task,'grid-vector',vectors())
            details(task,'grid-vector',list(vectors()))
        elif action=='scalars':scalar_tests(task)
        else:raise ValueError(action)
