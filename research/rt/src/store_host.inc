// Uses the original texture functions and archive helper from whole_device.mm.
// dir, slots, mode, repetitions, shared/private, depth, library, case names
int main(int argc,char **argv){@autoreleasepool{
    assert(argc>=10);
    NSString *dest=@(argv[1]);U mode=atoi(argv[3]),reps=atoi(argv[4]);
    const bool usePrivate=atoi(argv[5]);
    U depth=atoi(argv[6]),count=argc-8;
    assert(count>=2 && (depth==72 || depth==86) && reps>0 && reps<=20);
    Inputs in(argv[2],mode);
    auto dev=MTLCreateSystemDefaultDevice();
    auto q=[dev newCommandQueue];assert(q);
    NSError *error=nil;
    NSString *path=@(argv[7]);
    id<MTLLibrary> lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];
    check(lib&&lib.functionNames.count==1,error);
    auto d=[MTLComputePipelineDescriptor new];
    d.computeFunction=[lib newFunctionWithName:@"reference"];
    auto shape=MTLSizeMake(8,4,1);d.requiredThreadsPerThreadgroup=shape;
    d.maxTotalThreadsPerThreadgroup=32;
    studyArchive(dev,d,path);
    auto ps=[dev newComputePipelineStateWithDescriptor:d options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&error];
    check(ps && ps.threadExecutionWidth==32 && ps.staticThreadgroupMemoryLength==0,error);
    fprintf(stderr,"width=32 shared=0 private %u copies 8\n",usePrivate);
    constexpr U repeat=8;
    NSMutableArray<id<MTLBuffer>> *cases=[NSMutableArray array];
    std::vector<std::array<U,4>> flags;
    for(U i=0;i<count;i++){
        NSString *tag=@(argv[8+i]);
        auto file=[dest stringByAppendingPathComponent:[tag stringByAppendingString:@".bin"]];
        auto bytes=[NSData dataWithContentsOfFile:file];
        assert(bytes.length==48*32768);
        [cases addObject:[dev newBufferWithBytes:bytes.bytes length:bytes.length options:0]];
        bool turn=[tag hasSuffix:@"-axis"];
        assert(!turn || depth==86);
        flags.push_back({turn?1u:0u,[tag hasPrefix:@"team-"]?1u:0u,68,0});
    }
    NSMutableArray<id<MTLTexture>> *output=[NSMutableArray array];
    NSMutableDictionary<NSNumber*,id<MTLTexture>> *initial=[NSMutableDictionary dictionary];
    NSMutableDictionary<NSNumber*,id<MTLTexture>> *stage=[NSMutableDictionary dictionary];
    for(U slot:{284,283}){
        auto &im=in.tex.at(slot);
        assert(im.w==86 && im.h==43 && im.d==72);
        im.d=depth;im.data.resize(im.w*im.h*im.d,im.data.at(0));
        initial[@(slot)]=makeImage(dev,q,slot,im);
        stage[@(slot)]=makeImage(dev,q,slot,im);
        for(U l=0;l<repeat;l++){
            auto td=[MTLTextureDescriptor new];td.textureType=MTLTextureType3D;
            td.pixelFormat=MTLPixelFormatRGBA32Float;
            td.usage=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite;
            td.width=im.w;td.height=im.h;td.depth=im.d;
            td.storageMode=usePrivate?MTLStorageModePrivate:MTLStorageModeShared;
            id<MTLTexture> t=[dev newTextureWithDescriptor:td];check(t!=nil,@"store output");
            [output addObject:t];
        }
    }
    printf("trial,position,index,us,begin,end,wall\n");
    for(U trial=0;trial<=reps;trial++)for(U j=0;j<count;j++)@autoreleasepool{
        U i=(trial+j)%count;
        auto prep=[q commandBuffer];auto blit=[prep blitCommandEncoder];
        for(U l=0;l<2*repeat;l++)[blit copyFromTexture:initial[@(284-l/repeat)] toTexture:output[l]];
        [blit endEncoding];[prep commit];[prep waitUntilCompleted];
        check(prep.status==MTLCommandBufferStatusCompleted,prep.error);
        auto cmd=[q commandBuffer];auto e=[cmd computeCommandEncoder];
        [e setComputePipelineState:ps];
        [e setBuffer:cases[i] offset:0 atIndex:0];[e setBytes:flags[i].data() length:16 atIndex:1];
        for(U l=0;l<repeat;l++){
            [e setTexture:output[l] atIndex:0];[e setTexture:output[l+repeat] atIndex:1];
            [e dispatchThreadgroups:MTLSizeMake(1024,1,1) threadsPerThreadgroup:shape];
        }
        [e endEncoding];
        auto t0=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
        [cmd commit];[cmd waitUntilCompleted];
        auto t1=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
        check(cmd.status==MTLCommandBufferStatusCompleted,cmd.error);
        double a=cmd.GPUStartTime,b=cmd.GPUEndTime;
        check(a>0 && b>a && (b-a)*1e9<1.02*(t1-t0),@"command clocks");
        printf("%u,%u,%u,%.8f,%.12f,%.12f,%llu\n",trial,j,i,1e6*(b-a)/repeat,a,b,t1-t0);
        if(trial!=reps)continue;
        for(U l=0;l<2*repeat;l++)@autoreleasepool{
            U slot=284-l/repeat;
            auto finish=[q commandBuffer];auto copy=[finish blitCommandEncoder];
            [copy copyFromTexture:output[l] toTexture:stage[@(slot)]];
            [copy endEncoding];[finish commit];[finish waitUntilCompleted];
            check(finish.status==MTLCommandBufferStatusCompleted,finish.error);
            auto &im=in.tex.at(slot);transfer(stage[@(slot)],im,false);
            NSString *file=[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"gpu-%u-%u.bin",i,slot]];
            auto data=[NSData dataWithBytesNoCopy:im.data.data() length:16*im.data.size() freeWhenDone:NO];
            if(!(l%repeat))check([data writeToFile:file atomically:YES],file);
            else check([data isEqualToData:[NSData dataWithContentsOfFile:file options:NSDataReadingMappedIfSafe error:nil]],file);
        }
    }
}}
