"""Independent reconstruction of each expected active lane, flag and address."""
from word_cases import *
from functools import reduce
from operator import or_
def read_path(h,key,n,mode,way):
    assert evaluate(h,key,n,mode,way)==0
    d=save(h,key,n,mode)
    text=(d/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in text and 'nonfinite_comparisons=0' in text
    handles=lambda t:{q for q in t.splitlines() if q.startswith('handle ')}
    ref=(save_dir(h,'lit-shift',1,'stock')/'cpu.log').read_text()
    assert handles(text)==handles(ref) and len(handles(text))==int(re.search(r'handles=(\d+)',text)[1])
    _,sites,blocks=schedule(h)
    head,join,owner,body,late,width,mip=blocks
    visits={int(x['block']):int(x['hits']) for x in records(d/'cpu.csv')}
    rows=masks(key)*4
    union=[reduce(or_,u) for u in zip(*rows)]
    local,inner=policies[mode]
    expected=[];participation=defaultdict(dict);points=set()
    for lane,row in enumerate(rows):
        sel=row if local else (union if any(row) else [0]*8)
        mask=sum(1<<w for w,val in enumerate(sel) if val)
        for w,field in enumerate(row):
            expected.append((lane,w,mask,field,sel[w].bit_count()))
            for i,bit in enumerate(bits(field)):
                pos=i if local else bit
                participation[w,pos][lane]=bit
                points.add((lane,w,bit))
    trajectory=lines(d,'word')
    assert len(trajectory)==n*256
    for i,z in enumerate(trajectory):
        j,a=divmod(i,256)
        assert z==(j,*expected[a]),(z,expected[a])
    assert visits[head]==visits[join]==n*sum(x[-1] for x in expected)
    assert visits[owner]==visits[body]==n*len(points),(visits[owner],visits[body],n*len(points))
    samples=lines(d,'pick')
    assert len(samples)==len(points)*len(sites)
    observed=lines(d,'observe');assert len(observed)==len(sites)
    changed=0
    for j,k in enumerate(sites):
        args={(lane,word,bit):(m,first,a,b,off) for lane,i,m,first,word,bit,a,b,off in samples if i==k}
        assert set(args)==points
        unequal=0
        for (word,pos),eligible in participation.items():
            group=sum(1<<v for v in eligible)
            lead=min(eligible);v=args[lead,word,eligible[lead]][2]
            for lane,bit in eligible.items():
                m,first,a,b,off=args[lane,word,bit]
                assert m==group and first==lead and b==v
                assert off==(word*32+bit-8)*512 and 0<=off<=247*512
                assert math.isfinite(struct.unpack('<f',struct.pack('<I',a))[0])
                if not local:assert a==v
                unequal+=a!=v
        assert observed[j]==(j,n*len(points),n*unequal),(key,j,observed[j],unequal)
        changed+=unequal
    seq=lines(d,'dim')
    assert len(seq)==32*n
    for g in range(n):
        dims=seq[32*g:32*(g+1)]
        parts=[v[7] for v in dims if v[6]==1]
        assert sum(parts)==reduce(or_,parts)==0xffffffff
        for i,t in enumerate(dims):
            block,=[x for x in parts if x>>i&1]
            assert t[:3]==(g,i,3) and t[4:6]==(320+i,320+i)
            assert t[3]==2*t[6] and t[6:9]==t[9:12] and t[8]==i
            assert t[6]==1+(block&((1<<i)-1)).bit_count() and t[7]==(block>>i)<<i
            w=512+256*(i%12)
            assert t[12:15]==(w-256,)*3 and t[15:]==(w,1+i%6,0,0)
    assert visits[width]==visits[mip]==sum(v[6] for v in seq)
    addrs={(i%128)*128+i//128 for i in range(n*32)}
    for j in [290,292]:assert {i for i,v in enumerate(words(d,j)) if v!=0xa3a3a3a3}==addrs
    assert (d/'ref-294.bin').read_bytes()==struct.pack('<4f',2,3,4,5)*8192
    return [d.name,n,visits[head],visits[body],changed*n,visits[late],visits[width],sum(x!=0 for x in visits.values()),sha(d/'ref-290.bin'),sha(d/'ref-292.bin')]
def admission(h,key,n,way='audit'):
    modes=['stock','both','naive'] if n==1 else ['stock','both']
    data=[read_path(h,key,n,m,way) for m in modes]
    assert len({r[-2] for r in data})==1 and data[0][-1]==data[1][-1]
    stock=words(save(h,key,n,'stock'),292)
    for r,m in zip(data,modes):
        diff=sum(x!=y for x,y in zip(stock,words(save(h,key,n,m),292)))
        if m!='naive' or key=='shared8':assert not diff
        r.append(diff)
    return data
def series(way,n,which):
    with (models/f'host-{which}-{n}.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('hash label path groups visits inner unequal late width blocks h290 h292 delta'.split())
        for h in qualified() if which=='all' else [focus]:
            for key in cases if n==1 else ['gap','eight','shared8','skew']:
                data=admission(h,key,n,way);w.writerows([[h,key,*r] for r in data])
                print(h[:4],key,*[r[2] for r in data[:2]],data[0][3],data[-1][-1],flush=True)
if __name__=='__main__':series(sys.argv[1],int(sys.argv[2]),sys.argv[3])

