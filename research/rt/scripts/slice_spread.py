"""Try to break the synthetic decision threshold. Identical count and a 32-bit union.
For group zero, drop the forbidden low byte before traversing on the device."""
from slice_short import *
test_modes=['union','broadcast','lane','adaptive','adaptive4','adaptive12']
spread='''
        const uint32_t count=(uint32_t[]){1,2,3,4,5,6,7,8,10,12,14,16}[c];
        uint32_t start=((i/8)%32+hash32((i&~255u)+(i&7)))%32;
        uint32_t stride=((x>>5)&31)|1, bits=0;
        for(uint32_t j=0;j<count;j++)
            bits |= 1u<<((start+j*stride)%32);
        ((unsigned *)m.contents)[i]=bits;
'''
def full_check(prefix):
    # Every wave has the intended max popcount and a 32-bit OR before filtering group 0.
    for c,k in enumerate([1,2,3,4,5,6,7,8,10,12,14,16]):
        m=memoryview((r/(prefix+'-fwd')/f'input-{c}.bin').read_bytes()).cast('I')
        for b in range(0,len(m),256):
            for i in range(8):
                union=0
                for v in m[b+i:b+256:8]:
                    assert v.bit_count()==k
                    union|=v
                assert union==0xffffffff
    audit([prefix+'-fwd',prefix+'-rev'],'slice-'+prefix+'.csv',False)
if __name__=='__main__':
    if 'run' in sys.argv:
        run(sys.argv[2],'reverse' in sys.argv,4096,12,counts(4) if 'short' in sys.argv else mixed,spread,test_modes)
    if 'check' in sys.argv:
        for p in sys.argv[2:]:full_check(p)
