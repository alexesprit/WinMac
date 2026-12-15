            // Every slot has a different pair of address modes across the two inputs.
            MTLSamplerAddressMode address[4]={MTLSamplerAddressModeClampToEdge,MTLSamplerAddressModeRepeat,
              MTLSamplerAddressModeMirrorRepeat,MTLSamplerAddressModeClampToZero};
            for(int j=0;j<16;j++){
                MTLSamplerDescriptor *filter=[MTLSamplerDescriptor new];
                filter.normalizedCoordinates=YES;
                filter.sAddressMode=filter.tAddressMode=filter.rAddressMode=address[(j>>(2*t))&3];
                filter.minFilter=filter.magFilter=MTLSamplerMinMagFilterNearest;
                filter.supportArgumentBuffers=YES;
#if WITH_DEPTH
                filter.compareFunction=MTLCompareFunctionLessEqual;
#endif
                id<MTLSamplerState> sm=[device newSamplerStateWithDescriptor:filter];
                check(sm!=nil,@"sampler",nil);
                [encoder setSamplerState:sm atIndex:j];
            }
