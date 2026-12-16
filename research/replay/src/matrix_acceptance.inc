// Capture a second *valid* proof, using a different texture for B, before
// restoring the live slot. Both resources survive all dispatches.
static struct admission previous[33];
static id<MTLTexture> staleViews[33];
static int complementRank;
static void preparePrevious(int h,int j){
    Entry *base=(Entry*)heap[j].contents+viewSlot+(h==1);
    Entry saved=*base;
    MTLPixelFormat fmt=tex[j][1].pixelFormat;
    unsigned pos=64, element=h==1?2:8;
    id<MTLBuffer> r=b[j];
    NSUInteger length=r.length-pos;
    MTLTextureDescriptor *d=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:fmt
        width:length/element resourceOptions:r.resourceOptions usage:3];
    id<MTLTexture> old=[r newTextureWithDescriptor:d offset:pos bytesPerRow:length];
    check(old!=nil,@"old texture");
    staleViews[j]=old;
    shared_track_view(old);
    *base=(Entry){r.gpuAddress+pos,old.gpuResourceID._impl,viewHeader(fmt,pos,0)};
    prepare_proof(h,j,&previous[j]);
    *base=saved;
}
static int probe_code(const char *variant,int h,int j){
    int count=h?33:15;
    int rank=(7*j)%count;
    if(complementRank)rank=count-1-rank;
    return rank>=((variant[3]-'0')*count+2)/5;
}
