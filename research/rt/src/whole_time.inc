// One resident command buffer. Every encoder starts with a fresh GPU copy
// and is followed by a full output snapshot. No CPU interaction inside it.
    check([dev supportsCounterSampling:MTLCounterSamplingPointAtStageBoundary],@"stage-boundary timestamps unavailable");
    const U runs=count*(1+reps);assert(runs<=48);
    MTLCounterSampleBufferDescriptor *cdesc=[MTLCounterSampleBufferDescriptor new];
    for(id<MTLCounterSet> set in dev.counterSets){
        fprintf(stderr,"set %s\n",set.name.UTF8String);
        if([set.name isEqual:MTLCommonCounterSetTimestamp])cdesc.counterSet=set;
    }
    check(cdesc.counterSet!=nil,@"timestamp set");
    cdesc.sampleCount=2*runs;cdesc.storageMode=MTLStorageModeShared;
    NSError *error=nil;
    auto counters=[dev newCounterSampleBufferWithDescriptor:cdesc error:&error];check(counters!=nil,error);
    NSMutableDictionary<NSNumber*,id<MTLTexture>> *initial=[NSMutableDictionary dictionary];
    NSMutableArray<NSDictionary*> *snapshots=[NSMutableArray array];
    for(auto &[idx,im]:in.tex)if(im.kind>=4096)initial[@(idx)]=makeImage(dev,q,idx,im);
    auto cmd=[q commandBuffer];
    const int pre=6*int(count);
    for(int phase=-pre;phase<int(runs);phase++){
        U step=phase>=0?phase:phase+pre;
        U trial=step/count,j=step%count,i=(trial+j)%count;
        auto setup=[cmd blitCommandEncoder];
        for(NSNumber *slot in initial)[setup copyFromTexture:initial[slot] toTexture:images[slot]];
        [setup endEncoding];
        auto desc=[MTLComputePassDescriptor computePassDescriptor];
        if(phase>=0){
            auto mark=desc.sampleBufferAttachments[0];mark.sampleBuffer=counters;
            mark.startOfEncoderSampleIndex=step*2;mark.endOfEncoderSampleIndex=step*2+1;
        }
        auto e=[cmd computeCommandEncoderWithDescriptor:desc];
        [e setComputePipelineState:states[i]];
        [e setBuffer:heap offset:0 atIndex:0];
        [e setBytes:s length:sizeof(s) atIndex:1];
        [e setBytes:root length:sizeof(root) atIndex:2];
        for(id<MTLResource> b in keep)[e useResource:b usage:MTLResourceUsageRead];
        for(auto &[idx,im]:in.tex)
            [e useResource:images[@(idx)] usage:MTLResourceUsageRead|(im.kind>=4096?MTLResourceUsageWrite:0)];
        [e dispatchThreadgroups:MTLSizeMake(groups,1,1) threadsPerThreadgroup:shape];
        [e endEncoding];
        if(phase<0)continue;
        auto store=[cmd blitCommandEncoder];
        NSMutableDictionary *copy=[NSMutableDictionary dictionary];
        for(NSNumber *slot in initial){
            auto im=images[slot];
            auto d=[MTLTextureDescriptor new];
            d.textureType=im.textureType;d.pixelFormat=im.pixelFormat;d.width=im.width;d.height=im.height;d.depth=im.depth;
            d.storageMode=MTLStorageModeShared;d.usage=MTLTextureUsageShaderRead;
            auto tmp=[dev newTextureWithDescriptor:d];check(tmp!=nil,slot);
            [store copyFromTexture:im toTexture:tmp];copy[slot]=tmp;
        }
        [store endEncoding];[snapshots addObject:copy];
    }
    MTLTimestamp c0,c1,g0,g1;mach_timebase_info_data_t base;
    mach_timebase_info(&base);
    auto before=mach_absolute_time();[dev sampleTimestamps:&c0 gpuTimestamp:&g0];
    [cmd commit];[cmd waitUntilCompleted];
    [dev sampleTimestamps:&c1 gpuTimestamp:&g1];auto after=mach_absolute_time();
    check(cmd.status==MTLCommandBufferStatusCompleted,cmd.error);
    check(samplers.count==8 && c1>c0 && g1>g0,@"calibration");
    NSData *data=[counters resolveCounterRange:NSMakeRange(0,2*runs)];
    check(data.length==runs*2*sizeof(MTLCounterResultTimestamp),@"timestamp length");
    const auto ts=(const MTLCounterResultTimestamp *)data.bytes;
    // On this platform the paired CPU timestamps are nanoseconds. Only
    // the independently observed Mach ticks need conversion to nanoseconds.
    double cpuUS=(double)(c1-c0)*1e-3;
    double wallUS=(double)(after-before)*base.numer/base.denom/1e3;
    double factor=cpuUS/(g1-g0);
    if(@available(macOS 26.0,*))
        fprintf(stderr,"frequency %llu pre %d\n",(unsigned long long)[dev queryTimestampFrequency],pre);
    check(cpuUS<=wallUS*1.01 && cpuUS>=wallUS*0.96,@"CPU clock mismatch");
    check(ts[0].timestamp>=g0 && ts[2*runs-1].timestamp<=g1,@"GPU sample range");
    check((ts[2*runs-1].timestamp-ts[0].timestamp)*factor<=1.01e6*(cmd.GPUEndTime-cmd.GPUStartTime),@"GPU clocks");
    fprintf(stderr,"sync %llu %llu %llu %llu %llu %llu %u %u duration_us=%.6f sample_factor=%.12g\n",
        (unsigned long long)c0,(unsigned long long)c1,(unsigned long long)g0,(unsigned long long)g1,
        (unsigned long long)before,(unsigned long long)after,base.numer,base.denom,1e6*(cmd.GPUEndTime-cmd.GPUStartTime),factor);
    printf("trial,position,index,us,begin,end\n");
    for(U step=0;step<runs;step++)@autoreleasepool{
        U trial=step/count,j=step%count,i=(trial+j)%count;
        auto t0=ts[2*step].timestamp,t1=ts[2*step+1].timestamp;
        check(t1>t0 && t0 && t1!=MTLCounterErrorValue,@"timestamps");
        printf("%u,%u,%u,%.8f,%llu,%llu\n",trial,j,i,(t1-t0)*factor,(unsigned long long)t0,(unsigned long long)t1);
        for(auto &[idx,im]:out)if(im.kind>=4096){
            transfer(snapshots[step][@(idx)],im,false);
            NSString *path=[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"gpu-%u-%u.bin",i,idx]];
            auto values=[NSData dataWithBytesNoCopy:im.data.data() length:16*im.data.size() freeWhenDone:NO];
            if(!trial)check([values writeToFile:path atomically:YES],path);
            else check([values isEqualToData:[NSData dataWithContentsOfFile:path options:NSDataReadingMappedIfSafe error:nil]],path);
        }
    }
