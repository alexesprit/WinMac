"""Local 16-bit scalar traffic. Test every slot against both directions separately."""
from subword_swap import *
from spills import body
from meta_trials import pressure
from collections import Counter
def recurrence(x):
 return [q.start() for q in re.finditer(bytes.fromhex('2700041a')+b'.'+re.escape(bytes.fromhex('00a102288202000102')),x,re.S)]
def chunks(c,x):
 z=recurrence(x)
 return [(c-i-1,b-a,x[a+14:b].hex()) for i,(a,b) in enumerate(zip(z,z[1:]))]
from collections import Counter
SW=(24,4,5,6,7,22,23)
SR=tuple(range(8,15))
def splitbits(z,bits):
 raw=int.from_bytes(z,'little')
 key=(raw&~sum(1<<j for j in bits)).to_bytes(len(z),'little').hex()
 v=sum(((raw>>j)&1)<<b for b,j in enumerate(bits))
 return key,v
def broad(x):
 for i in range(0,len(x)-3,2):
  z=x[i:i+8]
  if z[0]&15 in (3,11):
   k,v=splitbits(z[:4],SW)
   if z[0]&15==3 and (z[2]&63)==9 and z[1] in (0,2) and z[3]&30==2:yield i,'w4',k,v
   if len(z)==8 and z[4]==38 and z[6]&252==160:
    k,v=splitbits(z,HWRITE)
    yield i,'w8',k,v
  if z[0]&7==4:
   k,v=splitbits(z[:4],SR)
   if z[0]==20 and z[1]>=128 and z[2] in (8,24) :yield i,'r4',k,v
   if len(z)==8 and (z[5],z[6]) in ((7,173),(1,161),(2,164)):
    k,v=splitbits(z,HREAD)
    yield i,'r8',k,v

calibration=(248,252,256,260,272,288,320)
def data(c):return body(c,'ushort')
def match(x):
    return sorted(broad(x))
def verify_map(c):
    x=data(c); seq=match(x)
    z=recurrence(x)
    assert len(z)==c
    slots=max(c-248,0)
    assert fields(m/f'live-ushort-{c}.obj')[3]==16*((2*slots+15)//16)
    for key in 'wr':
        assert sorted(v for i,t,k,v in seq if t[0]==key)==list(range(slots)),(c,key)
    end=0
    for i,t,k,v in seq:
        assert i>=end
        end=i+int(t[1])
        assert (end<=z[0]) if t[0]=='w' else (i>=z[0])
    return seq
def collect(mode,label,counts):
    records=[];totals=Counter()
    for c in counts:
        seq=verify_map(c);x=data(c)
        z=recurrence(x)
        for i,t,k,v in seq:
            records.append([c,i,t,k,v,x[i:i+int(t[1])].hex(),sum(j<i for j in z)])
            totals[t]+=1
        print(c,Counter(t for i,t,k,v in seq))
    save(sub/('live-'+label+'.csv'),'count offset form context slot value steps',records,mode)
    print(totals)
if __name__=='__main__':collect(sys.argv[1],'train',calibration)
