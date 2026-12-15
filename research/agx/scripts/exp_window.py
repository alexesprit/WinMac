"""10-byte empirical G17S windows. A match labels one selector, not 5 opcodes.
Fit on compile-time log/exp controls from 131 RT hashes and the synthetic vec4s.
"""
import re
# The varied prefix and suffix encode aspects of placement we have not
# identified. Keep class membership conservative at each observed position.
selectors=re.compile(b'[\xa4\xa5]')
def plausible(p):
    return (len(p)==10 and p[0]&0x77 in (0x27,0x37,0x47,0x57)
            and p[1] in (0,2,4,0x40,0x42,0x80,0x82)
            and p[2] in (4,12,28,0x84,0x8c,0x94,0x9c)
            and p[3]&7==2 and p[4]&0xf7 in (0x22,0x42)
            and (p[5]<8 or p[5]&0x8f==0)
            and p[6] in (0xa4,0xa5) and p[7]&0x87==2
            and p[8]&0xdc==0x10 and p[9] in (0,16,128))
def scan(data):
    for token in selectors.finditer(data):
        off=token.start()
        if off%2==0 and off>=6 and plausible(data[off-6:off+4]):
            yield off,('exp2' if data[off]==165 else 'log2')

