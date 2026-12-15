"""Replace only the two high bits selecting the four main switch arms."""
from slice_extra import *
from slice_check import check as audit
mixed='''
    for(unsigned j=0;j<248;j++) {
        uint32_t *field=(uint32_t*)t.contents+j*128+6;
        *field=(*field&0x3fffffffu) | ((j&3)<<30);
    }
'''
if __name__=='__main__':
    if 'run' in sys.argv:
        run(sys.argv[2],'reverse' in sys.argv,8192,12,mixed,modes=extra_modes+['adaptive12'])
    if 'check' in sys.argv:
        audit(['mix-fwd','mix-rev'],'slice-mix.csv')
