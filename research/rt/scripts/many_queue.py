"""Queue a rotation before waiting, include captures outside the timed commands."""
from many_device import *
import many_device as single
ba=ma/'burst';br=mr/'burst'
for p in (ba,br):p.mkdir(exist_ok=True)
def queue_source():
    s=driver_text()
    s=model.replace(s,'    auto samples=preset(dev);','')
    initial=s.index('    for(U trial=0;trial<=reps;trial++)')
    start=s.index('        U i=(trial+j)%count;',initial)
    choice=s[start:s.index('        NSMutableArray<State> *pipeline=',start)]
    before=s[:initial]+r'''    NSArray<Buffer> *targets=@[cls.raw[@278],cls.raw[@279],cls.raw[@280],cls.raw[@281],rank.result,rank.status,ranges];
    auto poison=[dev newBufferWithBytes:cold.buf.at(280).data() length:1024*32*4 options:0];assert(poison);
    for(U trial=0;trial<=reps;trial++)@autoreleasepool{
        NSMutableArray<id<MTLCommandBuffer>> *batch=[NSMutableArray array];
        NSMutableArray<id<MTLCounterSampleBuffer>> *timestamps=[NSMutableArray array];
        NSMutableArray<NSArray<Buffer>*> *payloads=[NSMutableArray array];
        NSMutableArray<NSDictionary<NSNumber*,Texture>*> *bookends=[NSMutableArray array];
        cls.init(cold);rank.reset();
        memset(ranges.contents,0x76,ranges.length);
        for(U j=0;j<count;j++)@autoreleasepool{
        auto samples=preset(dev);[timestamps addObject:samples];
'''
    core=s[start:s.index('        auto t0=clock_gettime_nsec_np',start)]
    core=model.replace(core,'        cls.init(cold);rank.reset();','')
    core=model.replace(core,'        memset(ranges.contents,0x76,ranges.length);','')
    core=model.replace(core,'[clear endEncoding];[prep commit];[prep waitUntilCompleted];check(prep.status==MTLCommandBufferStatusCompleted,prep.error);',r'''for(U slot:{279,280})[clear copyFromBuffer:poison sourceOffset:0 toBuffer:cls.raw[@(slot)] destinationOffset:guard size:poison.length];
        [clear fillBuffer:rank.result range:NSMakeRange(guard,rank.result.length-2*guard) value:0xab];
        [clear fillBuffer:rank.status range:NSMakeRange(guard,128) value:0x7b];
        [clear fillBuffer:ranges range:NSMakeRange(guard,nbytes) value:0x76];
        [clear endEncoding];''')
    finish=s[s.index('        double a=cmd.GPUStartTime'):s.index('            auto readback=[q commandBuffer];')]
    tail=s[s.index('            for(auto &[idx,im]:in.tex)if(im.kind>=4096){'):]
    tail=model.replace(tail,'transfer(im.kind==4100?back[@(idx)]:outputs[@(idx)],im,false);','transfer(frames[@(idx)],im,false);')
    tail=model.replace(tail,'    assert(stream.length','    }\n    assert(stream.length')
    return before+core+(code/'many_queue.inc').read_text()+choice+finish+tail
def compile_queue():
    p=ba/'multi.mm';p.write_text(queue_source())
    sp.run(['xcrun','clang++','-std=c++17','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',
        '-I',fa,'-I',code,p,'-o',ba/'multi'],check=True)
def queue_recipe(case):
    desc,spec=recipe(case)
    spec['cmd'][:2]=[str(ba/'multi'),str(ba/case/'device')]
    spec['exe']=sha(ba/'multi')
    return desc,spec
def queue_review(case,mode):
    for p in (ba/case,br/case):p.mkdir(exist_ok=True)
    start=using(single.launch,ma=ba,mr=br,recipe=queue_recipe,driver_text=queue_source)
    return using(single.review,launch=start)(case,mode)
def batch(mode,names):
    rows=[]
    for case in names or patterns:rows.extend(queue_review(case,mode))
    if not names:store_table(br/'results.csv',columns_many,rows,mode)
if __name__=='__main__':
    if sys.argv[1]=='build':compile_queue()
    else:batch(sys.argv[1],sys.argv[2:])
