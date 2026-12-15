"""Decode and replace the 32 value bits at an already anchored G17S site.

Only the explicitly tested store kernels establish immediate semantics here.
An external relocation is a distinct source of evidence. Never auto-patch it.
"""
from literal_basis import *
positions=(*range(8,15),*range(33,37),42,43,*range(48,60),*range(25,32))
mask=sum(1<<i for i in positions)
anchors={'mov':16,'two':4,'pair':40}
def encode(v):
    assert 0<=v<1<<32
    return sum(((v>>i)&1)<<pos for i,pos in enumerate(positions))
def decode(word):
    return sum(((word>>pos)&1)<<i for i,pos in enumerate(positions))
def readword(b,pc):
    assert pc>=0 and pc%2==0 and pc+8<=len(b)
    return int.from_bytes(b[pc:pc+8],'little')
def substitute(b,pc,v,known):
    word=readword(b,pc)
    assert word&~mask==known
    return b[:pc]+(known|encode(v)).to_bytes(8,'little')+b[pc+8:]
def field(op):
    pc=anchors[op];ref=from_case(op,seed)['main']
    word=readword(ref,pc)
    fixed=word&~mask
    assert decode(word)==seed and fixed==(0x2801c if op=='mov' else 0x2800c)
    return fixed
def trial():
    for k in [0x80000001,0x01010101,0xa5a55a5a,0x7fffffff,0xaaeeccbb,0x01020304,
              0x4029999a,0x8000ffff,0x44214321,0xF00FEB35,0x6789abcd,0x99900009]:
        for op in anchors:yield op,k
def forecast(task):
    r=derive('audit')
    assert r==[[v] for v in positions]
    rows0=[]
    for o,k in trial():
        pc=anchors[o]
        b=from_case(o,seed)['main']
        alt=substitute(b,pc,k,field(o))
        assert readword(alt,pc)&mask==encode(k) and decode(readword(alt,pc))==k
        rows0.append([o,k,pc,alt[pc:pc+8].hex(),digest(alt),digest(program(o,k)[1])])
    save(reports/'predict.csv','op value pc window main result',rows0,task)
def execute_sub(task,o,k,pc,alt,obligation):
    k0=label(o,seed);key='via-'+label(o,k);p=cases/(key+'.archive')
    original=(cases/(k0+'.archive')).read_bytes()
    b=from_case(o,seed)['main']
    assert len(b)==len(alt) and b!=alt and original.count(b)==1
    assert (readword(alt,pc)^readword(b,pc))&~mask==0
    assert decode(readword(alt,pc))==k
    want=original.replace(b,alt)
    if task=='run' and not p.exists():p.write_bytes(want)
    assert p.read_bytes()==want
    status,out,log=execute(task,key,[cases/(k0+'.metal'),'test','0',p,'load'],reports,a/'probe')
    assert not status,log[:320]
    ref=program(o,k)[1]
    assert digest(ref)==obligation
    check(out,ref,key)
    return sha(p),digest(out)
def verify(task):
    data=[]
    for row in rows(reports/'predict.csv'):
        o,k,pc=row['op'],int(row['value']),int(row['pc'])
        z=from_case(o,k);alt=z['main']
        matches=digest(alt)==row['main']
        tested=('', '')
        if matches:
            assert alt[pc:pc+8].hex()==row['window']
            tested=execute_sub(task,o,k,pc,alt,row['result'])
        data.append([o,k,len(alt),int(matches),digest(alt),*tested])
        print(o,hex(k),len(alt),int(matches),flush=True)
    save(reports/'predictions-checked.csv','op value bytes match actual archive output',data,task)
    print(Counter((r[0],r[3]) for r in data))
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:
        if step=='predict':forecast(task)
        elif step=='held':process(task,'held',trial())
        elif step=='verify':verify(task)
        else:raise ValueError(step)
