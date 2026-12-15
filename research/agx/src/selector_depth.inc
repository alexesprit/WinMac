            id<MTLBuffer> staging=[device newBufferWithLength:256 options:MTLResourceStorageModeShared];
            check(staging!=nil,@"staging",nil);
            for(int i=0;i<64;i++)((float*)staging.contents)[i]=((t?((i*29+17)%64):((i*13+13)%64))+1)/64.f;
            id<MTLCommandBuffer> upload=[queue commandBuffer];
            id<MTLBlitCommandEncoder> blit=[upload blitCommandEncoder];
            [blit copyFromBuffer:staging sourceOffset:0 sourceBytesPerRow:256 sourceBytesPerImage:256
                     sourceSize:MTLSizeMake(64,1,1) toTexture:image destinationSlice:0
                     destinationLevel:0 destinationOrigin:MTLOriginMake(0,0,0)];
            [blit endEncoding];
            [upload commit];
            [upload waitUntilCompleted];
            check(upload.status==MTLCommandBufferStatusCompleted,@"upload",upload.error);
