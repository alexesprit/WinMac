"""Derive a private copy of the order driver. Each timed command includes
the optional clear, first compute, encoder dependency and second compute.
"""
from defer_volume import *
def host():
    s=(out/'order.mm').read_text()
    def edit(x,y):
        nonlocal s
        assert s.count(x)==1,x
        s=s.replace(x,y)
    k='    Entry h[320]={},s[8]={};'
    edit(k,'''    NSError *why=nil;
    NSString *post=[dest stringByAppendingPathComponent:@"post.metallib"];
    auto library=[dev newLibraryWithURL:[NSURL fileURLWithPath:post] error:&why];
    check(library && library.functionNames.count==1,why);
    auto after=[MTLComputePipelineDescriptor new];
    after.computeFunction=[library newFunctionWithName:@"reference"];
    after.requiredThreadsPerThreadgroup=shape;after.maxTotalThreadsPerThreadgroup=32;
    studyArchive(dev,after,post);
    auto writer=[dev newComputePipelineStateWithDescriptor:after options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&why];
    check(writer && writer.threadExecutionWidth==32 && writer.staticThreadgroupMemoryLength==0,why);
    constexpr U nbytes=116*32*48,guard=256;
    NSMutableArray<id<MTLBuffer>> *lists=[NSMutableArray array];
'''+k)
    k='        [heaps addObject:[dev newBufferWithBytes:h length:sizeof(h) options:0]];'
    edit(k,'''        id<MTLBuffer> rows=[dev newBufferWithLength:nbytes+2*guard options:MTLResourceStorageModeShared];
        assert(rows && rows.gpuAddress%16==0);
        memset(rows.contents,0xb7,rows.length);
        [lists addObject:rows];
        h[319]={rows.gpuAddress+guard,0,nbytes};
'''+k)
    k='        NSString *tag=[[@(argv[6+i]) lastPathComponent] stringByDeletingPathExtension];'
    edit(k,'''        NSString *build=[[@(argv[6+i]) lastPathComponent] stringByDeletingPathExtension];
        bool split=![build isEqualToString:@"msc"] && ![build isEqualToString:@"direct"];
        NSString *tag=@(getenv("STUDY_LIST"));''')
    edit('        auto cmd=[q commandBuffer];auto e=[cmd computeCommandEncoder];','''        auto cmd=[q commandBuffer];
        if(split){
            auto zero=[cmd blitCommandEncoder];
            for(id<MTLBuffer> v in lists)[zero fillBuffer:v range:NSMakeRange(guard,nbytes) value:0];
            [zero endEncoding];
        }
        auto e=[cmd computeCommandEncoder];''')
    k='            [e setBuffer:heaps[l] offset:0 atIndex:0];'
    edit(k,k+'''
            if(split)[e useResource:lists[l] usage:MTLResourceUsageWrite];''')
    k='        auto t0=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);'
    edit(k,'''        if(split){
            auto p=[cmd computeCommandEncoder];
            [p setComputePipelineState:writer];
            U flags[4]={0,0,68,0};
            [p setBytes:flags length:sizeof(flags) atIndex:1];
            for(U l=0;l<repeat;l++){
                [p setBuffer:lists[l] offset:guard atIndex:0];
                [p setTexture:outputs[l][@284] atIndex:0];
                [p setTexture:outputs[l][@283] atIndex:1];
                [p dispatchThreadgroups:MTLSizeMake(116,1,1) threadsPerThreadgroup:shape];
            }
            [p endEncoding];
        }
'''+k)
    k='        if(trial!=reps)continue;'
    edit(k,'''        for(id<MTLBuffer> v in lists){
            auto base=(const unsigned char*)v.contents;
            for(U b=0;b<guard;b++)assert(base[b]==0xb7 && base[b+guard+nbytes]==0xb7);
        }
        if(split){
            NSString *file=[dest stringByAppendingPathComponent:[build stringByAppendingString:@".records"]];
            for(U l=0;l<repeat;l++){
                auto bytes=[NSData dataWithBytesNoCopy:(char*)lists[l].contents+guard length:nbytes freeWhenDone:NO];
                if(!trial && !l)check([bytes writeToFile:file atomically:YES],file);
                else check([bytes isEqualToData:[NSData dataWithContentsOfFile:file options:NSDataReadingMappedIfSafe error:nil]],file);
            }
        }
'''+k)
    (tmp/'driver.mm').write_text(s)
    for n in (0,1):
        sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17',f'-DSTUDY_PRIVATE={n}','-I',root/'rt/src','-framework','Foundation','-framework','Metal',tmp/'driver.mm','-o',tmp/f'driver{n}'],check=True)
if __name__=='__main__':host()
