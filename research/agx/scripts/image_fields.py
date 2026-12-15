from image import *
from collections import defaultdict

def perms():
    for rank in '23ab':
        for abi in 'tc':
            shape=rank+'f'+abi+'4'
            for cols in ['0123','1023','0132','0321','3210','2301']:
                yield Test(shape,'w','0123',cols,'xyz',True)
            for slots in ['1023','0132','0321','3210','2301']:
                yield Test(shape,'w',slots,'0123','xyz',True)
            for j in '0123':
                yield Test(shape,'w','0',j,'xyz',True)
                if j!='0':yield Test(shape,'w',j,'0','xyz',True)
            if rank!='b':
                for order in ['yxz','yzx','zxy','xzy','zyx']:
                    yield Test(shape,'w','0','0',order,True)
def region_only(b):
    b=bytearray(b)
    for j,x in matches(b):
        b[j:j+18]=bytes(18)
    return bytes(b)
def delta(a,b):
    assert len(a)==len(b)
    return [(i,x,y) for i,(x,y) in enumerate(zip(a,b)) if x!=y]
def eligible(tests):
    sets=defaultdict(list)
    for obj in tests:
        b=obj.body()
        if obj.kind=='w' and len(list(matches(b)))==len(obj.textures):
            sets[obj.shape,region_only(b)].append(obj)
    for z in sets.values():
        for x,y in itertools.combinations(z,2):
            if x.inputs(0)[1]==y.inputs(0)[1] or x.body()==y.body():continue
            yield x,y

def scan(tests,label='perms'):
    counts=Counter();totals=Counter()
    with (r/(label+'-pairs.csv')).open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('source donor offsets delta'.split())
        for x,y in eligible(tests):
            q=delta(x.body(),y.body())
            start=[i for i,_ in matches(x.body())]
            fields=tuple(sorted(set(i-max(k for k in start if k<=i) for i,l,r_ in q)))
            counts[fields]+=1;totals[x.shape]+=1
            w.writerow([x.key(),y.key(),' '.join(map(str,fields)),' '.join(f'{i}:{l:02x}>{r_:02x}' for i,l,r_ in q)])
    print(counts,totals)
if __name__=='__main__':
    measure('perms',perms(),sys.argv[1],2)
    scan(perms())
