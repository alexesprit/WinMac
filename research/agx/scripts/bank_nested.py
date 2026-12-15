"""Size-matched vector control on indirect inputs, then ordered timestamps."""
from bank_heap import *
import bank_time as bt,bank_ablate as ba
cases=['constant','constant2','device','device2']
sizes=[64,248,249,250,251,256,288,320,512]
def layout(n,k):
    if not k.endswith('2'):return shape(n,k)
    e=shape(n,k[:-1])
    s=e.text.replace('uint words[1024]','uint2 words[512]')
    s=re.sub(r'words\[(\d+)\];(?=\n    v=|\n    out)',lambda m:f'words[{int(m[1])//2}][{int(m[1])%2}];',s)
    assert s.count('][')==n
    return Example(f'indirect-{k[0]}2-{n}',s,e.readout)
def control(task):
    exs={(n,k):layout(n,k) for n in sizes for k in cases[1::2]}
    construct(task,'bank-heap-control',exs.values())
    data=[]
    for (n,k),e in exs.items():
        ref=shape(n,k[:-1])
        for j in (0,1):assert sha(e.path(f'{j}.out'))==sha(ref.path(f'{j}.out'))
        _,s=original(task,e);d=sections(e);a=sections(ref)
        assert 'dereferenceable(4104)' in s and '!"air.indirect_buffer"' in s
        b=d['__GPU_METADATA']
        data.append([n,k,e.name,*meta.decode(b)[:4],len(d['prefix']),len(d['main']),s.count(' load '),
                     *[int(d[m]==a[m]) for m in ('main','prefix','__GPU_METADATA','relocs')],sha(d['main']),sha(e.path('ll'))])
        print(n,k,*data[-1][3:-2])
    save(logs/'indirect-control.csv','words kind name f0 f1 f3 f14 prefix main loads same_m same_p same_md same_r hash air',data,task)
def source_nested():
    s=bt.source_clock()
    setup,link=heap_setup().split('        [encoder useResource')
    setup=setup.replace('device','dev').replace('input','x').replace(', nil);',');')
    link='        [e useResource'+link.replace('encoder','e').replace('input','x')
    j=s.index('    std::vector<U> expected')
    a=s.index('        [e setBuffer:x offset:0')
    b=s.index('        [e setBuffer:out')
    return s[:j]+setup+s[j:a]+link+'\n'+s[b:]
here=logs/'indirect'
here.mkdir(exist_ok=True)
env=dict(vars(bt),source_clock=source_nested,timer=dest/'indirect-clock',ts=here)
for fn in [bt.build_clock,bt.run_panel,bt.measure]:
    env[fn.__name__]=FunctionType(fn.__code__,env,argdefs=fn.__defaults__)
def report(task,g,nums,title):
    # The indirect controls differed in native text. Keep the two layouts separate.
    data=[]
    for n in nums:
        for r in [0,1]:
            names=cases[::-1] if r else cases
            t=here/f'{title}-{n}-{g}-{r}.csv'
            samples=read(t)
            tm={name:[float(x['us']) for x in samples if int(x['trial']) and names[int(x['index'])]==name] for name in names}
            a,b,c,d=cases
            for i,j in [(a,b),(c,d),(a,c),(b,d)]:
                x=tm[i];y=tm[j];assert len(x)==len(y)==11
                delta=[100*(v/u-1) for u,v in zip(x,y)]
                data.append([n,g,r,i,j,ba.median(x),ba.median(y),round(ba.median(delta),4),sum(v<0 for v in delta),min(delta),max(delta),sha(t)])
            print('comparison',n,r,[x[7] for x in data[-4:]],flush=True)
    save(here/f'{title}-{g}-pairs.csv','words groups reverse src dst old new change wins min max trace',data,task)
def time(task,g):
    title='nested'
    env['measure'](task,title,g,sizes,cases,layout)
    report(task,g,sizes,title)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for step in steps:
        if step=='build':env['build_clock'](task)
        elif step=='control':control(task)
        else:time(task,int(step))
