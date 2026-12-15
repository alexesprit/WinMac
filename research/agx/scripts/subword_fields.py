"""Freeze tested address layouts independently of alternate compiler outputs."""
from subword import *
from collections import Counter
HWRITE=(24,)+WRITE[:10]
HREAD=(8,)+READ[:10]
def hbits(st):return HWRITE if st else HREAD
def decode16(span,st):
    assert len(span)==8
    v=int.from_bytes(span,'little')
    return sum(((v>>j)&1)<<b for b,j in enumerate(hbits(st)))
def fixed(k,store,typ):
    assert 0<=k<=1023
    if typ=='ushort':
        base=bytes.fromhex('2b0007102600a002' if store else '348021002d07a002')
        value=pack(base,hbits(store),k+2)
        assert decode16(value,store)==k+2
        return 0,(190 if store else 154),value
    # Nonzero index: the fixed context of the first group differs from k=0.
    assert typ=='uchar' and k>0
    value=0x2400a012 if store else 0x0400a012
    value|=(k&255)<<5
    if k>255:value|=1<<16|(k>>8)<<56
    return (508 if k>255 else 1),(202 if store else 166),value.to_bytes(8 if k>255 else 4,'little')
def predict16(k,st,size,t):
    assert size==1024
    ref,pc,window=fixed(k,st,t)
    refname=access(ref,st,size,t)[0]
    raw=(m/(refname+'.bin')).read_bytes()
    assert raw[pc:pc+len(window)]==fixed(ref,st,t)[2]
    return refname,pc,window,raw[:pc]+window+raw[pc+len(window):]
def stage(mode):
    data=[];drops=[]
    for group in ('half','byte','held'):
        for spec in cases(group):
            key=access(*spec)[0]
            if spec[-1]=='uchar' and not spec[0]:continue
            ref,at,w0,buf=predict16(*spec)
            f=m/(key+'.bin')
            if group!='held' or mode!='freeze':
                actual=f.read_bytes()
                if actual!=buf:drops.append([key,len(buf),len(actual)])
            data.append([key,group,ref,at,w0.hex(),len(buf),hashlib.sha256(buf).hexdigest()])
    out=sub/'forecast.csv'
    assert mode in ('freeze','audit')
    if mode=='freeze':assert not out.exists()
    save(out,'key group ref offset replacement bytes sha256',data,'run' if mode=='freeze' else 'audit')
    print(mode,Counter(q[1] for q in data),len(drops),'misses',drops[:10])
    assert not drops
if __name__=='__main__':stage(sys.argv[1])
