"""Narrow scalar read selector. Only execute byte-for-byte standalone MSL donor programs."""
from lane_live import *
from typing import NamedTuple
class Read(NamedTuple):
    destination:int
    index:int
    mode:int
def scalar14(b):
    if len(b)!=14 or b[0]&15!=15 or b[1:3]!=b'\x00\x03':return
    if b[3]&1 or b[3]>12:return
    if b[4]!=24 or b[5] not in (2,34) or b[6:]!=bytes.fromhex('10c0410080000000'):return
    return Read(b[0]>>4,b[3]>>1,b[5])
def writes(b):
    assert len(b)==12
    result={}
    for k in range(0,12,4):
        d,v,kind,mode=b[k:k+4]
        assert d&15==12 and 160<=v<=162 and kind==16 and mode in (6,38)
        result['xyz'[v-160]]=d>>4
    assert len(set(result.values()))==3
    return result
def single(e):
    b=sections(e)['main']
    pc,q=next((i,z) for i in range(0,len(b),2) if (z:=scalar14(b[i:i+14])))
    return b,pc,q
def analyze(task):
    rows=[]
    for e in [*initial(),*guarded()]:
        if e.name.startswith('xyz'):
            if not e.name.endswith('-1-0'):continue
            _,order,c,_,_=e.name.split('-')
            b,pos,r=single(e)
            assert pos==4 and b[0]&15==12 and b[1]==160+'xyz'.index(c)
            assert r.index==b[0]>>4==order.index(c) and r.mode==34
        else:
            _,kind,order,c=e.name.split('-')
            b,pos,r=single(e)
            assert r.index==writes(b[:12])[c] and r.mode==2
        assert r.destination==order.index('v')
        rows.append([e.name,pos,b[pos:pos+14].hex(),*r])
    save(logs/'grid-scalar.csv','name offset raw dest index mode',rows,task)
def swaps(task):
    rows=[]
    for e in guarded():
        when,kind,order,c=e.name.split('-')
        b,pos,r=single(e)
        for axis in 'xyz':
            if axis==c:continue
            y=live(axis,order,when)
            k=pos+3
            expected=b[:k]+bytes([2*writes(b[:12])[axis]])+b[k+1:]
            assert scalar14(expected[pos:pos+14])==Read(r.destination,writes(b[:12])[axis],2)
            rows.append(substitute(task,'grid',e,y,'main',b,expected,['main','__TEXT']))
    save(logs/'grid-index-swaps.csv',spec,rows,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    analyze(task);swaps(task)
