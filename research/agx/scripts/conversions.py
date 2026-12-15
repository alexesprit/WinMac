"""Differential M5 narrowing, widening and round-trip controls. Synthetic archives only."""
from operands import *
def f32(u):return struct.unpack('<f',struct.pack('<I',u))[0]
def to_half(u):
    x=f32(u)
    if math.isnan(x):return 0x7e00
    try:return bits(x,True)
    except OverflowError:return ((u>>16)&0x8000)|0x7c00
def from_half(h):
    v=struct.unpack('<e',struct.pack('<H',h&65535))[0]
    return 0x7fc00000 if math.isnan(v) else bits(v)
def samples(step):
    for i in range(64):
        values=[]
        for j in range(3):
            q=3*i+j
            sign=0x80000000 if (q+step*(i>>2))&1 else 0
            high=0x3900+((q*109+step*2377)%0x978)
            # Both halves finite and normal. Vary sign and 32-bit rounding direction.
            low=(0x1400+(q*367+step*197)%0x5780)|(((q//2+j)&1)<<15)
            values.append(f32(sign|(high<<16)|low))
        yield tuple(values)
for s in [0,1]:datasets['cast'+str(s)]=list(samples(s))
def case(name):
    assert name[:2]=='cv'
    layout,op=name[2],name[3]
    slot,flags=map(int,name[4:6])
    src='abc'[slot]
    expr={'n':src,'l':'as_type<half>(ushort(as_type<uint>('+src+')))','u':'as_type<half>(ushort(as_type<uint>('+src+')>>16))','r':'half('+src+')'}[op]
    if flags&2:expr='abs('+expr+')'
    if flags&1:expr='-('+expr+')'
    conv='as_type<ushort>(half('+expr+'))' if op=='n' else 'as_type<uint>(float('+expr+'))'
    k=int(name[6:]) if len(name)>6 else 0
    stores=f'out[8*i+{k}]='+conv+';'
    if layout=='s':stores+=''.join(f'out[8*i+{k+1+t}]=as_type<uint>({q});' for t,q in enumerate('abc'))
    def answer(i,*v):
        u=bits(v[slot])
        if op=='n':
            if flags&2:u&=0x7fffffff
            if flags&1:u^=0x80000000
            result=to_half(u)
        else:
            h=u&0xffff if op=='l' else u>>16 if op=='u' else to_half(u)
            if flags&2:h&=32767
            if flags&1:h^=32768
            result=from_half(h)
        return [0xcccccccc]*k+[result]+([bits(x) for x in v] if layout=='s' else [])
    return name,stores,answer
def probes(extra=False):
    for layout,op,j,flags in itertools.product('ds','nlur',range(3),range(4)):
        name='cv'+layout+op+str(j)+str(flags)
        if not extra:yield case(name)
        else:yield case(name+str(1+(j+flags)%3))
if __name__=='__main__':
    held='held' in sys.argv
    generate(probes(held),('cast0','cast1'),label='cv-held' if held else 'cv')
