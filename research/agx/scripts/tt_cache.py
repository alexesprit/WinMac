"""Scope the synthetic first-body effect to object identity or matching keys.
Arguments to existing identity harness stay unchanged, using extra paths only
via environment variables. All words and the holes between results are checked."""
from tt_identity import *
import os,collections,shutil
def cache_driver():
    src=driver()
    return src.replace('        for(int j=4;',r'''        auto old=pipeline.computeFunction;
        int level=atoi(getenv("TEST_MODE"));
        NSMutableArray *libraries=[NSMutableArray array], *functions=[NSMutableArray array];
        for(int j=4;''').replace('            pipeline.binaryArchives',r'''            auto instance=library;
            if(level==3) instance=[device newLibraryWithSource:source options:options error:&error];
            if(level>=4) {
                NSString *path=@(getenv([[NSString stringWithFormat:@"TEST_LIB_%d",j] UTF8String]));
                instance=[device newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];
            }
            check(instance!=nil,@"fresh library",error);
            [libraries addObject:instance];
            pipeline=[MTLComputePipelineDescriptor new];
            pipeline.computeFunction=(level>=2?[instance newFunctionWithName:@(argv[2])]:old);
            check(pipeline.computeFunction!=nil,@"fresh function",nil);
            [functions addObject:pipeline.computeFunction];
            pipeline.binaryArchives''').replace('            [states addObject:state];',r'''            [states addObject:state];
            MTLResourceID rid=state.gpuResourceID,baseline=states[0].gpuResourceID;
            fprintf(stderr,"equal,%d,%d,%d,%d,%d\n",j-4,instance==libraries[0],
                pipeline.computeFunction==functions[0],state==states[0],!memcmp(&rid,&baseline,sizeof rid));''')
def build(mode):
    p=e/'cache.mm'
    if mode=='build':
        p.write_text(cache_driver())
        sp.run(['xcrun','clang++','-std=c++17','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',p,'-o',e/'cache'],check=True)
    assert p.read_text()==cache_driver()
    for i in range(9):
        sink=e/f'copy-{i}.metallib'
        ref=a/'cross/rsum.metallib'
        if mode=='build':shutil.copyfile(ref,sink)
        assert sha(sink)==sha(ref)
def orderings(tests):return [tests,tests[::-1],tests[1::3]+tests[2::3]+tests[::3]]
def recognize(out):
    assert len(out)==2048
    hits=[]
    for m in ['rsum','rmin','rmax']:
        model=[0xcccccccc]*512;model[::8]=cases[m][1]
        if tuple(model)==struct.unpack('<512I',out):hits.append(m)
    assert len(hits)==1
    return hits[0]
def invoke(mode,key,level,data):
    stem=l/('cache-'+key)
    log=stem.with_suffix('.log');out=stem.with_suffix('.out')
    env=dict(os.environ,TEST_MODE=str(level))
    files=[]
    for i,(kind,k,p) in enumerate(data):
        lib=(a/'cross'/(k+'.metallib')) if level==5 else e/f'copy-{i}.metallib'
        env[f'TEST_LIB_{4+i}']=str(lib)
        files.append(lib)
    if mode=='run' and not out.exists():
        with out.open('wb') as buf,log.open('w') as err:
            sp.run([e/('cache' if level else 'identity'),dest/'rsum.metal','test','0',*[p for _,_,p in data]],check=True,
                   timeout=60,env=env,stdout=buf,stderr=err)
    b=out.read_bytes()
    assert len(b)==4096*len(data),(len(b),log)
    eq=[v[2:] for v in csv.reader(log.open()) if v[0]=='equal'] if level else [['na']*4 for _ in data]
    assert len(eq)==len(data)
    row=[]
    for i,(kind,k,p) in enumerate(data+data[::-1]):
        u=i if i<len(data) else 2*len(data)-1-i
        actual=recognize(b[2048*i:2048*(i+1)])
        if level in (0,5):assert actual==k
        row.append([key,level,i,kind,k,actual,int(actual==k),int(actual==data[0][1]),*eq[u],sha(p),
                    sha(files[u]) if level>=4 else '-',sha(out)])
    return row
def run_cache(mode):
    tests=make('audit');build(mode)
    if mode=='build':return
    rows=[]
    for i,t in enumerate(tests):rows+=invoke(mode,'single'+str(i),0,[t])
    for n in [1,2,3,4,5]:
        plan=tests if n<5 else [('distinct',k,dest/(k+'.archive')) for k in ['rsum','rmin','rmax']]
        for i,data in enumerate(orderings(plan)):
            rows+=invoke(mode,f'set{n}-{i}',n,data)
    save(l/'cache.csv','process mode dispatch origin donor actual exact first lib_eq fn_eq state_eq rid_eq archive library stream',rows,mode)
    for n in range(6):
        s=[v for v in rows if n==v[1]]
        print(n,len(s),sum(v[6] for v in s),'exact',sum(v[7] for v in s),'first',collections.Counter(tuple(v[8:12]) for v in s))
if __name__=='__main__':run_cache(sys.argv[1])
