            for(unsigned slot=0;slot<128;slot++) {
                id<MTLTexture> input=[device newTextureWithDescriptor:td];
                check(input!=nil,@"slot texture",nil);
                __fp16 data[64*4];
                for(int i=0;i<64;i++)
                    for(int c=0;c<4;c++)
                        data[i*4+c]=(t?((i*29+17)%64):i)+1+c*64+8*slot;
                [input replaceRegion:MTLRegionMake2D(0,0,64,1) mipmapLevel:0 withBytes:data bytesPerRow:sizeof(data)];
                [encoder setTexture:input atIndex:slot];
            }
