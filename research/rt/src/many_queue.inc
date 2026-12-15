        // Keep verification off the command-submission path. Snapshots are
        // separate commands, outside every measured command.
        auto snapshot=[q commandBuffer];auto copy=[snapshot blitCommandEncoder];
        NSMutableArray<Buffer> *capture=[NSMutableArray array];
        for(Buffer b in targets){
            Buffer tmp=[dev newBufferWithLength:b.length options:0];check(tmp!=nil,@"buffer copy");
            [copy copyFromBuffer:b sourceOffset:0 toBuffer:tmp destinationOffset:0 size:b.length];
            [capture addObject:tmp];
        }
        NSMutableDictionary<NSNumber*,Texture> *frames=[NSMutableDictionary dictionary];
        if(trial==0||trial==reps){
            for(NSNumber *idx in outputs){
                auto &im=in.tex.at(idx.unsignedIntValue);
                auto t=makeImage(dev,q,idx.unsignedIntValue,im);
                [copy copyFromTexture:outputs[idx] toTexture:t];frames[idx]=t;
            }
        }
        [copy endEncoding];
        [batch addObjectsFromArray:@[prep,cmd,snapshot]];
        [payloads addObject:capture];[bookends addObject:frames];
        }
        auto t0=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
        MTLTimestamp c0,c1,g0,g1;
        [dev sampleTimestamps:&c0 gpuTimestamp:&g0];
        for(id<MTLCommandBuffer> b in batch)[b commit];
        [batch.lastObject waitUntilCompleted];[dev sampleTimestamps:&c1 gpuTimestamp:&g1];
        auto t1=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
        for(id<MTLCommandBuffer> b in batch)check(b.status==MTLCommandBufferStatusCompleted,b.error);
        for(U j=0;j<count;j++)@autoreleasepool{
            auto cmd=batch[3*j+1];
            auto samples=timestamps[j];
            auto saved=payloads[j];
            auto frames=bookends[j];
            for(U k=0;k<targets.count;k++){
                Buffer b=targets[k],tmp=saved[k];
                assert(tmp.length==b.length);
                memcpy(b.contents,tmp.contents,b.length);
            }
