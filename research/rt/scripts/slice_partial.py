"""Holdout masks with partial overlap and identical per-lane counts."""
from slice_short import *
from mask_density import choose
pools=[4,6,7,8,12,14,16,19,24,27,30,31]
weights=[1,1,2,3,3,4,5,6,7,8,9,11]
def code(v):return '{'+','.join(map(str,v))+'}'
partial='''
        const uint32_t count=(uint32_t[])'''+code(weights)+'''[c];
        const uint32_t pool=(uint32_t[])'''+code(pools)+'''[c];
        uint32_t seed=hash32(0x7fae2+((i&~255u)+(i&7)));
        uint32_t start=(((i/8)%32)+(seed>>24))%pool;
        uint32_t stride=((seed>>5)&31)|1,bits=0;
        for(uint32_t j=0;j<count;j++)
            bits |= 1u<<(((seed&31)+((start+j)%pool)*stride)%32);
        ((unsigned *)m.contents)[i]=(i%8)?bits:0;
'''
def generate_partial():
    text=(slice_dir/'union.ll').read_text()
    for mode in ['three8','four','two']:
        new,sites=choose(text,mode)
        assert len(sites)==1 and choose(new,mode)==(new,[])
        write(str(slice_dir/'union'),str(slice_dir/mode),'verify',new)
def verify(prefix):
    for c,(width,count) in enumerate(zip(pools,weights)):
        m=memoryview((r/(prefix+'-fwd')/f'input-{c}.bin').read_bytes()).cast('I')
        for b in range(0,len(m),256):
            assert not any(m[b:b+256:8])
            for i in range(1,8):
                union=0
                for v in m[b+i:b+256:8]:
                    assert v.bit_count()==count
                    union|=v
                assert union.bit_count()==width
    audit([prefix+'-fwd',prefix+'-rev'],'slice-'+prefix+'.csv',False)
if __name__=='__main__':
    if 'build' in sys.argv:generate_partial()
    if 'run' in sys.argv:
        table=counts(16) if 'mid' in sys.argv else mixed
        run(sys.argv[2],'reverse' in sys.argv,8192,12,table,partial,['union','broadcast','lane','two','three8','four'])
    if 'check' in sys.argv:
        for p in sys.argv[2:]:verify(p)
