"""Use the ordered pressure harness with direct URL libraries and a high-half oracle."""
from upper_device import *
import inspect,meta_clock as clock
from types import FunctionType
timer=out/'timer'
def timed_source():
    s=ordered()
    i=s.index('        auto source=');j=s.index('        auto d=',i)
    s=s[:i]+'''        auto path=[prefix stringByAppendingString:@".metallib"];
        auto lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];check(lib!=nil,error);
''' +s[j:]
    s=replace(s,'h=(h^in[(j-1)*64+i])','h=(h^(in[(j-1)*64+i]>>16))')
    return s
def driver(mode):
    env=dict(vars(clock),timer=timer,timing_src=timed_source)
    if mode=='run' and not timer.exists():FunctionType(clock.build.__code__,env)()
    assert timer.with_suffix('.mm').read_text()==timed_source()
def members(c,group):
    assert group in ('free','vol','plain')
    return ['stock','cast','late','lastcast']
def measure(mode,c,group,groups):
    names=members(c,group)
    for v in names:
        d=next(q for q in rows(raw/f'{group}-{c}-device.csv') if q['variant']==v)
        assert list(d.values())==list(map(str,execute('audit',c,group,v)))
    env=dict(vars(clock),raw=raw,m=out,timer=timer,timing_src=timed_source,panel=members,
             variant=lambda num,v:(name(num,group,v),None))
    # Retain the upstream check of order, samples, metadata and snapshots.
    exec(compile(replace(inspect.getsource(clock.trial),"p.with_suffix('.metal')","p.with_suffix('.metallib')"),
                 '<pressure timing>','exec'),env)
    data=[]
    for rev in (0,1):
        result=env['trial'](mode,c,group,rev,groups)
        data.extend(result)
        p=raw/f'{group}-{c}-{groups}-{rev}.bin'
        first=struct.unpack('<512I',p.read_bytes()[:2048])
        assert first[::8]==model_hi(c)
    assert len({q[-1] for q in data})==1
    assert all(q[8]==0 for q in data)
    save(raw/f'{group}-{c}-{groups}-times.csv','panel size reverse groups version f0 f14 samples overlaps us relative output',data,mode)
if __name__=='__main__':
    action=sys.argv[1];driver(action)
    for size in map(int,sys.argv[3:]):
        for g in ('vol','plain','free'):measure(action,size,g,int(sys.argv[2]))

