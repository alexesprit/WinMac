"""Detect used vs dead AIR ballots in the full retained pair set."""
from reuse_panel import *
def count(key,side):
    ll=(panel/f'{key}-{side}-typed.original.ll').read_text()
    uses=collections.Counter(re.findall(r'%\d+\b',ll))
    votes=re.findall(r'^(?: *)%(\d+) = call i32 @air\.simd_ballot\.i32\(i1 ([^)]*)\)',ll,re.M)
    dead=[(name,val) for name,val in votes if uses['%'+name]==1]
    return len(votes),dead
if __name__=='__main__':
    with (r/'reuse-live.csv').open('w') as f:
        w=csv.writer(f);w.writerow('hash old new dead_before dead_after remaining same_native'.split())
        totals=collections.Counter()
        for row in csv.DictReader((r/'reuse-impact.csv').open()):
            key=row['hash']
            m,x=count(key,'off');n,y=count(key,'on')
            assert m-n==int(row['air_ballots'])
            changed=m-len(x)-n+len(y)
            totals['saved']+=m-n;totals['with_users']+=changed
            totals['dead_before']+=len(x);totals['dead_after']+=len(y)
            if row['same']=='1':
                print('identical',key,m,x,n,y)
                assert changed==0 and len(x)>len(y)
            w.writerow([key,m,n,len(x),len(y),changed,row['same']])
        print(totals)
