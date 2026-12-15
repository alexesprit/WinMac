"""Exactly the controlled int read and write layouts. Bases include register assignments."""
from private import *
import re
READ=(9,27,28,25,30,31,29,49,62,36,39)
WRITE=(4,59,60,7,61,23,19,20,62,35,36)
SHORT=tuple(range(9,15))
def layout(write,length):
    return WRITE if write else SHORT if length==4 else READ
def pack(base,place,v):
    assert 0<=v<(1<<len(place))
    u=int.from_bytes(base,'little')
    for bit,pos in enumerate(place):
        assert (u>>pos)&1==0
        u|=((v>>bit)&1)<<pos
    return u.to_bytes(len(base),'little')
def decode_slot(buf,write):
    assert len(buf) in ([8] if write else [4,8])
    x=int.from_bytes(buf,'little')
    return sum(((x>>p)&1)<<b for b,p in enumerate(layout(write,len(buf))))
def encode(k,write,count):
    assert 0<=k<count<=1024
    if write:
        assert count in [128,1024]
        base='2b0207082680a402' if count==128 else '2b0207102680a402'
    else:base='1c8008e7' if k<63 else '348021002707a002'
    x=bytes.fromhex(base)
    encoded=pack(x,layout(write,len(x)),k+1)
    assert decode_slot(encoded,write)==k+1
    return encoded
def split(key):
    st,num,k=re.fullmatch(r'idx-(r|w)-uint-(\d+)-k(\d+)',key).groups()
    return int(k),st=='w',int(num)
def program(k,st,num):return (m/(access(k,st,num)[0]+'.bin')).read_bytes()
def predict(key):
    k,st,num=split(key)
    ref=program(0,st,num)
    v=encode(0,st,num)
    assert ref.count(v)==1
    u=encode(k,st,num)
    return ref.replace(v,u),ref.index(v),u
def forecast(mode):
    rows0=[]
    for group in ['sample','powers','test']:
        for key,s,f in sets(group):
            code,pos,window=predict(key)
            h=hashlib.sha256(code).hexdigest()
            if group!='test' or mode!='predict':assert (m/(key+'.bin')).read_bytes()==code,key
            rows0.append([key,group,pos,len(window),window.hex(),len(code),h])
    save(n/'idx-predictions.csv','key group begin length window bytes main',rows0,'run' if mode=='predict' else 'audit')
    print(collections.Counter(q[1] for q in rows0))
if __name__=='__main__':forecast(sys.argv[1])
