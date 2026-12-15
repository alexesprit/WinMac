        // Perturb the live sampler set before creating the pipeline. Keep all states alive.
        assert(variant <= 128);
        __attribute__((objc_precise_lifetime)) NSMutableArray *states=[NSMutableArray array];
        for (unsigned k=0;k<variant;k++) {
            MTLSamplerDescriptor *s=[MTLSamplerDescriptor new];
            s.supportArgumentBuffers=YES;
            s.normalizedCoordinates=YES;
            s.mipFilter=MTLSamplerMipFilterLinear;
            s.lodMinClamp=(float)k/4.f+0.125f;
            s.lodMaxClamp=s.lodMinClamp+1.f;
            id<MTLSamplerState> state0=[device newSamplerStateWithDescriptor:s];
            check(state0!=nil,@"live",nil);
            [states addObject:state0];
            fprintf(stderr,"pad %u %llu\n",k,(unsigned long long)state0.gpuResourceID._impl);
        }
        id<MTLBuffer> report=[device newBufferWithLength:256 options:MTLResourceStorageModeShared];
        check(report!=nil,@"report",nil);
