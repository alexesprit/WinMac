"""Probe-local field hypothesis. An operand number is a slot, no global register claim."""
from operands import *
def decode(name,b):
    half=name[0]=='h'
    stored=name[1]=='s'
    if not half:
        p=b[70:86]
        x=(p[3]>>4)*2+((p[1]>>1)&1)
        y=(p[9]<<1)|(p[8]>>7)
        z=p[12]>>1
        neg=bool(p[2]&32)+2*bool(p[15]&64)
        alloc=[1,2,3] if stored else [0,2,4]
        length=16
    else:
        p=b[94:102]
        acc=p[0]>>3
        alloc=[0,1,10] if stored else [6,4,2]
        if p[2]==26:
            x,y,z,neg,length=p[1],p[3],acc,0,4
        elif p[2]==27:
            x,y,z,neg,length=p[1],acc,p[3],0,4
        elif p[2]==30:
            x,y,z=p[1],p[3],p[5]
            length=6 if p[4]==128 else 8
            neg=(length==8 and bool(p[7]&8))+2*bool(p[4]&16)
        else:raise ValueError
    return tuple(sorted((alloc.index(x),alloc.index(y)))),alloc.index(z),neg,length
def truth(name):
    x,y,z,n=map(int,name[-4:])
    return (tuple(sorted((x,y))),z,n)
def assess(test):
    from collections import Counter
    stats=Counter()
    with (base/'raw'/('fma-held-fields.csv' if test else 'fma-fields.csv')).open('w') as f:
        w=csv.writer(f)
        w.writerow(['name','status','predicted','target','region','width'])
        for name,*_ in cases(test):
            b=raw(name)
            region=b[70:86] if name[0]=='f' else b[94:102]
            try:
                *pred,width=decode(name,b)
                status='ok' if tuple(pred)==truth(name) else 'mismatch'
            except (IndexError,ValueError):
                pred,width,status=[],0,'unknown'
            stats[name[:-4],status,width]+=1
            w.writerow([name,status,str(tuple(pred)),str(truth(name)),region.hex(),width])
    print(test,stats)
if __name__=='__main__':
    assess(False)
    if '--held' in sys.argv:assess(True)
