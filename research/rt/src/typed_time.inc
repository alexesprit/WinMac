    constexpr unsigned repeat=8;
    assert(count<=6 && groups==256);
    NSMutableArray<NSMutableDictionary<NSNumber*,id<MTLBuffer>>*> *copies=[NSMutableArray array];
    NSMutableArray<NSMutableDictionary<NSNumber*,id<MTLTexture>>*> *views=[NSMutableArray array];
    NSMutableArray<id<MTLBuffer>> *heaps=[NSMutableArray array];
    for(U j=0;j<repeat*(count+1);j++){
        NSMutableDictionary *set=[NSMutableDictionary dictionary],*textures=[NSMutableDictionary dictionary];
        for(NSNumber *slot in written){
            auto cb=[dev newBufferWithLength:written[slot].length options:0];
            check(cb!=nil,@"buffer");set[slot]=cb;
            if(j>=repeat)continue;
            auto td=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:MTLPixelFormatR32Uint width:cb.length/4 resourceOptions:0 usage:MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite];
            auto v=[cb newTextureWithDescriptor:td offset:0 bytesPerRow:cb.length];
            check(v!=nil,@"writable view");textures[slot]=v;
            h[slot.unsignedIntValue]={cb.gpuAddress,v.gpuResourceID._impl,cb.length};
        }
        [copies addObject:set];
        if(j<repeat){[heaps addObject:makeHeap()];[views addObject:textures];}
    }
    auto cmd=[q commandBuffer];
    const int pre=3*int(count);
    for(int phase=-pre;phase<int(runs+count);phase++){
        U step=phase>=0?phase:phase+pre;
        U trial=step/count,j=step%count,i=(trial+j)%count;
        auto setup=[cmd blitCommandEncoder];
        for(U l=0;l<repeat;l++)for(NSNumber *slot in written)
            [setup fillBuffer:copies[l][slot] range:NSMakeRange(0,written[slot].length) value:0xa3];
        [setup endEncoding];
        auto desc=[MTLComputePassDescriptor computePassDescriptor];
        if(phase>=0 && phase<int(runs)){
            auto mark=desc.sampleBufferAttachments[0];mark.sampleBuffer=counters;
            mark.startOfEncoderSampleIndex=step*2;mark.endOfEncoderSampleIndex=step*2+1;
        }
        auto e=[cmd computeCommandEncoderWithDescriptor:desc];
        [e setComputePipelineState:states[i]];
        [e setBytes:dynamic length:sizeof(dynamic) atIndex:1];
        [e setBytes:root length:sizeof(root) atIndex:2];
        for(id<MTLResource> b in keep)if(![writes containsObject:b])[e useResource:b usage:MTLResourceUsageRead];
        for(auto &[idx,im]:in.tex)
            [e useResource:images[@(idx)] usage:MTLResourceUsageRead|(im.kind>=4096?MTLResourceUsageWrite:0)];
        for(U l=0;l<repeat;l++){
            [e setBuffer:heaps[l] offset:0 atIndex:0];
            for(NSNumber *slot in written){
                [e useResource:views[l][slot] usage:MTLResourceUsageRead|MTLResourceUsageWrite];
                [e useResource:copies[l][slot] usage:MTLResourceUsageRead|MTLResourceUsageWrite];
            }
            [e dispatchThreadgroups:MTLSizeMake(groups,1,1) threadsPerThreadgroup:shape];
        }
        [e endEncoding];
        if(phase>=int(runs)){
            auto snap=[cmd blitCommandEncoder];
            for(U l=0;l<repeat;l++)for(NSNumber *slot in written)
                [snap copyFromBuffer:copies[l][slot] sourceOffset:0 toBuffer:copies[(i+1)*repeat+l][slot] destinationOffset:0 size:written[slot].length];
            [snap endEncoding];
        }
    }
    // CALIBRATE
    for(U i=0;i<count;i++)for(U l=0;l<repeat;l++)@autoreleasepool{
        for(NSNumber *slot in written){
            auto b=copies[(i+1)*repeat+l][slot];
            NSString *path=[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"gpu-%u-%@.bin",i,slot]];
            auto payload=[NSData dataWithBytes:b.contents length:b.length];
            if(!l)check([payload writeToFile:path atomically:YES],path);
            else check([payload isEqualToData:[NSData dataWithContentsOfFile:path options:NSDataReadingMappedIfSafe error:nil]],path);
        }
        if(l)continue;
        for(auto &[idx,im]:out)if(im.kind>=4096){
            transfer(images[@(idx)],im,false);
            NSString *path=[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"gpu-%u-%u.bin",i,idx]];
            auto values=[NSData dataWithBytes:im.data.data() length:16*im.data.size()];
            check([values writeToFile:path atomically:YES],path);
        }
    }
    fprintf(stderr,"copies %u\n",repeat);
