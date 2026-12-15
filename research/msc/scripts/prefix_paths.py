"""Checked transfer to the three additional domains. One group per comparison."""
from prefix_domain import *
import prefix_coords as co
import prefix_device as device
import io
allcases=[f'{kind}-{i}' for i in (0,7) for kind in ['special','index','match']]+['scale-0','scale-7']
def forecast(h,case,n,d,u):
    whole=ac.analyze_paths(h,'lit-uneven',n,d,u)
    which,count=active(h,case);lanes=16*n
    assert whole[which]==(0,0,0,0)
    whole[which]=(lanes,lanes*(count-1),int(count>8)*lanes,max(count-8,0)*lanes)
    return whole
def reference(mode,h,case,n,ver):
    d,rc=execute(mode,h,case,n,ver)
    assert not rc,(h,case,n,ver)
    return d
def verify(h,case,n,mode='audit'):
    return FunctionType(ac.admit.__code__,dict(vars(ac),split=reference,analyze_paths=forecast))(h,case,n,mode)
def positions(mode,h,case):
    tap=FunctionType(co.tap.__code__,dict(vars(co),explore=execute,mid=domain),argdefs=co.tap.__defaults__)
    q=tap(mode,h,case)
    data=nad.lines(q,'coord')
    assert len(data)==80
    masks=defaultdict(list);orig=defaultdict(list)
    for l,k,addr,bits in data:
        if addr in cells():masks[l].append((addr,bits))
        else:orig[l].append((addr,bits))
    number=int(case.split('-')[1])
    for l in range(32):
        i=l%8
        want=cells()[i-4] if i>=4 else None
        assert masks[l]==([(want,1<<(number+8))]*2 if want is not None else [])
        assert orig[l]==[([288,800,3360,3872,7456,7968,11552,12064][i],7<<(8+i*3))]*(2 if i>=4 else 1)
def check(mode,h,case):
    item=verify(h,case,1,mode)
    positions(mode,h,case)
    a,b=[monitor.result(mode,h,case,ver,reference(mode,h,case,1,ver)) for ver in ('stock','all')]
    assert a==b
    k,count=active(h,case)
    chosen={l:x for (l,j),x in a.items() if j in targets(h)}
    assert all(j==k for _,j in a if j in targets(h))
    assert sorted(chosen)==[l for l in range(32) if l%8>=4] and all(len(x)==1 for x in chosen.values())
    values=sorted({x[0] for x in chosen.values()})
    return [h,case,k,count,len(chosen),len(values),' '.join(hex(z) for z in values),*item]
def host(mode,keys):
    for case in keys:
        r=[]
        for h in programs():
            row=check(mode,h,case);r.append(row)
            print(h[:4],*row[1:7],flush=True)
        summary(mode,'domain/host-'+case,'hash case block count lanes unique values path groups active visits tail reads0 reads1 saved sha290 sha292 cfg details',r)
def replay(mode,keys):
    fn=FunctionType(device.submit.__code__,dict(vars(device),dest=domain))
    for case in keys:
        gold=table(domain/f'host-{case}.csv')
        allrows=[]
        for i,h in enumerate(programs()):
            proof=verify(h,case,1)
            assert list(gold[i].values())[7:]==list(map(str,proof))
            rows=fn(mode,h,case,1,'check',proof)
            assert len(rows)==4
            allrows.extend([[h,*z] for z in rows])
            print(h[:4],case,len(rows),flush=True)
        summary(mode,'domain/device-'+case,'hash '+' '.join(device.replay.typed_device.fields[:14]),allrows)
if __name__=='__main__':
    mode,op=sys.argv[1:3]
    assert mode in ('run','audit')
    {'host':host,'gpu':replay}[op](mode,sys.argv[3:] or allcases)
