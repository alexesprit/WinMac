        // The feasibility harness above supplies state, queue and the strict hit.
        const char *key=argv[3];
        unsigned length=strlen(key)==4?4:atoi(key+4);
        assert(strlen(key)>=4 && length>=4 && length<=128);
        unsigned stride=1,pad=0,mip=0;
        if(strchr(key,'@')) {
            assert(sscanf(strchr(key,'@'),"@%u.%u.%u",&stride,&pad,&mip)==3);
            assert((stride==1 || stride==3) && pad<1024 && mip<=2);
        }
        char rank=key[0],fmt=key[1],abi=key[2];
        NSUInteger channels=key[3]-'0',unit=fmt=='h'?2:4;
        NSUInteger packed=unit*4,texel=unit*channels;
        assert(channels==4 || channels==1);
        id<MTLBuffer> pos=[device newBufferWithLength:64*16 options:MTLResourceStorageModeShared];
        id<MTLBuffer> src=[device newBufferWithLength:64*4*packed options:MTLResourceStorageModeShared];
        id<MTLBuffer> saved=[device newBufferWithLength:64*4*packed options:MTLResourceStorageModeShared];
        check(pos && src && saved,@"buffers",nil);
        check(fread(pos.contents,1,pos.length,stdin)==pos.length,@"coordinates",nil);
        check(fread(src.contents,1,src.length,stdin)==src.length,@"colors",nil);
        memset(saved.contents,0xcc,saved.length);
        MTLTextureDescriptor *td=[MTLTextureDescriptor new];
        if(channels==4)
            td.pixelFormat=fmt=='h'?MTLPixelFormatRGBA16Float:fmt=='f'?MTLPixelFormatRGBA32Float:
                fmt=='u'?MTLPixelFormatRGBA32Uint:MTLPixelFormatRGBA32Sint;
        else
            td.pixelFormat=fmt=='h'?MTLPixelFormatR16Float:fmt=='f'?MTLPixelFormatR32Float:
                fmt=='u'?MTLPixelFormatR32Uint:MTLPixelFormatR32Sint;
        td.width=(rank=='b'||rank=='1')?64:8;
        td.height=64/td.width;
        td.depth=rank=='3'?8:1;
        td.arrayLength=rank=='a'?8:1;
        td.usage=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite;
        td.storageMode=MTLStorageModeShared;
        td.textureType=rank=='a'?MTLTextureType2DArray:rank=='3'?MTLTextureType3D:
            rank=='b'?MTLTextureTypeTextureBuffer:rank=='1'?MTLTextureType1D:MTLTextureType2D;
        id<MTLTexture> images[128];
        uint64_t ids[128];
        NSUInteger row=texel*td.width,plane=texel*64,layer=plane*td.depth;
        MTLRegion region=MTLRegionMake3D(0,0,0,td.width,td.height,td.depth);
        BOOL allLevels=strchr(key,'+')!=NULL;
        if(allLevels) mip=2;
        if(mip) {
            assert(rank=='2' || rank=='3');
            td.mipmapLevelCount=1+mip;
            td.width<<=mip;
            td.height<<=mip;
            if(rank=='3') td.depth<<=mip;
        }
        void (^copyLevels)(id<MTLTexture>,BOOL)=^(id<MTLTexture> image,BOOL write){
            for(unsigned index=0;index<=2;index++){
                NSUInteger width=td.width>>index,height=td.height>>index,depth=rank=='3'?width:1;
                NSUInteger length=width*height*depth*texel;
                MTLRegion box=MTLRegionMake3D(0,0,0,width,height,depth);
                void *mem=calloc(1,length);
                check(mem!=NULL,@"mip array",nil);
                if(write) [image replaceRegion:box mipmapLevel:index slice:0 withBytes:mem
                    bytesPerRow:width*texel bytesPerImage:width*height*texel];
                else {
                    [image getBytes:mem bytesPerRow:width*texel bytesPerImage:width*height*texel
                        fromRegion:box mipmapLevel:index slice:0];
                    fwrite(mem,1,length,stdout);
                }
                free(mem);
            }
        };
        uint8_t tmp[8192];
        for(unsigned i=0;i<length;i++) {
            if(rank=='b') {
                id<MTLBuffer> buf=[device newBufferWithLength:plane options:MTLResourceStorageModeShared];
                memset(buf.contents,0,plane);
                images[i]=[buf newTextureWithDescriptor:td offset:0 bytesPerRow:plane];
            } else {
                images[i]=[device newTextureWithDescriptor:td];
                if(allLevels) copyLevels(images[i],YES);
                memset(tmp,0,layer);
                for(NSUInteger l=0;l<td.arrayLength;l++)
                    [images[i] replaceRegion:region mipmapLevel:mip slice:l withBytes:tmp bytesPerRow:row bytesPerImage:plane];
            }
            check(images[i]!=nil,@"texture",nil);
            ids[i]=images[i].gpuResourceID._impl;
        }
        id<MTLCommandBuffer> cmd=[queue commandBuffer];
        id<MTLComputeCommandEncoder> enc=[cmd computeCommandEncoder];
        [enc setComputePipelineState:state];
        [enc setBuffer:pos offset:0 atIndex:0];
        [enc setBuffer:pos offset:0 atIndex:4];
        [enc setBuffer:src offset:0 atIndex:1];
        [enc setBuffer:saved offset:0 atIndex:2];
        if(abi=='t') {
            for(unsigned i=0;i<length;i++) [enc setTexture:images[i] atIndex:i];
        } else {
            for(unsigned i=0;i<length;i++) [enc useResource:images[i] usage:MTLResourceUsageRead|MTLResourceUsageWrite];
            if(stride==3 || pad){
                NSUInteger bytes=(pad+stride*length)*8;
                id<MTLBuffer> table=[device newBufferWithLength:bytes options:MTLResourceStorageModeShared];
                uint64_t *words=table.contents;
                for(unsigned i=0;i<length;i++) words[pad+stride*i+(stride==3)]=ids[i];
                [enc setBuffer:table offset:0 atIndex:3];
            } else if(abi=='c') [enc setBytes:ids length:length*sizeof(uint64_t) atIndex:3];
            else {
                id<MTLBuffer> table=[device newBufferWithBytes:ids length:length*sizeof(uint64_t) options:MTLResourceStorageModeShared];
                [enc setBuffer:table offset:0 atIndex:3];
            }
        }
        [enc dispatchThreadgroups:MTLSizeMake(1,1,1) threadsPerThreadgroup:MTLSizeMake(64,1,1)];
        [enc endEncoding];[cmd commit];[cmd waitUntilCompleted];
        check(cmd.status==MTLCommandBufferStatusCompleted,@"image dispatch",cmd.error);
        fwrite(saved.contents,1,saved.length,stdout);
        for(unsigned i=0;i<length;i++) {
            if(allLevels) copyLevels(images[i],NO);
            else if(rank=='b') fwrite(images[i].buffer.contents,1,plane,stdout);
            else for(NSUInteger l=0;l<td.arrayLength;l++) {
                [images[i] getBytes:tmp bytesPerRow:row bytesPerImage:plane fromRegion:region mipmapLevel:mip slice:l];
                fwrite(tmp,1,layer,stdout);
            }
        }
    }
}
