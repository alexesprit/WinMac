// Isolate a single build on every command, without blits inside the timer.
// Track every submission with command GPU times and independent wall time.
    const U repeat=8;
    const bool usePrivate=STUDY_PRIVATE;
    NSMutableArray<NSDictionary*> *outputs=[NSMutableArray array];
    NSMutableArray<id<MTLBuffer>> *heaps=[NSMutableArray array];
    for(U j=0;j<repeat;j++){
        NSMutableDictionary *set=[NSMutableDictionary dictionary];
        for(auto &[idx,im]:in.tex)if(im.kind>=4096){
            id<MTLTexture> t=nil;
            if(usePrivate && im.kind==4100){
                auto td=[MTLTextureDescriptor new];
                td.textureType=MTLTextureType3D;
                td.pixelFormat=MTLPixelFormatRGBA32Float;
                td.usage=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite;
                td.width=im.w;td.height=im.h;td.depth=im.d;
                td.storageMode=MTLStorageModePrivate;
                t=[dev newTextureWithDescriptor:td];
                assert(t && t.storageMode==MTLStorageModePrivate);
            } else t=makeImage(dev,q,idx,im);
            set[@(idx)]=t;h[idx].resource=t.gpuResourceID._impl;
        }
        [outputs addObject:set];
        [heaps addObject:[dev newBufferWithBytes:h length:sizeof(h) options:0]];
    }
    NSMutableDictionary *stage=[NSMutableDictionary dictionary];
    for(auto &[idx,im]:in.tex)if(im.kind==4100)stage[@(idx)]=makeImage(dev,q,idx,im);
    printf("trial,position,index,us,begin,end,wall\n");
    fprintf(stderr,"private %u copies %u\n",usePrivate,repeat);
    for(U trial=0;trial<=reps;trial++)for(U j=0;j<count;j++)@autoreleasepool{
        U i=(j+trial)%count;
        auto prep=[q commandBuffer];auto blit=[prep blitCommandEncoder];
        for(U l=0;l<repeat;l++)for(NSNumber *idx in outputs[l]){
            [blit copyFromTexture:images[idx] toTexture:outputs[l][idx]];
        }
        [blit endEncoding];[prep commit];[prep waitUntilCompleted];
        check(prep.status==MTLCommandBufferStatusCompleted,prep.error);
        auto cmd=[q commandBuffer];auto e=[cmd computeCommandEncoder];
        [e setComputePipelineState:states[i]];
        [e setBytes:s length:sizeof(s) atIndex:1];
        [e setBytes:root length:sizeof(root) atIndex:2];
        for(id<MTLResource> b in keep)[e useResource:b usage:MTLResourceUsageRead];
        for(auto &[idx,im]:in.tex)if(im.kind<4096)[e useResource:images[@(idx)] usage:MTLResourceUsageRead];
        for(U l=0;l<repeat;l++){
            [e setBuffer:heaps[l] offset:0 atIndex:0];
            for(id<MTLTexture> t in outputs[l].allValues)[e useResource:t usage:MTLResourceUsageRead|MTLResourceUsageWrite];
            [e dispatchThreadgroups:MTLSizeMake(groups,1,1) threadsPerThreadgroup:shape];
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
        for(U l=0;l<repeat;l++)@autoreleasepool{
            if(usePrivate){
                auto finish=[q commandBuffer];auto copy=[finish blitCommandEncoder];
                for(NSNumber *idx in stage)[copy copyFromTexture:outputs[l][idx] toTexture:stage[idx]];
                [copy endEncoding];[finish commit];[finish waitUntilCompleted];
                check(finish.status==MTLCommandBufferStatusCompleted,finish.error);
            }
            for(auto &[idx,im]:out)if(im.kind>=4096){
                transfer(usePrivate && im.kind==4100?stage[@(idx)]:outputs[l][@(idx)],im,false);
                @COLUMN_CAPTURE@
            }
        }
    }
    check(samplers.count==8,@"samplers");
