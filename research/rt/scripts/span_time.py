"""Stage durations, read after command completion. Record overlap explicitly,
charge to neither pass twice. Command duration is the performance result."""
from depth_replay import *
def instrument(text):
    def edit(x,y):
        nonlocal text
        assert text.count(x)==1,x
        text=text.replace(x,y)
    clock=(root/'rt/src/whole_time.inc').read_text()
    ctr=clock[clock.index('    check([dev supportsCounterSampling'):clock.index('    NSMutableDictionary')]
    ctr=ctr.replace('const U runs=count*(1+reps);assert(runs<=48);','const U runs=2;')
    needle='    printf("trial,position,index,us,begin,end,wall\\n");'
    edit(needle,ctr+needle.replace('wall','wall,c0,c1,g0,g1,first0,first1,next0,next1'))
    for letter,index in [('e',0),('p',2)]:
        edit('auto '+letter+'=[cmd computeCommandEncoder];',f'''auto {letter}d=[MTLComputePassDescriptor computePassDescriptor];
        auto {letter}m={letter}d.sampleBufferAttachments[0];{letter}m.sampleBuffer=counters;
        {letter}m.startOfEncoderSampleIndex={index};{letter}m.endOfEncoderSampleIndex={index+1};
        auto {letter}=[cmd computeCommandEncoderWithDescriptor:{letter}d];''')
    edit('        [cmd commit];[cmd waitUntilCompleted];\n        auto t1',r'''        MTLTimestamp c0,c1,g0,g1;
        [dev sampleTimestamps:&c0 gpuTimestamp:&g0];
        [cmd commit];[cmd waitUntilCompleted];
        [dev sampleTimestamps:&c1 gpuTimestamp:&g1];
        auto t1''')
    needle=next(x for x in text.splitlines() if '1e6*(b-a)/repeat' in x)
    edit(needle,r'''        const U taken=split?4:2;
        NSData *data=[counters resolveCounterRange:NSMakeRange(0,taken)];
        check(data.length==taken*sizeof(MTLCounterResultTimestamp),@"length");
        auto v=(const MTLCounterResultTimestamp *)data.bytes;
        for(U j=0;j<taken;j++)check(v[j].timestamp>=g0 && v[j].timestamp<=g1 && v[j].timestamp!=MTLCounterErrorValue,@"clock bounds");
        printf("%u,%u,%u,%.8f,%.12f,%.12f,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",trial,j,i,1e6*(b-a)/repeat,a,b,t1-t0,c0,c1,g0,g1,v[0].timestamp,v[1].timestamp,split?v[2].timestamp:0,split?v[3].timestamp:0);''')
    return text
def host(plan):
    make_driver(instrument((samples/(plan+'_host.mm')).read_text()),plan+'t_host')
    shutil.copyfile(samples/(plan+'.metallib'),samples/(plan+'t.metallib'))
def stages(tag,mode):
    p=stats/tag;meta=json.loads((p/'meta.json').read_text())
    times=timing(meta,p);n=meta['sets'];measures=defaultdict(list)
    for r in read(p/'times.csv'):
        w=meta['kinds'][int(r['index'])]
        c0,c1,g0,g1,a,b,u,v=map(int,[r[k] for k in 'c0 c1 g0 g1 first0 first1 next0 next1'.split()])
        assert 0.95*int(r['wall'])<c1-c0<=int(r['wall']) and g0<=a<b<=g1
        factor=1e-3*(c1-c0)/(g1-g0)/n
        assert (not u and not v) if '-' not in w else (a<=u<v<=g1 and b<=v)
        first=(b-a)*factor;next_=(v-u)*factor
        overlap=max(0,b-u)*factor if u else 0
        total=float(r['us']);left=total-first-next_+overlap
        assert left>=-0.01*total,(tag,w,total,first,next_)
        if int(r['trial']):measures[w].append((first,next_,left,total,overlap))
    rows=[]
    for w,v in measures.items():
        rows.append([tag,w,len(v),*[round(statistics.median(x),4) for x in zip(*v)],round(max(t[-1] for t in v),5),sum(t[-1]>0 for t in v)])
    store_table(p/'stages.csv','tag build samples first post remainder total overlap max_overlap overlapping',rows,mode)
    print(tag,[(x[1],*x[3:]) for x in rows],flush=True)
    return rows
if __name__=='__main__':
    if sys.argv[1]=='build':
        for plan in sys.argv[2:]:host(plan)
    else:
        for tag in sys.argv[2:]:stages(tag,sys.argv[1])
