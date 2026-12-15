"""Use the earlier three one-byte reduction controls to distinguish loading paths."""
from tt_cache import recognize
from tt_identity import make as donors,a,e,root,dest,extract,sha,save,sp
from pathlib import Path
from collections import Counter
import json,struct,sys,csv,hashlib
folder=a/'library'
raw=root/'agx/raw/library'
for d in folder,raw:d.mkdir(exist_ok=True)
host=folder/'library'
def digest(b):return hashlib.sha256(b).hexdigest()
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def source():
    t=(a/'probe.m').read_text()
    before=t[:t.index('int main')]
    run=t[t.index('        id<MTLBuffer> input'):].replace('        if (argc == 7) [capture stopCapture];','')
    return before+r'''int main(int argc,const char **argv) {
    assert(argc>=5);
    @autoreleasepool {
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        check(device!=nil,@"device",nil);
        NSError *error=nil;
        NSURL *url=[NSURL fileURLWithPath:@(argv[2])];
        id<MTLLibrary> lib=nil;
        if(!strcmp(argv[1],"url")){
            lib=[device newLibraryWithURL:url error:&error];
        }else{
            NSData *b=[NSData dataWithContentsOfURL:url options:0 error:&error];
            check(b!=nil,@"file",error);
            dispatch_data_t data=dispatch_data_create(b.bytes,b.length,dispatch_get_main_queue(),DISPATCH_DATA_DESTRUCTOR_DEFAULT);
            lib=[device newLibraryWithData:data error:&error];
        }
        check(lib!=nil,@"library",error);
        fprintf(stderr,"names %s\n",lib.functionNames.description.UTF8String);
        check(lib.functionNames.count==1,@"count",nil);
        MTLComputePipelineDescriptor *pipeline=[MTLComputePipelineDescriptor new];
        pipeline.computeFunction=[lib newFunctionWithName:lib.functionNames.firstObject];
        check(pipeline.computeFunction!=nil,@"function",nil);
        NSMutableArray *archives=[NSMutableArray array];
        for(int k=5;k<argc;k++){
            MTLBinaryArchiveDescriptor *desc=[MTLBinaryArchiveDescriptor new];
            desc.url=[NSURL fileURLWithPath:@(argv[k])];
            id<MTLBinaryArchive> archive=[device newBinaryArchiveWithDescriptor:desc error:&error];
            check(archive!=nil,@"binary",error);
            [archives addObject:archive];
        }
        if(archives.count>0)pipeline.binaryArchives=archives;
        if(!strcmp(argv[3],"save")){
            id<MTLBinaryArchive> archive=[device newBinaryArchiveWithDescriptor:[MTLBinaryArchiveDescriptor new] error:&error];
            check(archive!=nil,@"fresh",error);
            check([archive addComputePipelineFunctionsWithDescriptor:pipeline error:&error],@"add",error);
            check([archive serializeToURL:[NSURL fileURLWithPath:@(argv[4])] error:&error],@"save",error);
            pipeline.binaryArchives=@[archive];
        }
        MTLPipelineOption options=!strcmp(argv[3],"plain")?MTLPipelineOptionNone:MTLPipelineOptionFailOnBinaryArchiveMiss;
        id<MTLComputePipelineState> state=[device newComputePipelineStateWithDescriptor:pipeline options:options reflection:nil error:&error];
        check(state!=nil,@"pipeline",error);
        assert(state.threadExecutionWidth==32 && state.maxTotalThreadsPerThreadgroup>=64);
        id<MTLCommandQueue> queue=[device newCommandQueue];
'''+run
def build(task):
    src=host.with_suffix('.m')
    if task=='run' and not host.exists():
        src.write_text(source())
        sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',src,'-o',host],check=True)
    assert src.read_text()==source()
    save(raw/'host.csv','parent source executable',[[sha(a/'probe.m'),sha(src),sha(host)]],task)
mains={k:(dest/(k+'.bin')).read_bytes() for k in ['rsum','rmin','rmax']}
source_lib=a/'cross/rsum.metallib'
def inputs(task):
    data=[]
    x={'flat':source_lib}
    body=source_lib.read_bytes()
    for kind,k,p in donors('audit'):
        b=p.read_bytes()
        start,n=struct.unpack_from('<QQ',body,72)
        wrapper=body[start:start+n]
        copies=b.count(wrapper)
        assert b.count(body)==int(kind!='thin') and b.count(b'MTLB')==copies
        assert copies==dict(thin=0,device=2,packaged=1)[kind] and b.count(mains[k])==1
        data.append([kind,k,len(b),sha(p),sha(source_lib),copies,digest(wrapper),digest(mains[k])])
        x[kind+'-'+k]=p
    save(raw/'inputs.csv','type reduction bytes archive library copies wrapper main',data,task)
    return x
def execute(task,label,args,d,exe=host):
    dest0=d/(label+'.out');log=d/(label+'.log');stamp=d/(label+'.json')
    cmd=[str(v) for v in [exe,*args]]
    if task=='run' and not stamp.exists():
        t=sp.run(cmd,capture_output=True,timeout=30)
        assert t.returncode in [0,1],(cmd,t.returncode,t.stderr[:400])
        dest0.write_bytes(t.stdout);log.write_bytes(t.stderr)
        stamp.write_text(json.dumps(dict(argv=cmd,status=t.returncode,out=sha(dest0),log=sha(log)),indent=1))
    meta=json.loads(stamp.read_text())
    assert cmd==meta['argv'] and sha(dest0)==meta['out'] and sha(log)==meta['log']
    return meta['status'],dest0.read_bytes(),log.read_text()
def invoke(task,records,group,runid,item,method,option,*extra):
    label=f'{group}-{runid:03}'
    dst=folder/(label+'.archive')
    args=[method,records[item],option,dst,*[records[k] for k in extra]]
    status,b,log=execute(task,label,args,raw)
    result=''
    if status:
        assert not b and ('library: ' in log or 'pipeline: ' in log),log[:210]
        result='library' if 'library: ' in log else 'pipeline'
    else:
        result=recognize(b)
        assert 'names ' in log
    rebuilt=''
    if option=='save' and not status:
        if task=='run' and not dst.with_suffix('.bin').exists():extract(dst)
        code=dst.with_suffix('.bin').read_bytes()
        rebuilt,=[k for k,v in mains.items() if code==v]
        assert dst.read_bytes().count(code)==1 and result==rebuilt
    return [label,item,method,option,' '.join(extra),status,result,rebuilt,digest(b),digest(log.encode()),sha(dst) if dst.exists() else '']
def first(records):
    for item in records:
        for method in ('url','data'):
            for option in ('plain','strict','save'):yield item,method,option
def panel(task,group,jobs):
    records=inputs('audit')
    results=[]
    for i,opts in enumerate(jobs(records)):
        r=invoke(task,records,group,i,*opts)
        results.append(r)
        print(*r[:8],flush=True)
    save(raw/(group+'.csv'),'id file method option explicit status output saved bytes log archive',results,task)
    print(group,len(results),Counter((x[1].split('-')[0],x[3],x[6],x[7]) for x in results))
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:
        if step=='build':build(task);inputs(task)
        elif step=='first':panel(task,'first',first)
        else:raise ValueError(step)
