"""Can multiple strict PSOs of the same MTLFunction and descriptor actually run distinct code?
Use only three compiler-generated reductions on the original 64-thread synthetic probe."""
from tt_device import e,l,a,root,save,sha
from corpus import cases,dest,extract
import csv,subprocess as sp,struct,sys
def driver():
    s=(a/'probe.m').read_text()
    data=s[s.index('        id<MTLBuffer> input'):s.index('        if (argc == 7) [capture stopCapture];')]
    tail=s[s.index('        fwrite(output.contents'):]
    s=s[:s.index('        BOOL load =')].replace('argc < 6 || argc > 7','argc < 5')
    return s+r'''        NSMutableArray<id<MTLComputePipelineState>> *states=[NSMutableArray array];
        NSMutableArray *files=[NSMutableArray array];
        id<MTLCommandQueue> queue=[device newCommandQueue];
        for(int j=4;j<argc;j++){
            MTLBinaryArchiveDescriptor *ad=[MTLBinaryArchiveDescriptor new];
            ad.url=[NSURL fileURLWithPath:@(argv[j])];
            auto archive=[device newBinaryArchiveWithDescriptor:ad error:&error];
            check(archive!=nil,@"open",error);
            [files addObject:archive];
            pipeline.binaryArchives=@[archive];
            auto state=[device newComputePipelineStateWithDescriptor:pipeline
                options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&error];
            check(state!=nil,@"strict hit",error);
            assert(state.threadExecutionWidth==32 && state.maxTotalThreadsPerThreadgroup>=64);
            [states addObject:state];
        }
        // All states coexist before the first dispatch. Execute twice in opposite orders.
        for(unsigned pass=0;pass<2;pass++) for(NSUInteger j=0;j<states.count;j++) @autoreleasepool {
        auto state=states[pass?states.count-1-j:j];
'''+data.replace('= input.contents;', '= (float*)input.contents;')+tail.replace('    }\n}', '        }\n    }\n}')
def make(mode):
    src=e/'identity.mm'
    if mode=='build':
        src.write_text(driver())
        sp.run(['xcrun','clang++','-std=c++17','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',e/'identity'],check=True)
    assert src.read_text()==driver()
    files={'device':dest/'rsum.archive','packaged':e/'rsum.archive','thin':a/'cross/rsum-g17s.gpu'}
    original=(dest/'rsum.bin').read_bytes()
    variants=[]
    for kind,path in files.items():
        body=path.read_bytes()
        assert body.count(original)==1
        for key in ['rsum','rmin','rmax']:
            donor=(dest/(key+'.bin')).read_bytes()
            delta=[i for i,(x,y) in enumerate(zip(original,donor)) if x!=y]
            assert len(donor)==len(original) and delta==([] if key=='rsum' else [46])
            out=e/(kind+'-'+key+path.suffix)
            wanted=body.replace(original,donor)
            if mode=='build':out.write_bytes(wanted);assert extract(out)==donor
            assert out.read_bytes()==wanted and out.with_suffix('.bin').read_bytes()==donor
            variants.append((kind,key,out))
    return variants
def run(mode):
    tests=make(mode)
    if mode=='build':return
    rows=[]
    for order,data in enumerate([tests,tests[::-1],tests[1::3]+tests[2::3]+tests[::3]]):
        log=l/f'identity-{order}.log';stream=log.with_suffix('.out')
        if mode=='run' and not stream.exists():
            with stream.open('wb') as dst,log.open('w') as err:
                sp.run([e/'identity',dest/'rsum.metal','test','0',*[p for k,t,p in data]],stdout=dst,stderr=err,check=True,timeout=60)
        buf=stream.read_bytes()
        assert len(buf)==2*2048*len(data)
        for i,(kind,key,p) in enumerate(data+data[::-1]):
            out=buf[2048*i:2048*i+2048];hits=[]
            for m in ('rsum','rmin','rmax'):
                model=[0xcccccccc]*512;model[::8]=cases[m][1]
                if list(struct.unpack('<512I',out))==model:hits.append(m)
            assert len(hits)==1
            rows.append([order,i,kind,key,hits[0],int(hits[0]==key),sha(p),sha(stream)])
    save(l/'identity.csv','order dispatch source expected actual exact archive results',rows,mode)
    print(len(rows),sum(q[5] for q in rows),'expected outputs')
if __name__=='__main__':run(sys.argv[1])
