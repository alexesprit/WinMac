"""Even-offset G17S templates. Report candidates only. Does not advance a disassembler."""
import sys
from pathlib import Path
ops={0xa0:'and',0xa1:'or',0xa2:'xor',0xa3:'sum',0xa6:'min',0xa7:'max'}
barrier=bytes.fromhex('275100060000')
def regions(b):
    for off in range(0,len(b),2):
        p=b[off:off+10]
        if p[:6]==barrier:yield off,6,'tg-barrier'
        if len(p)!=10:continue
        if p[:6]==bytes.fromhex('3782040a2380') and p[6] in (0xa3,0xa7) and p[7:]==bytes.fromhex('0a0002'):
            yield off,10,'reduce-'+ops[p[6]]
        if p[:8]==bytes.fromhex('330406003a28a312') and p[8] in (0x44,0x84) and p[9]==0x80:
            yield off,10,'xor-mask-'+str(p[8]>>6)
        if p[:6]==bytes.fromhex('2700040a2780') and p[7:]==b'\x02\x00\x02' and p[6] in ops:
            yield off,10,'reduce-'+ops[p[6]]
        if p==bytes.fromhex('2700040a2780a3020000'):yield off,10,'exclusive-sum'
        if p[:8]==bytes.fromhex('2700211a2000a802') and int.from_bytes(p[8:],'little')&0xf83f==0x38:
            yield off,10,'lane-'+str((int.from_bytes(p[8:],'little')>>6)&31)
        if p[:5]==bytes.fromhex('230406003a') and p[5] in (0x28,0x68) and p[6:8]==b'\xa3\x12' and int.from_bytes(p[8:],'little')&0xf83f==0x8004:
            yield off,10,'xor-mask-'+str((int.from_bytes(p[8:],'little')>>6)&31)
if __name__=='__main__':
    from collections import Counter
    for path in sys.argv[1:]:
        print(path,dict(Counter(k for i,n,k in regions(Path(path).read_bytes()))))
