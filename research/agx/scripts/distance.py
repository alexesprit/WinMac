"""Read the short-range displacement candidates observed in M5 Pro archives.

The mask tests only two observed layouts. No linear sweep, opcode claim,
executable output, or guarantee that an arbitrary matching byte string is code.
"""
from pathlib import Path
import sys

def distance(p):
    if len(p)!=10:return
    x,y,z,w,h=p[:5]
    if x&127 not in (0x3e,0x5e) or y&128 or z&21!=17 or w&239!=14 or h&224:return
    sign={bytes(5):0,bytes.fromhex('00ffc7ff7f'):-1}.get(p[5:])
    if sign is None:return
    return ((x>>7)*2 + (y&112)//4 + (z&2)*16 + (z&8)*8 + (z&224)*4 +
            (y&15)*1024 + (w&16)*1024 + h*32768 + sign*1048576)

def offsets(buf):
    for pc in range(0,len(buf)-9,2):
        d=distance(buf[pc:pc+10])
        if d is not None:yield pc,pc+d

def signature(buf):
    return [(pc,end,buf[end-4:end].hex(),buf[end:end+4].hex())
            for pc,end in offsets(buf)]

if __name__=='__main__':
    for name in sys.argv[1:]:
        b=Path(name).read_bytes()
        for pc,end,prev,nxt in signature(b):
            print(name,pc,b[pc:pc+10].hex(),end-pc,end,prev,nxt,sep=',')
