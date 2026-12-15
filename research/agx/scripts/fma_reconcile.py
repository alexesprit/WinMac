"""Reconcile sign changes across both iterations of the unrolled AIR.
Compare whole mains as data only. Never write or load a reconstructed archive.
"""
from fma_repeat import *
from distance import offsets
key='stock-exact-tile2'
def held():
    for j in range(6):yield f'bit{j}',[i for i in range(64) if i>>j&1]
    for j in range(1,6):yield f'carry{j}',[8,25,36,41,61][:j]+[1,11,12,45,50]
    yield 'hold',[i for i in range(64) if (i*3+i*i)%11<4]

def compare(b,t,operations,after=2):
    # Each operation is one byte xor and an optional extension 2 bytes later.
    expected=bytearray(b)
    extra={p+after:ext for p,bit,ext in operations if ext}
    assert len(set(p for p,*_ in operations))==len(operations)
    for p,bit,_ in operations:expected[p]^=bit
    for i in sorted(extra,reverse=True):expected[i:i]=extra[i]
    move=lambda p:p+sum(len(ext) for at,ext in extra.items() if at<=p)
    shifted=0
    edges=list(offsets(b))
    assert [(move(i),move(j)) for i,j in edges]==list(offsets(t))
    for i,j in edges:
        u=move(i)
        if move(j)-u!=j-i:
            # distance is injective in the variable fields. Require the same
            # layout, the exact adjusted distance, and original fixed bits.
            assert b[i]&127==t[u]&127 and b[i+3]&239==t[u+3]&239
            expected[u:u+10]=t[u:u+10]
            shifted+=1
    assert expected==t,(len(expected),len(t),diffs(expected,t)[:4])
    return shifted

def single(b,t):
    if len(b)==len(t):
        ix=diffs(b,t); assert len(ix)==2
        ops=[(p,b[p]^t[p],b'') for p in ix]
        assert sorted(x for _,x,_ in ops) in ([16,16],[16,64])
    else:
        assert len(t)==len(b)+4
        # Find a unique unextended-to-extended change. One sign bit in
        # the other iteration and displaced branches explain the remainder.
        candidates=[]
        covered={pc+d for pc,target in offsets(b) for d in range(10)}
        for at in range(4,len(b),2):
            if not (t[at]==0x91 and t[at+2:at+4]==bytes(2) and b[at-2]^t[at-2]==4):continue
            aligned=t[:at]+t[at+4:]
            ix=set(diffs(b,aligned))-covered-{at-2}
            if len(ix)==1 and b[next(iter(ix))]^aligned[next(iter(ix))]==16:
                assert b[at-4]&7==1 and b[at-2]&7==2 and b[at-4]>>3==t[at+1]&31
                candidates.append(sorted([(at-2,4,t[at:at+4]),(ix.pop(),16,b'')]))
        ops,=candidates
    changed=compare(b,t,ops)
    assert changed==(3 if len(t)>len(b) else 0)
    return ops

def reconcile(checkheld):
    b=bins(key,'original')
    bysite={i:single(b,bins(key,f's{i:02}')) for i in range(64)}
    groups=[('all',range(64))]
    if checkheld:groups+=list(held())
    count=Counter()
    with (raw/'fma-mapped.csv').open('w') as fp:
        log=csv.writer(fp);log.writerow('site copy position bit extension'.split())
        for i,ops in bysite.items():
            for c,(p,x,ext) in enumerate(ops):
                count[x]+=1
                log.writerow([i,c,p,x.bit_length()-1,ext.hex()])
    print('sign-related masks',count)
    assert count=={16:122,4:5,64:1}
    with (raw/'fma-distance.csv').open('w') as fp:
        log=csv.writer(fp);log.writerow('test sites growth shifted exact'.split())
        for tag,ss in groups:
            t=bins(key,tag)
            ops=[op for i in ss for op in bysite[i]]
            shifted=compare(b,t,ops)
            log.writerow([tag,len(ss),len(t)-len(b),shifted,True])
            print(tag,len(ss),len(t)-len(b),shifted)
if __name__=='__main__':
    for tag,ss in held():
        if 'build' in sys.argv:build_one(key,tag,ss)
        if 'archive' in sys.argv:archive_one(key,tag)
    if 'check' in sys.argv:reconcile('pilot' not in sys.argv)
