"""Ordered stage timings for intact, mask-dependent Resolve."""
from typed_direct import *
from typed_device import hostsrc,buildhost
rotation=['msc','broadcast','lane','direct','own']
def build():
    src=hostsrc()
    prev=(deep/'timer.mm').read_text()
    setup=prev[prev.index('    check([dev supportsCounterSampling'):prev.index('    NSMutableDictionary<NSNumber*,id<MTLTexture>> *initial=')]
    clocks=prev[prev.index('        MTLTimestamp c0'):prev.index('    for(U i=0;i<count;i++)for(U l=0;l<repeat;l++)')]
    measure=(rt/'typed_time.inc').read_text().replace('    // CALIBRATE',clocks)
    src=src[:src.index('#ifdef WHOLE_COUNTERS')]+setup+measure+src[src.index('    check(written.count'):]
    buildhost(src,'timer')
def prior(key,n):
    assert n==256
    with redirect_stdout(io.StringIO()):data=check_mix('full-'+key,key)
    assert len(set(row[10] for row in data))==1
    return verify_both(key,n)
def timed(t,key,order,way,rep=8):
    if way=='run' and not (save/t).exists():
        with redirect_stdout(io.StringIO()):run7(t,key,256,order,rep,True,prior,variants)
    with redirect_stdout(io.StringIO()):data=check7(t)
    assert [x[1] for x in data]==order
    old={z['kind']:z for z in csv.DictReader((save/('full-'+key)/'results.csv').open())}
    for v in data:
        b=old[v[1]]
        assert (v[7],v[10],v[12])==(b['sha290'],b['sha292'],b['native'])
        assert v[14]==rep+1 and v[13]==0
    print(t,' '.join(f'{v[1]}={v[16]:.3f}' for v in data),flush=True)
    return data
def compare_timing(way,keys):
    rows=[]
    for key in keys or targets:
        for side,libs in [('a',rotation),('b',rotation[::-1])]:
            rows.extend(timed(f'time-{key}-{side}',key,libs,way))
    if not keys:
        with (save/'timing.csv').open('w') as f:
            w=csv.writer(f);w.writerow(fields);w.writerows(rows)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:compare_timing(sys.argv[1],sys.argv[2:])
