"""Narrow 18-byte families only. Direct index is a selector, not a binding slot."""
from typing import NamedTuple
class Window(NamedTuple):
    pc:int
    code:bytes
    @property
    def direct(self):
        x=self.code
        if x[11]&16 or x[10]&~4 or x[9]!=128 or x[8]&~25:return None
        return (x[8]&24)+4*(x[3]&1)+2*(x[8]&1)+((x[10]>>2)&1)
    @property
    def uniform(self):
        x=self.code
        if not x[11]&16 or x[10]&~3!=0x60 or x[8]&~56 or x[9]&~1!=128:return None
        return ((x[9]&1)<<6)|((x[10]&3)<<4)|((x[8]&56)>>2)|(x[3]&1)
    def set_uniform(self,k):
        assert self.uniform is not None and 0<=k<128
        x=bytearray(self.code)
        x[3]=(x[3]&254)|(k&1)
        x[8]=(k&14)<<2
        x[9]=128|(k>>6)
        x[10]=96|((k>>4)&3)
        return bytes(x)
    @property
    def dim(self):
        x=self.code
        return '3' if x[5]&16 else 'a' if not x[11]&8 else 'other'
    @property
    def dtype(self):
        x=self.code
        return 'i' if x[0]&16==0 else 'f' if x[3]&4 else 'h'
    def redirect(self,k):
        assert self.direct is not None and 0<=k<32
        x=bytearray(self.code)
        x[3]=(x[3]&254)|((k>>2)&1)
        x[8]=(x[8]&~25)|(k&24)|((k>>1)&1)
        x[10]=(x[10]&~4)|((k&1)<<2)
        return bytes(x)
def stores(b,allow81=True):
    for i in range(0,len(b)-17,2):
        if b[i]&0xe7!=0x25 or b[i+4]!=0x24 or b[i+6]!=0xa0:continue
        x=b[i:i+18]
        if (x[7]&0x7f)==2 and (x[9]==128 or (allow81 and x[9]==129)) and x[11]&0xe7==0x84 \
                and x[13]==32 and x[16:]==b'\x01\0' and x[5]&47==32:
            yield Window(i,x)
if __name__=='__main__':
    import sys
    from pathlib import Path
    for arg in sys.argv[1:]:
        for q in stores(Path(arg).read_bytes()):
            print(arg,q.pc,q.code.hex(' '),'direct selector',q.direct)
