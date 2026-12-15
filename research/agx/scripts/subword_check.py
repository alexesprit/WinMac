"""Account for pairs without counting a partial match as coverage."""
from subword_live import *
from meta_validation import live_held
families={'prior':live_held['ushort'],
          'fresh':[236,239,242,245,262,264,265,266,269,273,274,280,281,285,295,301,302,304,309,311,314,316,321,
                   326,330,340,350,362,370,374,375,376,377,378,384,387,396,404,411,416,442,480,502,510,512]}
def submit(mode):
    out=[]
    for key,s,f in pressure(False,{'uint':[],'ushort':families['fresh']}):
        result=dispatch(mode,key,s,f)
        out.append(result)
        if mode=='run':print(*result[:9],flush=True)
    save(sub/'fresh.csv',header,out,mode)
def evaluate(c,scanner):
    x=data(c)
    seq=scanner(x);z=recurrence(x);slots=max(c-248,0)
    size=fields(m/f'live-ushort-{c}.obj')[3]
    want=16*((2*slots+15)//16)
    counters=Counter(t for _,t,_,_ in seq)
    correct=0;over=0;missing=0;overlap=0;inverted=0
    table=Counter(range(slots))
    for k in 'wr':
        visits=Counter(v for i,t,b,v in seq if t[0]==k)
        correct+=sum((visits&table).values())
        missing+=sum((table-visits).values())
        over+=sum((visits-table).values())
    end=0
    for i,t,key,v in seq:
        if i<end:overlap+=1
        end=i+int(t[1])
        if (t[0]=='w' and end>z[0]) or (t[0]=='r' and i<=z[0]):inverted+=1
    ok=int(size==want and len(z)==c and not(over or missing or overlap or inverted))
    return [c,slots,size,want,len(z),*(counters[q] for q in ('w4','w8','r4','r8')),correct,missing,over,overlap,inverted,ok]
def observations(mode,label,scanner=match,tag='first'):
    out=[evaluate(c,scanner) for c in families[label]]
    save(sub/f'{tag}-{label}.csv','count slots frame expected multiplies w4 w8 r4 r8 individual missing excess overlap order valid',out,mode)
    print(label,'count,frame,ok',Counter((z[2]>0,z[-1]) for z in out),'misses',
          [(z[0],z[10],z[11]) for z in out if not z[-1]],flush=True)
if __name__=='__main__':
    for group in sys.argv[2:]:
        if group=='fresh':submit(sys.argv[1])
        observations(sys.argv[1],group)
