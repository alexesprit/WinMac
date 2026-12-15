"""Evaluate the frozen local patterns independently of frame size and IR."""
from subword_template import *
from functools import reduce
from collections import defaultdict
@lru_cache(None)
def pattern(tag):
    bits=positions[tag];keys=contexts()[tag]
    encoded=[int.from_bytes(bytes.fromhex(k),'little') for k in keys]
    base=reduce(int.__and__,encoded);mask=(reduce(int.__or__,encoded)^base)|sum(1<<p for p in bits)
    tests=[]
    for offset in range(int(tag[1])):
        choices=bytes(c for c in range(256) if ((c^(base>>(8*offset)))&~(mask>>(8*offset))&255)==0)
        tests.append(b'['+re.escape(choices)+b']')
    return re.compile(b'(?='+b''.join(tests)+b')')
def find(x):
    rows0=[]
    for t,bits in positions.items():
        size=int(t[1])
        for hit in pattern(t).finditer(x):
            i=hit.start()
            if i%2:continue
            key,v=splitbits(x[i:i+size],bits)
            if key in contexts()[t]:rows0.append((i,t,key,v))
    return sorted(rows0)
def check():
    for c in training:
        x=data(c);assert find(x)==strict(x)
    for g in ('low','high','short'):
        for row in rows(sub/(g+'-outputs.csv')):
            x=(m/(row['key']+'.bin')).read_bytes()
            assert find(x)==strict(x)
    print('scanner agrees on',len(training)+106,'mains',flush=True)
def measures(x,frame):
    events=find(x);seen=defaultdict(list)
    for i,t,k,v in events:seen[v].append((i,t,k))
    hits=Counter(t for i,t,k,v in events)
    overlap=sum(p+int(t[1])>j for (p,t,k,v),(j,*_) in zip(events,events[1:]))
    oob=sum(v*2>=frame for _,_,_,v in events)
    both=ordered=long=0
    for slot,sites in seen.items():
        kinds={t[0] for i,t,k in sites}
        if len(kinds)<2:continue
        both+=1
        if sites[0][1][0]=='w' and sites[-1][1][0]=='r':ordered+=1
        if {'w8','r8'}<={t for i,t,k in sites}:long+=1
    return [len(events),*(hits[t] for t in positions),len(seen),oob,overlap,both,ordered,long]
def panel(mode,group):
    result=[];cache={}
    for q in rows(n/('scan-'+group+'.csv')):
        fp=q['hash'];num=int(q['f14']);tag=(fp,num)
        if tag not in cache:
            p=root/q['object']
            x=p.with_suffix('.bin').read_bytes()
            assert hashlib.sha256(x).hexdigest()==fp
            cache[tag]=measures(x,num)
        result.append([q['panel'],q['key'],fp,num,*cache[tag]])
    save(sub/('transfer-'+group+'.csv'),'panel key main frame hits w4 w8 r4 r8 slots outside overlaps paired ordered long',result,mode)
    print(group,len(result),len(cache),Counter((num>0,h[0]>0,h[-3]>0) for (fp,num),h in cache.items()),
          'outside',sum(z[6] for z in cache.values()),'overlaps',sum(z[7] for z in cache.values()),flush=True)
if __name__=='__main__':
    for group in sys.argv[2:]:
        if group=='check':check()
        else:panel(sys.argv[1],group)
