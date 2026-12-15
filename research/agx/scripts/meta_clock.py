"""Cost of the same independent load bundle and reverse dependent integer chain."""
from spill_view import *
import statistics
timer=m/'clock'
raw=n/'clock';raw.mkdir(exist_ok=True)
def timing_src():
    source=(root/'agx/src/meta_clock.mm').read_text()
    inc=(root/'rt/src/whole_time.inc').read_text()
    setup=inc[inc.index('    check([dev supportsCounterSampling'):inc.index('    NSMutableDictionary')]
    resolve=inc[inc.index('    MTLTimestamp c0'):inc.index('        for(auto &[idx,im]:out)')]
    resolve=resolve.replace('samplers.count==8 && ','')
    return source.replace('    // SETUP',setup).replace('    // RESOLVE',resolve)
def build():
    src=timer.with_suffix('.mm')
    src.write_text(timing_src())
    sp.run(['xcrun','clang++','-std=c++17','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',timer],check=True)
def panel(size,kind):
    if kind=='normal':return ['asc','desc','batch32','batch1']
    if kind=='tile':return ['desc','late','batch64','batch16']
    if kind=='narrow':return ['asc','half','batch32','batch32half']
    raise ValueError(kind)
def variant(size,layout):
    small=layout.endswith('half')
    base=f'live-{"ushort" if small else "uint"}-{size}'
    p=m/(base+'.metal')
    source=p.read_text()
    if layout in ('asc','half'):return base,source
    start=source.index(' v0=');start=source.rindex('\n',0,start)+1
    code=source[start:].splitlines()
    reads=code[:size][::-1];barrier=code[size];init=code[size+1];folds=code[size+2:size+2+size]
    assert len(folds)==size and barrier=='threadgroup_barrier(mem_flags::mem_device);'
    if layout=='desc':lines=reads+[barrier,init]+folds
    else:
        tile=size if layout=='late' else int(layout.removesuffix('half')[5:])
        lines=[init]
        for i in range(0,size,tile):lines+=reads[i:i+tile]+folds[i:i+tile]
        lines+=[barrier]
    return f'sched-{size}-{layout}',source[:start]+'\n'.join(lines+code[size*2+2:])+'\n'
def check_variant(mode,size,layout):
    key,s=variant(size,layout)
    small=layout.endswith('half')
    def cpu(i):
        q=i+12345
        for j in reversed(range(size)):
            q=((q^(val(64*j+i)&(65535 if small else 0xffffffff)))*0x01000193)&0xffffffff
        return q
    z=dispatch(mode,key,s,cpu)
    return z+assess((m/(key+'.bin')).read_bytes(),z[8])
sizes=[64,124,128,144,192,256,320]
def compile_trials(mode,kind):
    result=[]
    for size in sizes:
        for layout in panel(size,kind):
            row=check_variant(mode,size,layout);result.append(row)
            if mode=='run':print(*row[:10],flush=True)
    save(raw/(kind+'-inputs.csv'),header+' '+scan_header,result,mode)
def trial(mode,size,kind,reverse,groups):
    assert timer.with_suffix('.mm').read_text()==timing_src()
    names=panel(size,kind)
    if reverse:names.reverse()
    paths=[m/variant(size,k)[0] for k in names]
    output=raw/f'{kind}-{size}-{groups}-{reverse}'
    result=output.with_suffix('.csv');err=output.with_suffix('.log')
    ref=output.with_suffix('.bin');meta=output.with_suffix('.json')
    bits=16 if kind=='narrow' else 32
    args=[timer,str(size),str(groups),'11',str(bits),ref,*paths]
    if mode=='run' and not result.exists():
        with result.open('w') as buf,err.open('w') as e1:
            sp.run(args,check=True,stdout=buf,stderr=e1,timeout=80)
        files=[timer,timer.with_suffix('.mm'),result,err,ref]
        for p in paths:files.extend([p.with_suffix('.archive'),p.with_suffix('.metal')])
        meta.write_text(json.dumps(dict(args=list(map(str,args)),files={str(f):sha(f) for f in files}),indent=2))
    note=json.loads(meta.read_text())
    assert note['args']==list(map(str,args)) and all(sha(Path(k))==v for k,v in note['files'].items())
    assert f'passed=48 lanes={64*groups} guard=64' in err.read_text()
    assert ref.stat().st_size==(64*groups*8+64)*4
    z=rows(result)
    assert len(z)==48
    times=defaultdict(list)
    overlaps=0
    for i,q in enumerate(z):
        trial=i//len(names);pos=i%len(names);order=(pos+trial)%len(names)
        assert (int(q['trial']),int(q['index']),int(q['position']))==(trial,order,pos)
        if i and int(q['begin'])<int(z[i-1]['end']):overlaps+=1
        if trial:times[names[order]].append(float(q['us']))
    baseline=panel(size,kind)[0]
    result=[]
    for i,k in enumerate(names):
        vals=times[k];paired=[x/y-1 for x,y in zip(vals,times[baseline])]
        assert min(vals)>0
        z=fields(paths[i].with_suffix('.obj'))
        result.append([kind,size,reverse,groups,k,z[0],z[3],len(vals),overlaps,round(statistics.median(vals),4),
                   round(100*statistics.median(paired),2),sha(ref)])
    print(kind,size,reverse,overlaps,[(x[4],x[5],x[6],x[9],x[10]) for x in result],flush=True)
    return result
def measure(mode,kind,groups):
    data=[]
    for rev in (0,1):
        for size in (sizes[::-1] if rev else sizes):
            data+=trial(mode,size,kind,rev,groups)
    for size in sizes:assert len({q[-1] for q in data if q[1]==size})==1
    save(raw/f'{kind}-{groups}.csv','panel size reverse groups version f0 f14 samples overlaps us relative output',data,mode)
if __name__=='__main__':
    command=sys.argv[1]
    if command=='build':build()
    elif command=='compile':compile_trials('run',sys.argv[2])
    else:
        if command=='audit':compile_trials('audit',sys.argv[2])
        measure(command,sys.argv[2],int(sys.argv[3]))
