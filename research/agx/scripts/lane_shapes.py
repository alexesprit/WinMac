"""Predict scalar grouping conservatively. Test direct vector index changes independently."""
from lane_width import *
import math
def partition(n,step,bias):
    alignment=math.gcd(4,step)
    parts=[]
    while n>0:
        size=min(n,alignment-bias%alignment)
        parts.append(size)
        bias+=size;n-=size
    return parts
def new_shapes():
    for st in [1,2,3,4,6,8,12,14,16,32]:
        for bias in [396,397,398,399,400,401,403,404,424]:
            if (st,bias) in ((1,397),(4,397),(4,400)):continue
            yield gather(4,st,bias)
    for n in (2,3,4):
        for st,bias in ((8,17),(20,18),(9,511),(10,253),(4,1023),(4,4105),(4,8192),(4,8195),(8,15357)):
            yield gather(n,st,bias)
def count(b):
    assert len(b)==8 and b[0]&15==15 and b[1:3]==bytes([0,3])
    assert b[3]&1==0 and b[4]&159==24 and b[6]==16
    return 1+((b[4]>>5)&3)
def check(task):
    rows=[]
    for e in [*panel(),*new_shapes(),*training_set()]:
        parts=e.name.split('-')
        if len(parts)==3:
            tag,step,bias=parts
            if tag[:2]!='ds' or step=='0':continue
            n=int(tag[-1])
        else:
            _,kind,n,step,bias,axis=parts
            if kind!='s':continue
            n=int(n)
        expected=partition(n,int(step),int(bias))
        b=sections(e)['main'];seq=windows(b)
        actual=[count(x) for _,x in seq]
        rows.append([e.name,n,step,bias,json.dumps(expected),json.dumps(actual),int(actual==expected),' '.join(v.hex() for _,v in seq)])
    save(logs/'grid-fit.csv','name n stride start expected observed exact candidates',rows,task)
    print('width fits',Counter(x[6] for x in rows))
def selectors(task):
    results=[]
    for e in training_set():
        _,kind,n,st,bias,c=e.name.split('-')
        if kind!='v':continue
        b=sections(e)['main'];(pos,w),=windows(b)
        reg=writes(b[:12])
        assert count(w)==int(st)
        assert w[3]==2*reg[c] and w[7]=={1:192,2:224,4:128}[int(st)]
        for t in 'xyz':
            if c==t or st=='2' and 'x' in (c,t):continue
            y=vector(t,int(n),int(st))
            k=pos+3
            projected=b[:k]+bytes([2*reg[t]])+b[k+1:]
            results.append(substitute(task,'wide',e,y,'main',b,projected,['main','__TEXT']))
    save(logs/'grid-typed-swaps.csv',spec,results,task)
if __name__=='__main__':
    task,*actions=sys.argv[1:]
    assert task in ('run','audit')
    for a in actions:
        if a=='hold':generate(task,'grid-hold',new_shapes())
        elif a=='fit':check(task)
        elif a=='typed':selectors(task)
        else:raise ValueError(a)
