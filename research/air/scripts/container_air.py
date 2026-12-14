"""Restricted to single-function MTLB with one wrapped bitcode section."""
from pathlib import Path
import hashlib,struct
def get(b,p):return struct.unpack_from('<Q',b,p)[0]
def put(b,p,n):struct.pack_into('<Q',b,p,n)
def unwrap(b):
    assert b[:4]==b'MTLB' and get(b,16)==len(b) and b[88:92]==bytes([1,0,0,0])
    p,n=get(b,72),get(b,80)
    assert b[p:p+4]==bytes.fromhex('dec0170b') and b[p+20:p+24]==b'BC\xc0\xde'
    h=b.index(b'HASH\x20\0',88,p)+6
    assert b[h:h+32]==hashlib.sha256(b[p:p+n]).digest()
    assert get(b,b.index(b'MDSZ\x08\0',88,p)+6)==n
    size=struct.unpack_from('<I',b,p+12)[0]
    assert 20+size<=n
    return b[p+20:p+20+size]
def pack(b,bc):
    unwrap(b)
    p,n=get(b,72),get(b,80)
    assert bc[:4]==b'BC\xc0\xde'
    w=b[p:p+12]+struct.pack('<I',len(bc))+b[p+16:p+20]+bc
    w+=bytes(-len(w)%16)
    d=bytearray(b[:p]+w+b[p+n:])
    put(d,16,len(d));put(d,80,len(w));put(d,d.index(b'MDSZ',88,p)+6,len(w))
    if b'RLST' in b[88:p]:
        r=d.index(b'RLST',88,p)+6
        assert get(d,r)==p+n
        put(d,r,p+len(w))
    else:assert p+n==len(b)
    h=d.index(b'HASH',88,p)+6
    d[h:h+32]=hashlib.sha256(w).digest()
    if b'UUID' in b[88:p]:
        u=d.index(b'UUID',88,p)+6
        d[u:u+16]=hashlib.sha256(bc).digest()[:16]
    assert unwrap(d)==bc
    return d
