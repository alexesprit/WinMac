// Test only while configuring the isolated replay. Never change an in-flight heap.
enum { viewSlot = 39 };
static uint64_t viewHeader(unsigned fmt,unsigned start,unsigned gap) {
    for (int i=0;i<sizeof(runtimeMeta)/sizeof(runtimeMeta[0]);i++) {
        if(runtimeMeta[i].fmt==fmt&&runtimeMeta[i].offset==start&&runtimeMeta[i].gap==gap)
            return runtimeMeta[i].meta;
    }
    abort();
}
static void checkDescriptors(int h,int j) {
    struct shared_args root={{0,0,0,0,viewSlot*32},types[j].gpuAddress};
    Entry *entries=(Entry*)heap[j].contents+viewSlot;
    uint32_t *strides=(uint32_t*)types[j].contents+viewSlot;
    int i=h==1?1:0; // B is the independent view.
    Entry orig=entries[i];
    uint32_t word=strides[i];
    struct shared_entry snapshot[4];
    uint32_t flags[4];
    unsigned success=0;
    id<MTLTexture> bview=tex[j][1];
    unsigned bytes=h==1?2:8;
    for(int fault=0;fault<10;fault++) {
        entries[i]=orig;strides[i]=word;
        switch(fault) {
        case 0:break; // Inherited check on the actual encoder words.
        case 1:break; // Updated check with no fault.
        case 2:entries[i].len&=0xffffffffull;break;
        case 3:entries[i].len^=1ull<<45;break;
        case 4:entries[i].len-=bytes;break;
        case 5:entries[i].va+=bytes;break;
        case 6:strides[i]^=1u<<22;break;
        case 7:entries[i].len|=1ull<<32;break;
        case 8: // Fully consistent folded slot. Shader opts do not admit a gap.
            entries[i].len=viewHeader(bview.pixelFormat,bview.bufferOffset,1);
            entries[i].va+=bytes;strides[i]|=1u<<22;break;
        case 9:entries[i].tex=0;break;
        }
        BOOL same=NO;
        const char *reason=(fault?shared_snapshot:prior_snapshot)(
            heap[j],&root,snapshot,flags,[NSMutableArray array],&same,h);
        if(!reason)success|=1u<<fault;
        if(j==0)fprintf(stderr,"descriptor,%d,%d,%s\n",h,fault,reason?reason:"accepted");
        check(fault==1?(!reason&&same):reason!=NULL,@"descriptor experiment");
    }
    entries[i]=orig;strides[i]=word;
    fprintf(stderr,"marked,%d,%d,%u,%lu,%lu\n",h,j,success,
            (unsigned long)tex[j][0].bufferOffset,(unsigned long)bview.bufferOffset);
}
