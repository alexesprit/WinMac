"""A uniformly hashed float overstates the count encoded in the upper byte.
Keep all four branch arms. Test shorter count distributions on the same masks."""
from slice_mix import *
def counts(limit):
    assert limit in (4,16,64)
    return mixed+'''
    for(unsigned j=0;j<248;j++) {
        uint32_t *field=(uint32_t*)t.contents+j*128+15;
        *field=(*field&0xffffffu) | ((hash32(j)%'''+str(limit)+''')<<24);
    }
'''
if __name__=='__main__':
    if 'run' in sys.argv:run(sys.argv[2],'reverse' in sys.argv,8192,12,counts(int(sys.argv[3])),modes=extra_modes+['adaptive12'])
    if 'check' in sys.argv:
        for p in sys.argv[2:]:audit([p+'-fwd',p+'-rev'],'slice-'+p+'.csv')
