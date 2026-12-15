"""Predict only the conversion layouts observed in the signed three-source probe.
Widths bound controlled regions. No alignment inference outside the matched bytes.
"""
from dataclasses import dataclass
from pathlib import Path
@dataclass(frozen=True)
class View:
    index:int
    width:int
    operation:str
    slot:int
    flags:int
    saved:bool
def read(b,i):
    x=b[i:i+24]
    if len(x)<12:return
    special=x[0] in (0x2b,0x3b)
    if x[0] not in (0x29,0x39) and not special:return
    live=not x[8]&4
    slot=(x[1]>>1)&1 | (x[5 if special else 3]>>(5 if special else 3))&2
    s=2*(slot&1);hi=slot>>1
    if not live and (not special and x[3]&15==10):
        if slot!=0:return
    if live and (not slot or x[0]&0x10):return
    widen=not special and x[3]&15==10
    if widen:
        flags=(x[9]>>6)&2 | (x[11]>>2)&1
        mask=bytes([0x29,s|(x[1]&1),4,10+16*hi,0x22,0x20,0xa4,2,0x80 if live else 0x84,
                    6+((flags&2)<<6),0x40,(flags&1)<<2])
        if x[:12]==mask:return View(i,12,'u' if x[1]&1 else 'l',slot,flags,live)
        return
    if not live and slot!=int(bool(x[0]&16)):return
    if special and len(x)<16:return
    narrow=bool(x[0]&16) if not live else (not x[12]&32 if special else x[4]==34)
    if special:
        flags=1 if x[5]&8 else 2
        p=bytes([x[0],s,6,128,58,48+64*hi+8*(flags==1),161,2,0 if live else 4,130,
                 17 if x[0]&16 else 1,3 if x[0]&16 else 1,28 if x[0]&16 or live and narrow else 60,129,0,2])
    else:
        flags=0
        if x[4]==42 and x[12:14]!=b'\x09\x00':
            flags=3
            narrow=x[12:13]!=b'\x21'
        p=bytes([x[0],s,4,8+16*hi,42 if not narrow or flags else 34,48,160,2,128 if live else 132,6,66,0])
    if flags==3:
        if not narrow:p+=bytes.fromhex('2100040a2220a40284864004')
        else:p+=bytes.fromhex('200004022220a00284a6' if live else '300204022220a00284a6')
    elif not narrow:p+=bytes.fromhex('09001c810002')
    if x[:len(p)]==p:return View(i,len(p),'n' if narrow else 'r',slot,flags,live)
def view(b):
    return [v for i in range(0,len(b)-11,2) if (v:=read(b,i))]
