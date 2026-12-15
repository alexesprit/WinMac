"""Prove host visits, dispatch boundaries, buffers, and the expected read change."""
from prefix_observe import *
import struct
from collections import Counter
@lru_cache(None)
def reads(h):
    data={int(q['block'][1:]):int(q['loads']) for q in table(root/'rt/raw/coeff/sites.csv')
        if q['stage']=='ssa' and q['program']==h}
    assert list(data)==list(sites(h))
    return data
@lru_cache(None)
def roles(h):
    heads=[int(r['header'][1:]) for r in cpu.info[h][0]]
    # Test oracle only. These two mask sites are in separate CFG regions.
    # The earlier of two headers may be outside the prior mask detector.
    late=heads[-1]+10
    early=heads[0]+10 if len(heads)==2 else min(sites(h))
    assert 450<early<600 and 1000<late<1250
    middle=set(sites(h))-{early,late}
    assert len(middle) in (0,3) and all(700<i<900 for i in middle)
    return early,late,middle
def analyze_paths(h,label,n,d,old):
    which,case=label.split('-')
    early,late,mid=roles(h)
    a,b=cpu.info[h]
    last={'late':0xffffffff,'lit':0xf0f0f0f0,'early':0x80808080 if len(mid)==len(sites(h)) else 0}[which]
    # Stock trace census for the two additional count-nine row fixtures.
    # In the middle-only group these inputs send both octet halves onward.
    if which=='lit' and case in ('nine','other') and len(mid)==len(sites(h)):last=0xffffffff
    groups=sorted({last,last^0xffffffff}-{0})
    active=([0xffffffff if which!='late' else 0] if len(a)==2 else [])+[last]
    history=nad.lines(d,'site')
    assert len(history)==32*n*len(active)
    visits_per=[0]*len(active)
    for j,row in enumerate(history):
        pos,t=divmod(j,len(active));g,l=divmod(pos,32)
        selection=sum(((bits>>l)&1)<<i for i,bits in enumerate(active))
        took=bool((selection>>t)&1)
        num=3*(active[t]&255).bit_count() if took else 0
        assert row==(g,l,t,selection,(7<<(8+3*(l%8))) if took else 0,num),(h,label,row)
        visits_per[t]+=num
    for i,r in enumerate(a):assert visits_per[i]==old[int(r['header'][1:])]
    width=nad.lines(d,'dim')
    assert len(width)==n*32
    total=0
    for j,row in enumerate(width):
        g,l=divmod(j,32)
        group,=[bits for bits in groups if bits>>l&1]
        left=group&(-1<<l)
        count=1+(group&((1<<l)-1)).bit_count()
        w=512+256*(l%12)
        assert row==(g,l,3,count*2,320+l,320+l,count,left,l,count,left,l,w-256,w-256,w-256,w,1+l%6,0,0),(h,row)
        total+=count
    assert all(old[int(r['block'][1:])]==total for r in b)
    count,_,bypass=fixtures.targets[case]
    levels=[count if isinstance(count,int) else count[i%len(count)] for i in range(24)]
    # Three records per lane, replicated across four octets.
    result={}
    for k in sites(h):
        mask=(0xffffffff if which!='late' else 0) if k==early else last if k==late else 0
        counts=[v for i,v in enumerate(levels) if mask>>(i//3)&1 and not bypass]
        times=lambda f:4*n*sum(map(f,counts))
        result[k]=(times(lambda z:z>=2),times(lambda z:max(z-1,0)),
                   times(lambda z:z>=9),times(lambda z:max(z-8,0)))
    return result
def access(s):
    one,=[v for v in s.splitlines() if v.startswith(' ')]
    data={}
    for x in one.split():
        slot,*args=map(int,x.split('/'))
        assert slot not in data
        data[slot]=args
    return data
def admit(h,label,n,mode='audit'):
    a=split(mode,h,label,n,'stock');b=split(mode,h,label,n,'all')
    u,v=visits(a),visits(b)
    forecast=analyze_paths(h,label,n,a,u)
    code=sorted(forecast)
    delta=0;ratio=0;details=[]
    assert set(u)==set(range(len(u))) and len(v)==len(u)+3*len(code)
    for k,times in u.items():
        if k not in forecast:
            assert v[k+delta]==times,(h,k,delta,v[k+delta],times)
            continue
        entered,ticks,tail,more=forecast[k]
        assert u[k-1]==u[k+1]==entered and times==ticks,(h,k,forecast[k],times)
        assert [v[k+delta+j] for j in range(4)]==[tail,more,tail,entered-tail],(h,k,forecast[k])
        delta+=3
        saved=(ticks-entered-more)*reads(h)[k];assert saved>=0
        ratio+=saved;details.append([k,entered,ticks,tail,more,saved])
    x,y=[(d/'cpu.log').read_text() for d in (a,b)]
    for text in (x,y):
        assert 'bad=0 nonuniform=0' in text and 'nonfinite_comparisons=0' in text
        assert len([l for l in text.splitlines() if l.startswith('handle ')])==int(re.search(r'handles=(\d+)',text)[1])
    def trace(s):return [q for q in s.splitlines() if q.startswith(('dim ','site ','handle ','reduction '))]
    assert trace(x)==trace(y)
    baseline=access(x);changed=access(y)
    count0,count1=baseline[73][0],changed[73][0]
    assert count0-count1==ratio,(h,label,count0,count1,ratio)
    baseline[73][0]=count1
    assert changed==baseline,(h,label,[(k,v,changed.get(k)) for k,v in baseline.items() if v!=changed.get(k)])
    assert (a/'input.cfg').read_bytes()==(b/'input.cfg').read_bytes()
    addrs={(i%128)*128+i//128 for i in range(n*32)}
    for j in (290,292,294):
        name=f'ref-{j}.bin'
        assert (a/name).read_bytes()==(b/name).read_bytes(),(h,label,j)
        if j==294:assert (a/name).read_bytes()==struct.pack('<4f',2,3,4,5)*8192
        else:assert {i for i,v in enumerate(nad.words(a,j)) if v!=0xa3a3a3a3}==addrs
    return [a.name,n,sum(t[1]>0 for t in forecast.values()),sum(t[1] for t in forecast.values()),
            sum(t[3] for t in forecast.values()),count0,count1,ratio,sha(a/'ref-290.bin'),sha(a/'ref-292.bin'),
            sha(a/'input.cfg'),json.dumps(details)]
def batch(mode,label,n,keys):
    results=[]
    for h in keys:
        v=admit(h,label,n,mode)
        print(h[:4],*v[:8],flush=True)
        results.append([h,*v])
    if keys==hashes():
        summary(mode,f'host-{label}-{n}','hash path groups active visits tail reads0 reads1 saved sha290 sha292 cfg details',results)
if __name__=='__main__':
    for label in sys.argv[3:]:
        batch(sys.argv[1],label,int(sys.argv[2]),hashes())
