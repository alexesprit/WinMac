    constexpr U guard=4096,nbytes=772096;
    auto ranges=[dev newBufferWithLength:nbytes+2*guard options:0];
    check(ranges!=nil,@"ranges");
    auto args=cls.raw[@281];
    auto input=cls.raw[@280];auto texture=cls.views[@280];
    U init[256]={};for(U i=0;i<32;i++)init[i*8+1]=init[i*8+2]=1;
    auto zero=[dev newBufferWithBytes:init length:sizeof(init) options:0];
    check(zero!=nil,@"counter header");
    NSMutableDictionary<NSNumber*,Texture> *outputs=[NSMutableDictionary dictionary],*back=[NSMutableDictionary dictionary];
    for(auto &[i,im]:in.tex)if(im.kind>=4096){
        Texture target=nil;
        if(im.kind==4100){
            auto d=[MTLTextureDescriptor new];
            d.textureType=MTLTextureType3D;d.pixelFormat=MTLPixelFormatRGBA32Float;
            d.width=im.w;d.height=im.h;d.depth=im.d;
            d.usage=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite;d.storageMode=MTLStorageModePrivate;
            target=[dev newTextureWithDescriptor:d];
            back[@(i)]=makeImage(dev,q,i,im);
        }else target=makeImage(dev,q,i,im);
        check(target!=nil,@(i));outputs[@(i)]=target;h[i].resource=target.gpuResourceID._impl;
    }
    assert(outputs.count==10 && back.count==2);
    h[273]={input.gpuAddress+guard,texture.gpuResourceID._impl,32*1024*4};
    auto plain=[dev newBufferWithBytes:h length:sizeof(h) options:0];
    h[273]={rank.result.gpuAddress+guard,rank.view.gpuResourceID._impl,32*1024*4};
    auto ordered=[dev newBufferWithBytes:h length:sizeof(h) options:0];
    check(plain&&ordered,@"heaps");
    NSMutableData *stream=[NSMutableData data];
    printf("trial,position,build,us,start,end,wall,c0,c1,g0,g1,cls0,cls1,rank0,rank1,gather0,gather1,post0,post1\n");
    for(U trial=0;trial<=reps;trial++)for(U j=0;j<count;j++)@autoreleasepool{
        U i=(trial+j)%count;
        NSString *build=@(argv[i+10]);
        auto parts=[build componentsSeparatedByString:@"-"];
        NSString *route=parts.firstObject,*method=parts.lastObject;
        bool split=[method isEqualToString:@"split"]||[method isEqualToString:@"both"];
        U order=[method isEqualToString:@"row"]?1:([method isEqualToString:@"col"]||[method isEqualToString:@"both"]||[method isEqualToString:@"auto"]||[method isEqualToString:@"copy"])?2:0;
        U threshold=[method isEqualToString:@"auto"]?512:[method isEqualToString:@"copy"]?1025:0;
        NSMutableArray<State> *pipeline=states[[NSString stringWithFormat:@"%@-%u",route,U(split)]];
        assert(pipeline.count==7);
        cls.init(cold);rank.reset();
        memset(ranges.contents,0x76,ranges.length);
        auto prep=[q commandBuffer];auto clear=[prep blitCommandEncoder];
        for(NSNumber *idx in outputs)[clear copyFromTexture:images[idx] toTexture:outputs[idx]];
        [clear endEncoding];[prep commit];[prep waitUntilCompleted];check(prep.status==MTLCommandBufferStatusCompleted,prep.error);
        auto cmd=[q commandBuffer];
        auto pre=[cmd blitCommandEncoder];
        for(U slot:{278,281})[pre copyFromBuffer:zero sourceOffset:0 toBuffer:cls.raw[@(slot)] destinationOffset:guard size:1024];
        if(split)[pre fillBuffer:ranges range:NSMakeRange(guard,nbytes) value:0];
        [pre endEncoding];
        auto classify=encoder(cmd,samples,0);cls.encode(classify,producer);[classify endEncoding];
        if(order){
            auto e=encoder(cmd,samples,1);rank.encode(e,input,args,ids,7,order,threshold);[e endEncoding];
        }
        auto e=encoder(cmd,samples,2);
        [e setBuffer:(order?ordered:plain) offset:0 atIndex:0];
        [e useResource:(order?rank.result:input) usage:MTLResourceUsageRead];
        [e useResource:(order?rank.view:texture) usage:MTLResourceUsageRead];
        for(id<MTLResource> item in keep)[e useResource:item usage:MTLResourceUsageRead];
        for(auto &[slot,im]:in.tex)if(im.kind<4096)[e useResource:images[@(slot)] usage:MTLResourceUsageRead];
        for(Texture t in outputs.allValues)[e useResource:t usage:MTLResourceUsageRead|MTLResourceUsageWrite];
        if(split)[e setBuffer:ranges offset:guard atIndex:3];
        for(U which=0;which<7;which++){
            U k=choices[which].sampler-6;
            [e setComputePipelineState:pipeline[which]];
            [e setBytes:allSamplers[k] length:sizeof(allSamplers[k]) atIndex:1];
            [e setBytes:allRoots[k] length:sizeof(allRoots[k]) atIndex:2];
            [e dispatchThreadgroupsWithIndirectBuffer:args indirectBufferOffset:guard+32*ids[which] threadsPerThreadgroup:shape];
        }
        [e endEncoding];
        if(split){
            auto p=encoder(cmd,samples,3);[p setComputePipelineState:writer];
            U flags[4]={86,3712,68,6};
            [p setBytes:flags length:sizeof(flags) atIndex:1];
            [p setBuffer:ranges offset:guard atIndex:0];
            [p setTexture:outputs[@284] atIndex:0];
            [p setTexture:outputs[@283] atIndex:1];
            [p dispatchThreadgroups:MTLSizeMake(116,68,1) threadsPerThreadgroup:shape];
            [p endEncoding];
        }
