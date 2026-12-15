"""Test a second prefix form on previously unseen offsets and both sides of its boundary."""
from mem_swap import *
def encoding(x):
    assert 8192<=x<16384
    unit=(4,1,2,1)[x%4]
    y=x//unit
    return [(2,3|((y>>9&1)<<4)),(3,y&254),(6,y&1),(7,{1:192,2:224,4:128}[unit]),
            (8,65|((y>>8&1)<<4)),(10,128|((y>>9)&30))]
def forecast(z,x):
    p=bytearray(prefix(z))
    assert decode_window(p[12:26])==(int(z.name[2]),0)
    for j,t in encoding(x):p[12+j]=t
    return bytes(p)
def parse_far(t):
    if len(t)!=14 or t[:2]!=b'\x0f\0' or t[2]&239!=3 or t[3]&1:return
    if t[4] not in (128,160,192,224) or t[5]!=(68 if t[4]==128 else 76):return
    if t[6]&254 or t[8]&239!=65 or t[9] or t[10]&225!=128 or t[11:]!=bytes(3):return
    unit={192:1,224:2,128:4}.get(t[7])
    if not unit:return
    y=t[6]|t[3]|((t[8]&16)<<4)|((t[2]&16)<<5)|((t[10]&30)<<9)
    x=y*unit
    if 8192<=x<16384 and all(t[j]==v for j,v in encoding(x)):
        return (t[4]>>5)-3,x
def cases():
    # Include one canonical value per relevant bit transition on all three scales.
    for j,i in enumerate([8194,8195,8196,8241,8449,8705,8961,9217,9987,10242,10244,11265,11268,
                          11642,12411,13788,14086,14338,14923,15121,15126,15231,15820,16379]):
        yield gather(1+j%4,0,i)
def examine(task):
    pool=[gather(1,0,8192),*[e for e in examples() if e.name.startswith('d') and int(e.name.split('-')[-1])>=8192]]
    data=[]
    for group,items in [('basis',pool),('new',list(cases()))]:
        for e in items:
            tag,_,i=e.name.split('-');i=int(i);n=int(tag[2])
            z=gather(n,0,0)
            q=forecast(z,i);p=prefix(e)
            ok=q==p
            if not ok:print('miss',e.name,q[12:26].hex(),p[12:26].hex())
            assert (parse_far(p[12:26])==(n,i))==ok
            data.append([group,e.name,n,i,sha(q),sha(p),int(ok),p[12:26].hex()])
    save(logs/'far-check.csv','group name width word guess actual matched bytes',data,task)
    print(Counter((z[0],z[6]) for z in data))
def test(task):
    data=[]
    for e in cases():
        tag,_,x=e.name.split('-');x=int(x);n=int(tag[-1])
        z=gather(n,0,0);q=forecast(z,x)
        if q!=prefix(e):continue
        assert parse_far(q[12:26])==(n,x)
        data.append(exchange(task,'far',z,e,'prefix',prefix(z),q,['prefix','__TEXT']))
    assert data
    save(logs/'patched-far.csv',spec,data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for action in steps:
        if action=='compile':generate(task,'far',cases())
        elif action=='predict':examine(task)
        elif action=='test':test(task)
        else:raise ValueError(action)
