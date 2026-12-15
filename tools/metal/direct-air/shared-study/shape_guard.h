// Contract only for this local runner's objects. Descriptors are not mutated
// between this call and dispatch. All fault simulations use local copies.
static BOOL independent(int h, uint32_t offset, uint64_t table,
        id<MTLBuffer> heap, id<MTLBuffer> types, id<MTLBuffer> cfg,
        NSArray<id<MTLBuffer>> *backing, NSArray<id<MTLTexture>> *views,
        int inject) {
    if (backing.count!=3 || views.count!=3) return NO;
    if (inject==1) offset|=1;
    if (inject==2) offset=0x3ffffe0;
    if (offset%32 || offset/32>2097151-3 || table!=types.gpuAddress) return NO;
    NSUInteger slot=offset/32;
    if ((slot+4)*sizeof(Entry)!=heap.length || (slot+4)*4!=types.length || cfg.length!=32) return NO;
    NSArray *buffers=[backing arrayByAddingObjectsFromArray:@[heap,types,cfg]];
    uint64_t start[6], size[6];
    for (unsigned i=0;i<6;++i) {
        id<MTLBuffer> b=buffers[i];
        if (b.storageMode!=MTLStorageModeShared || b.heap) return NO;
        start[i]=b.gpuAddress;
        size[i]=b.length;
        if (inject==3 && i==2) start[i]=start[0]+size[0]-1;
        if (inject==4 && i==1) size[i]=UINT64_MAX;
        if (!start[i] || !size[i] || size[i]>UINT64_MAX-start[i]) return NO;
        for (unsigned j=0;j<i;++j)
            if (start[j]<start[i]+size[i] && start[i]<start[j]+size[j]) return NO;
    }
    Entry *records=(Entry*)heap.contents+slot;
    uint32_t *flags=(uint32_t*)types.contents+slot;
    for (unsigned i=0;i<3;++i) {
        // Harness construction order is C, B, A. The physical slot order
        // differs for R16 and RGBA16. A in the split test starts at +256.
        unsigned index=h==1?2-i:(i==2?2:1-i);
        id<MTLTexture> t=views[i];
        Entry ent=records[index];
        uint64_t off=t.bufferOffset;
        if (off>=size[i] || t.buffer!=backing[i] || t.textureType!=MTLTextureTypeTextureBuffer ||
            t.width*(h==1?2:8)!=size[i]-off || t.pixelFormat!=(h==1?MTLPixelFormatR16Float:MTLPixelFormatRGBA16Float)) return NO;
        uint32_t flag=flags[index];
        if (i==2) {
            if (inject==5) ++ent.va;
            if (inject==6) ent.tex=views[0].gpuResourceID._impl;
            if (inject==7) ent.len-=8;
            if (inject==8) flag|=0x80000000u;
        }
        if (flag || ent.va!=start[i]+off || ent.tex!=t.gpuResourceID._impl ||
            ent.len!=((1ull<<63)|(size[i]-off))) return NO;
    }
    Entry params=records[3];
    if (inject==9) params.va=start[0];
    return params.va==cfg.gpuAddress && !params.tex && params.len==32;
}
