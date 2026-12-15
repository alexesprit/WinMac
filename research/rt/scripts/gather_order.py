"""Remap whole threadgroups without changing membership or logical addresses.
One lane scrambling negative control belongs only to this independent block.
"""
from gather_run import *
def schedule(name):
    # Expressions use only integer register operations. The short oracle below
    # enumerates all geometry independent of LLVM or Metal execution.
    expr=[];values={}
    ordered=[]
    for raw in range(32768):
        i=raw//32
        lane=raw%32
        seq=[];v={'%group':i,'%lane':lane}
        def emit(op,a,b):
            k='%perm'+str(len(seq))
            seq.append(f'  {k} = {op} i32 {a}, {b}')
            x,y=v.get(a,a),v.get(b,b)
            v[k]=dict(shl=x<<(y&31),lshr=x>>(y&31),mul=x*y,add=x+y,xor=x^y,**{'and':x&y,'or':x|y})[op]&0xffffffff
            return k
        g='%group';loc='%lane'
        if name=='rev':g=emit('xor',g,1023)
        elif name=='swap':
            a=emit('and',g,31);b=emit('lshr',g,5)
            g=emit('or',emit('shl',a,5),b)
        elif name=='salt':
            g=emit('and',emit('add',emit('mul',g,677),19),1023)
        elif name=='morton':
            def compact(y):
                val=0
                for j in range(5):
                    val=emit('or',val,emit('and',emit('lshr',g,y+j),1<<j))
                return val
            g=emit('or',compact(0),emit('shl',compact(1),5))
        elif name=='rotate':
            loc=emit('or',emit('lshr',loc,3),emit('shl',emit('and',loc,7),2))
        elif name=='scatter':
            g=emit('lshr',g,5)
            loc=emit('or',emit('shl','%lane',10),emit('and','%group',31))
        else:raise ValueError(name)
        goal=v[g]*32+v[loc]
        if name!='scatter':
            assert v[loc]<32
            if name!='rotate':assert goal%32==lane
        if raw==0:expr=seq
        ordered.append(goal)
    assert sorted(ordered)==list(range(32768))
    if name!='scatter':assert all(len({x//32 for x in ordered[j:j+32]})==1 for j in range(0,len(ordered),32))
    return expr,g,loc,ordered
def make():
    s=gpu();s=s.replace('  %gbase = shl i32 %group, 5\n','')
    for name in modes[1:]:
        lines,g,lane,order=schedule(name)
        group='\n'.join(lines)+f'''\n  %gbase = shl i32 {g}, 5
  %idx = add i32 %gbase, {lane}'''
        changed=s.replace('  %idx = add i32 %gbase, %lane',group)
        assert changed!=s
        out=compile_ir(name,changed)
        assert original()[1] in out
        (folder/(name+'.order')).write_text('\n'.join(map(str,order))+'\n')
modes=['original','rev','swap','salt','morton','rotate','scatter']
def execute(label):
    rev='rev' in label
    run(label,'63210' if rev else '01236',modes[::-1] if rev else modes)
    assert all(int(x['words_different'])==0 for x in csv.DictReader((r/label/'scores.csv').open()) if x['source']=='gpu')
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='build':make()
        elif op in ['order','order-rev']:execute(op)
        else:raise ValueError(op)
