"""One classification to seven full GPU consumers. One scratch reset and
one optional deferred writer. Reuse the existing replay setup and oracles.
"""
from many_model import *
from statistics import median
def driver_text():
    s=linked()
    a=s.index('    for(U j=0;j<8;j++){',s.index('    Entry h[320]={},s[8]'))
    b=s.index('    in.buf.at(117)[2416',a)
    c0=s.index('    for(auto &[idx,words]:in.buf)',b)
    d=s.index('    fprintf(stderr,"family sampler',c0)
    sampler=s[a:b].replace('in.compare','(6+si)').replace('uint64_t root[6]={};','')
    buffers=model.replace(s[c0:d],'root[4]=b.gpuAddress;','allRoots[0][4]=allRoots[1][4]=b.gpuAddress;')
    return s[:s.index('int main(')]+(code/'many_head.inc').read_text()+sampler+'    }\n'+buffers+(
            code/'many_encode.inc').read_text()+(code/'many_verify.inc').read_text()
def compile_driver():
    p=ma/'multi.mm';p.write_text(driver_text())
    sp.run(['xcrun','clang++','-std=c++17','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',
        '-I',fa,'-I',code,p,'-o',ma/'multi'],check=True)
methods=['stock','copy','col','auto','split','both']
def recipe(case):
    index=patterns.index(case);d=ma/case/'device'
    controls=settings()
    # The 19 layout holds every required resource with identical descriptor kind.
    superset=set(controls[-1][-1].read_text().splitlines())
    records=[]
    for ordinal,h,samp,extra,layout in controls:
        assert set(layout.read_text().splitlines())<=superset
        assert config(h,'mix',ordinal,280,'msc')[1]==1024  # check index-only dimension uses
        records.append(f'{ordinal} {h} {samp}\n')
    desc=''.join(records)
    libs=[]
    producer=c.bindings()[index%2]
    rank=ma/'many_rank.metallib'
    post=fa/'link-only18-18-280-0-0-msc-msc/post-voxel.metallib'
    assert sha(samples/'voxel.metallib')==sha(post)
    libs.extend([producer,rank,post])
    for _,h,*_ in controls:
        for route in ('msc','direct'):
            for slot in (0,1):
                lib=fa/'pso'/f'{h}-{route}-{slot}.metallib'
                assert sha(lib)==sha(stage(h,route+('-slot-voxel' if slot else '')))
                libs.append(lib)
    hashes={str(p):[sha(p),sha(Path(str(p)+'.archive')),sha(Path(str(p)+'.archive.bin'))] for p in libs}
    kinds=[route+'-'+method for route in ['msc','direct'] for method in methods]
    if index%2:kinds.reverse()
    trials=12
    cmd=list(map(str,[ma/'multi',d,controls[-1][-1],producer,rank,post,index,trials,ma/case,fa/'pso',*kinds]))
    env=dict(zip('STUDY_MODE STUDY_DISTANCE STUDY_SCALE STUDY_SLOPE'.split(),map(str,allcases['short'])))
    env.update(STUDY_MASK='1',STUDY_COMPARE='7')
    return desc,dict(cmd=cmd,env=env,libs=hashes,exe=sha(ma/'multi'),case=case,kinds=kinds,trials=trials,
                     model=c.record(ma/case/'model',1024))
def launch(case,mode):
    assert (ma/'multi.mm').read_text()==driver_text()
    d=ma/case/'device';log=mr/case/'device';meta=log/'meta.json'
    desc,spec=recipe(case)
    if mode=='run' and not meta.exists():
        d.mkdir();log.mkdir()
        (d/'classes.txt').write_text(desc)
        meta.write_text(json.dumps(spec,indent=2))
        with (log/'times.csv').open('w') as out,(log/'run.log').open('w') as err:
            sp.run(spec['cmd'],env=dict(os.environ,**spec['env']),stdout=out,stderr=err,timeout=180,check=True)
    assert (d/'classes.txt').read_text()==desc and json.loads(meta.read_text())==spec
    return d,log,spec
def review(case,mode):
    events,expected=reference(case,'audit')
    classes=membership(case)
    d,r,spec=launch(case,mode)
    kinds=spec['kinds'];trials=spec['trials']
    values=read(r/'times.csv');blob=(d/'stream.bin').read_bytes()
    assert len(values)==(trials+1)*len(kinds) and len(blob)==4096*len(values)
    samples=defaultdict(list);stages=defaultdict(list);order=[];results=[];images=[]
    last=0
    for i,q in enumerate(values):
        trial,position=divmod(i,len(kinds))
        build=kinds[(trial+position)%len(kinds)]
        assert trial==int(q['trial']) and position==int(q['position']) and build==q['build']
        a,b,us=(float(q[x]) for x in ('start','end','us'))
        assert last<=a<b and abs((b-a)*1e6-us)<1.e-4
        last=b
        c0,c1,g0,g1=(int(q[x]) for x in ('c0','c1','g0','g1'))
        assert g0==c0<g1==c1 and c1-c0<=int(q['wall']) and us*1000<=int(q['wall'])*1.02
        windows=[];end=0
        for label in ('cls','rank','gather','post'):
            lo=int(q[label+'0']);hi=int(q[label+'1'])
            if not lo:assert hi==0 and label in ('rank','post')
            else:
                assert g0<=lo<hi<=g1 and hi>=end
                end=hi
            windows.append((hi-lo)/1000)
        method=build.split('-')[1]
        assert bool(windows[1])==(method not in ('stock','split'))
        assert bool(windows[3])==(method in ('split','both'))
        if trial:samples[build].append(us);stages[build].append(windows)
        part=blob[i*4096:(i+1)*4096];offset=0;totals=[]
        for ordinal,group in classes.items():
            if not group:continue
            chunk=part[offset:offset+4*len(group)];offset+=len(chunk)
            keys=struct.unpack(f'<{len(group)}I',chunk)
            assert sorted(keys)==group
            metrics=c.metrics(keys)
            order.append([trial,build,ordinal,len(keys),*metrics,hashlib.sha256(chunk).hexdigest()])
        assert offset==4096
    store_table(r/'order.csv','trial build ordinal count pairs distance row adjacent down sha',order,mode)
    for k in kinds:
        route,method=k.split('-');times=samples[k];base=samples[route+'-stock']
        for trial in [0,trials]:
            for slot,buf in expected.items():
                path=d/f'{k}-{trial}-{slot}.bin'
                want=hashlib.sha256(buf).hexdigest();actual=sha(path)
                images.append([k,trial,slot,len(buf),want,actual,int(want==actual)])
                if want!=actual:
                    got=path.read_bytes()
                    first=next(i for i,(x,y) in enumerate(zip(buf,got)) if x!=y)
                    print('unexpected',k,trial,slot,first,flush=True)
        if method in ('split','both'):
            check_spans(d,k,events,[expected[284],expected[283]],'span6layers')
        results.append([case,k,med(times),relative(times,base),relative(times,samples['msc-stock']),
            sum(x<y for x,y in zip(times,base)),*[med(s) for s in zip(*stages[k])],sha(d/'stream.bin')])
    store_table(r/'images.csv','build trial slot bytes expected measured equal',images,mode)
    assert all(x[-1] for x in images)
    print(case,[(x[1],x[2],x[3]) for x in results],flush=True)
    store_table(r/'results.csv',columns_many,results,mode)
    return results
columns_many='case build us vs_route vs_msc wins class_us rank_us gather_us writer_us stream'
def verify(mode,names):
    rows=[]
    for case in names or patterns:rows.extend(review(case,mode))
    if not names:store_table(mr/'results.csv',columns_many,rows,mode)
if __name__=='__main__':
    if sys.argv[1]=='build':compile_driver()
    else:verify(sys.argv[1],sys.argv[2:])
