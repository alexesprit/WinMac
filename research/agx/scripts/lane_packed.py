"""Test independent selector hypotheses with a fixed consumer suffix of 41 20 80 00 00 00."""
from lane_chain import *
def candidate(e):
    b=sections(e)['main'];(pos,x),(pc,y)=windows(b)
    assert pc==pos+8 and x[4]==120 and x[5] in (42,10,14) and x[6:]==b'\x10\x00'
    _,ofs,order,c=e.name.split('-')
    value=(x[0]>>4)+'xyzw'.index(c)
    destination=order.index('v')
    assert y[0]>>4==destination and y[3]==value*2
    assert y[4:]==bytes([24,6 if c=='w' and value!=destination else 2,16,192])
    assert b[pc+8:pc+14]==bytes.fromhex('412080000000')
    return b,pc,x[0]>>4
def projected(task):
    rows=[]
    for e in vectors():
        b,pc,loc=candidate(e)
        _,ofs,order,c=e.name.split('-')
        for t in 'xyzw':
            if t==c or 'w' in (c,t) and order!='xyzv':continue
            y=packed(t,order,int(ofs));p=pc+3
            desired=b[:p]+bytes([2*(loc+'xyzw'.index(t))])+b[p+1:]
            rows.append(replace_chase(task,'dependent',e,y,'main',b,desired,['main','__TEXT']))
    save(logs/'grid-packed-swaps.csv',spec,rows,task)
def series(task):
    rows=[]
    for e in singles():
        _,start,n,pad=e.name.split('-')
        b=sections(e)['main'];stages=windows(b)
        assert len(stages)==int(n)
        for i,(pos,x) in enumerate(stages):
            k=len(stages)-i-1;stop=pos+8
            assert x[0]==15 and x[4]==24 and x[6]==16
            if i:
                assert x[3:]==bytes.fromhex('00180210c0')
                if k:assert b[stop:stop+2]==bytes.fromhex('0020') and stages[i+1][0]==stop+2
                else:assert b[stop:stop+6]==bytes.fromhex('412080000000')
            elif k:assert x[7]==64 and stages[1][0]==stop
            else:assert b[stop:stop+6]==bytes.fromhex('410080000000')
        rows.append([e.name,n,pad,len(b),len(stages),json.dumps([i for i,_ in stages])])
    save(logs/'grid-chain-count.csv','name reads padded main found offsets',rows,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    series(task);projected(task)
