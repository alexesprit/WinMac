"""Recognize two local FP32 layouts and variable-length FP16 regions.
This is a matcher on even offsets, not an instruction-length decoder.
Only the associated probe prefix/ABI can assign logical x, y and z.
"""
from pathlib import Path
from dataclasses import dataclass
import sys

@dataclass(frozen=True)
class Region:
    offset:int
    length:int
    form:str
    terms:tuple
    signs:int
    prep:int
    def expr(self):
        x,y,z=self.terms
        return tuple(sorted((x,y))),z,self.signs

def following(b,i,tag,displaced):
    # The next six bytes changed predictably when moving only the output store.
    p=b[i:i+6]
    if len(p)!=6:return False
    if not displaced:return p==bytes([tag,0,4,26,37,0])
    return p[0]==tag and p[1]<4 and p[2]==4 and p[3] in (26,58) and p[4:]==b'\x25\x00'
def read(b,i,displaced):
    p=b[i:i+16]
    if len(p)<16:return
    mask=bytes.fromhex('00 02 20 f0 00 00 00 00 80 ff 00 00 fe 00 00 40')
    key=bytes(v&~m for v,m in zip(p,mask)).hex()
    layouts={'2900070a2020a3023800a00000080080':('f',[0,2,4],0x37),
             '2900070a2020a3021800800000000080':('fs',[1,2,3],0x27)}
    if key in layouts:
        shape,slots,end=layouts[key]
        if not following(b,i+16,end,displaced):return
        values=((p[3]>>4)*2+((p[1]>>1)&1),(p[9]<<1)+(p[8]>>7),p[12]>>1)
        if any(x not in slots for x in values):return
        return Region(i,16,shape,tuple(slots.index(k) for k in values),int(bool(p[2]&32))+2*bool(p[15]&64),i)
    if b[i:i+24]==bytes.fromhex('390204182a30a00a8406420021053c81002211033c810042'):
        form='h'
        alloc={6:0,4:1,2:2}
        start=i+24
        acc=2
    elif p[0]==0x29 and p[1] in (0,2) and p[2]==4 and p[3] in (8,24) and p[4:12]==bytes.fromhex('2a30a00280064200'):
        first=(p[3]>>4)*2+((p[1]>>1)&1)
        if first not in (1,2,3):return
        form='hs'
        alloc={0:first-1}
        start=i+12
        acc=0
        if b[start:start+6] in (bytes.fromhex('010534810422'),bytes.fromhex('010734810422')):
            alloc[1]=(b[start+1]>>1)-1
            start+=6
            if b[start:start+6]==bytes.fromhex('510734810042'):
                alloc[10]=2
                start+=6
        if sorted(set(alloc.values()))!=list(alloc.values()):return
    else:return
    p=b[start:start+8]
    if len(p)<8 or p[0]!=(acc<<3):return
    neg=0
    if p[2]==26 or p[2]==27:
        x,y,z=(p[1],p[3],acc) if p[2]==26 else (p[1],acc,p[3])
        length=4
    elif p[2]==30 and p[4] in (128,129,145):
        x,y,z=p[1],p[3],p[5]
        length=6 if p[4]==128 else 8
        if length==8:
            if p[6]!=0 or p[7] not in (0,8):return
            neg=int(bool(p[7]&8))+2*bool(p[4]&16)
    else:return
    if any(r not in alloc for r in (x,y,z)):return
    if not following(b,start+length,0x27,displaced):return
    return Region(start,length,form,tuple(alloc[k] for k in (x,y,z)),neg,i)
def regions(b,displaced=True):
    for i in range(0,len(b)-16,2):
        if b[i] in (0x29,0x39):
            p=read(b,i,displaced)
            if p:yield p
if __name__=='__main__':
    for p in sys.argv[1:]:
        for r in regions(Path(p).read_bytes()):print(p,r)
