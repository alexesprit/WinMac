"""G17S compact windows seen on a directly bound, slot-zero uint input.

An 8-byte candidate is the stable part. Neither its start nor the optional following
bytes establish instruction boundaries outside these controlled experiments.
"""
import argparse,json
from pathlib import Path
from typing import NamedTuple

class Window(NamedTuple):
    offset:int
    destination:int
    index:int
    width:int
    form:str
    suffix:str

# The tuple is (byte 4, byte 5, byte 7). Ignore untested combinations.
shapes=set()
for code,modes in [(24,(2,6,34)),(56,(10,14)),(88,(10,)),(120,(10,))]:
    for mode in modes:
        for last in (64,192):shapes.add((code,mode,last))
shapes.remove((56,14,64))
shapes.remove((120,10,64))
shapes.update([(56,10,224),(56,14,224),(120,10,128),(120,42,0),(120,14,0),(120,10,0)])

def candidate(data,pc):
    if pc<0 or pc%2 or pc+8>len(data):return
    d,slot,op,idx,code,mode,fmt,last=data[pc:pc+8]
    if (d&15,slot,op,idx&1,fmt)!=(15,0,3,0,16) or d>95 or idx>14:return
    if (code,mode,last) not in shapes:return
    tail=''
    if last&128:
        if data[pc+8:pc+10]==bytes.fromhex('0020') and (code,mode,last)==(24,2,192):
            tail='0020'
        else:
            t=data[pc+8:pc+14]
            if t==bytes.fromhex('410080000000'):tail=t.hex()
            elif t==bytes.fromhex('412080000000') and (code,mode,last) in [(24,2,192),(24,6,192)]:tail=t.hex()
            else:return
    return Window(pc,d>>4,idx>>1,(code>>5)+1,data[pc:pc+8].hex(),tail)
def scan(data):
    for pc in range(0,len(data),2):
        rec=candidate(data,pc)
        if rec:yield rec
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('main',type=Path)
    for rec in scan(parser.parse_args().main.read_bytes()):print(json.dumps(rec._asdict()))
