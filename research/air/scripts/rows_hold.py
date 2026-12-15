"""Measure the frozen third-step exit on different branch arms, coefficients and counts."""
from rows_tail import *
from rows_hist import compile_host,histogram,rows
patterns={
    'inactive':'(hash32(j+17)&1u)',
    'tiny':'3u',
    'mid':'5u',
    'past':'9u',
    'rare':'(z%10u==7u ? 4u+(z/16u)%5u : (z/16u)%3u)',
    'uneven':'((unsigned[]){2u,3u,5u,6u,8u,11u,16u,24u})[(z>>16)&7u]',
}
def fresh(k):
    # Keep record boundaries, the static address proof and all other slots
    # unchanged. Vary the fields on which the loop depends independently.
    return '''
    for(unsigned j=0;j<248;j++) {
        uint32_t *entry=(uint32_t*)t.contents+j*128;
        uint32_t z=hash32(j+11473u);
        entry[6]=(entry[6]&0x3fffffffu)|((hash32(j+4967u)&3u)<<30);
        entry[15]=(entry[15]&0xffffffu)|(('''+patterns[k]+''')<<24);
        for(unsigned i=0;i<8;i++) for(unsigned c=0;c<4;c++)
            ((float*)t.contents)[j*128+40+8*i+c]=(hash32(j*32+4*i+c+352567u)&65535)/65536.f;
    }
'''
def hold(mode,k):
    label='hold-'+k;files=[label+'-'+order for order in ['fwd','rev']]
    if mode=='gpu':
        for f in files:
            print(f,flush=True)
            sr.run(f,f.endswith('-rev'),4096,12,fresh(k),modes=['union','union-middle','lane','lane-middle'])
            host(log/f)
    op='run' if mode=='gpu' else mode
    histogram(op,files[0])
    group(op,label,files,12,active=k!='inactive')
    for row in rows(log/(files[0]+'-counts.csv')):
        assert bool(int(row['steps']))==(int(row['count'])>1)
        if k=='inactive':assert int(row['count'])<2
if __name__=='__main__':
    if sys.argv[1]=='gpu':compile_host()
    for k in sys.argv[2:] or patterns:hold(sys.argv[1],k)
