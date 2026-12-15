// Offline PR71 binding contract. Only valid for dedicated shared buffers
// allocated by originalBindings() and compare-dxil on this process.
static BOOL disjointReplay(NSDictionary *bindings, const char *inject)
{
    NSArray *buffers=bindings[@"buffers"], *views=bindings[@"views"];
    id<MTLBuffer> constants=bindings[@"constants"], heap=bindings[@"heap"];
    id<MTLBuffer> formats=bindings[@"formats"], samplers=bindings[@"samplers"];
    if (buffers.count!=3 || views.count!=3 || !constants || !heap || !formats || !samplers) return NO;
    NSArray *all=[buffers arrayByAddingObjectsFromArray:@[constants,heap,formats,samplers]];
    uint64_t addr[7], size[7];
    for (NSUInteger i=0;i<7;i++) {
        id<MTLBuffer> b=all[i];
        if (b.heap || b.storageMode!=MTLStorageModeShared) return NO;
        addr[i]=b.gpuAddress;
        size[i]=b.length;
    }
    // Synthetic conflicts affect a private check record only, never the actual GPU inputs.
    if (inject && !strcmp(inject,"duplicate")) addr[1]=addr[0];
    if (inject && !strcmp(inject,"overlap")) addr[0]=addr[1]+size[1]-1;
    if (inject && !strcmp(inject,"overflow")) addr[1]=UINT64_MAX-1;
    if (inject && !strcmp(inject,"zero")) size[1]=0;
    for (NSUInteger i=0;i<7;i++) {
        if (!addr[i] || !size[i] || addr[i]>UINT64_MAX-size[i]) return NO;
        for (NSUInteger j=0;j<i;j++)
            if (addr[j]<addr[i]+size[i] && addr[i]<addr[j]+size[j]) return NO;
    }
    const NSUInteger segments=constants.length/32;
    if (segments==0 || constants.length%32 || (1+4*segments)*sizeof(MatrixDescriptor)!=heap.length ||
            formats.length!=(1+4*segments)*4) return NO;
    MatrixDescriptor *entries=heap.contents;
    uint32_t *stride=formats.contents;
    for (NSUInteger i=0;i<3;i++) {
        id<MTLTexture> tex=views[i];
        if (tex.buffer!=buffers[i] || tex.bufferOffset!=0 || tex.pixelFormat!=MTLPixelFormatRGBA16Float ||
                tex.width*8!=size[i] || tex.textureType!=MTLTextureTypeTextureBuffer) return NO;
    }
    for (NSUInteger s=0;s<segments;s++) {
        for (NSUInteger i=0;i<3;i++) {
            NSUInteger k=1+4*s+i;
            MatrixDescriptor entry=entries[k];
            if (inject && !strcmp(inject,"descriptor") && s+1==segments && i==1) entry.address=addr[0];
            id<MTLTexture> tex=views[i];
            if (entry.address!=addr[i] || entry.metadata!=((1ull<<63)|size[i]) ||
                    stride[k]!=8 || entry.view!=tex.gpuResourceID._impl) return NO;
        }
        MatrixDescriptor c=entries[4+4*s];
        if (c.address!=addr[3]+32*s || c.view || c.metadata!=32) return NO;
    }
    return YES;
}
