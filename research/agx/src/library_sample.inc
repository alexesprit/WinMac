        // Reuse probe.m's strict pipeline creation and device selection.
        assert(argc==6);
        MTLTextureDescriptor *td=[MTLTextureDescriptor
            texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA16Float width:64 height:1 mipmapped:NO];
        td.storageMode=MTLStorageModeShared;
        td.usage=MTLTextureUsageShaderRead;
        id<MTLTexture> image=[device newTextureWithDescriptor:td];
        check(image!=nil,@"texture",nil);
        id<MTLBuffer> output=[device newBufferWithLength:64*12*sizeof(float) options:MTLResourceStorageModeShared];
        check(output!=nil,@"buffer",nil);
        for(int t=0;t<2;t++){
            __fp16 data[64*4];
            for(int i=0;i<64;i++)
                for(int c=0;c<4;c++)
                    data[i*4+c]=(t?((i*29+17)%64):i)+1+c*64;
            [image replaceRegion:MTLRegionMake2D(0,0,64,1) mipmapLevel:0 withBytes:data bytesPerRow:sizeof(data)];
            memset(output.contents,0xcc,output.length);
            id<MTLCommandBuffer> cmd=[queue commandBuffer];
            id<MTLComputeCommandEncoder> encoder=[cmd computeCommandEncoder];
            [encoder setComputePipelineState:state];
            [encoder setTexture:image atIndex:0];
            [encoder setBuffer:output offset:0 atIndex:1];
            [encoder dispatchThreadgroups:MTLSizeMake(1,1,1) threadsPerThreadgroup:MTLSizeMake(64,1,1)];
            [encoder endEncoding];
            [cmd commit];
            [cmd waitUntilCompleted];
            check(cmd.status==MTLCommandBufferStatusCompleted,@"complete",cmd.error);
            fwrite(output.contents,1,output.length,stdout);
        }
    }
}
