        id<MTLBuffer> extra=[device newBufferWithLength:256 options:MTLResourceStorageModeShared];
        check(extra!=nil,@"texture storage",nil);
        MTLTextureDescriptor *extraDescriptor=[MTLTextureDescriptor
            textureBufferDescriptorWithPixelFormat:MTLPixelFormatR32Uint width:64
            resourceOptions:MTLResourceStorageModeShared usage:MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite];
        id<MTLTexture> extraView=[extra newTextureWithDescriptor:extraDescriptor offset:0 bytesPerRow:256];
        check(extraView!=nil,@"texture view",nil);
