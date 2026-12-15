"""Test each packed selector bit with an unmodified constant program."""
from image_reverse import *
def guess(x,y):
    original=text(x)
    n=x.slots()
    assert n==y.slots() and x.order=='base'
    main=x.body()
    hits=list(stores(main,True))
    if len(hits)!=2*n:return
    if any(k.uniform is None for k in hits):return
    if [k.uniform for k in hits[:n]]!=[k.uniform for k in hits[n:]]:return
    b=bytearray(main)
    for k,m in enumerate(y.mapping()):
        if k!=m:
            q=hits[k]
            b[q.pc:q.pc+18]=q.set_uniform(hits[m].uniform)
    return original[:-len(main)]+bytes(b)
def verify(x,y,mode,tag):
    b=guess(x,y)
    if b is None or b!=text(y):return ['miss']
    edits=delta(text(x),b)
    assert len(edits)==2
    (p,u,v),(p1,u1,v1)=edits
    assert (u,v)==(v1,u1) and (u^v).bit_count()==1
    hits=list(stores(x.body(),True))
    i,j=map(int,y.order.split('_'))
    mask=hits[i].uniform^hits[j].uniform
    assert mask.bit_count()==1
    expected={(3,1):1,(8,8):2,(8,16):4,(8,32):8,(10,1):16,(10,2):32,(9,1):64}
    idx=p-len(b)+len(x.body())-hits[i].pc
    assert expected[idx,u^v]==mask and p1-p==hits[j].pc-hits[i].pc
    for seed in [0,1]:
        before=x.inputs(seed)[1];after=y.inputs(seed)[1]
        unit=(8 if x.shape[1]=='h' else 16)
        size=unit*(512 if x.shape[0]=='3' else 64)
        a=memoryview(before)[256*unit:];new=memoryview(after)[256*unit:]
        assert len(a)==len(new)==size*x.slots()
        assert [k for k in range(x.slots()) if a[k*size:k*size+size]!=new[k*size:k*size+size]]==[i,j]
    tail=patch(x,y,b,tag,mode=='run')
    return [mask,idx,u^v,hits[i].uniform,hits[j].uniform,*tail]
def report(groups,mode,tag):
    c=Counter()
    with (r/(tag+'.csv')).open('w',buffering=1) as f:
        w=csv.writer(f)
        w.writerow('src donor mask offset xor first second archive count0 output0 count1 output1'.split())
        for x,*rest in groups:
            for y in rest:
                row=verify(x,y,mode,tag)
                w.writerow([x.key(),y.key(),*row])
                c[row[0]]+=1
    print(tag,c)
if __name__=='__main__':report(pairs(),sys.argv[1],'upper')
