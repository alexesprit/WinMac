#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <assert.h>

int main(int argc, char **argv) { @autoreleasepool {
    assert(argc==3);
    id<MTLDevice> gpu=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> q=[gpu newCommandQueue];
    NSError *error=nil;
    id<MTLLibrary> lib=[gpu newLibraryWithURL:[NSURL fileURLWithPath:@(argv[1])] error:&error];
    if (!lib || !q) { NSLog(@"Library or device failed %@",error); return 1; }
    id<MTLComputePipelineState> p=[gpu newComputePipelineStateWithFunction:[lib newFunctionWithName:@"texels"] error:&error];
    if (!p) { NSLog(@"Pipeline failed %@",error); return 1; }
    const size_t n=65536;
    id<MTLBuffer> x=[gpu newBufferWithLength:8*n options:0];
    id<MTLBuffer> y=[gpu newBufferWithLength:8*n options:0];
    id<MTLBuffer> r=[gpu newBufferWithLength:7*16*n options:0];
    uint16_t *a=x.contents;
    for(unsigned i=0;i<n;i++) for(unsigned k=0;k<4;k++) a[i*4+k]=i*(2*k+1)+157*k;
    memset(y.contents,0x55,y.length);
    memset(r.contents,0xa5,r.length);
    MTLTextureDescriptor *desc=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:MTLPixelFormatRGBA16Float
        width:n resourceOptions:x.resourceOptions usage:MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite];
    id<MTLTexture> src=[x newTextureWithDescriptor:desc offset:0 bytesPerRow:x.length];
    id<MTLTexture> dst=[y newTextureWithDescriptor:desc offset:0 bytesPerRow:y.length];
    assert(src && dst);
    id<MTLCommandBuffer> cm=[q commandBuffer];
    id<MTLComputeCommandEncoder> enc=[cm computeCommandEncoder];
    [enc setComputePipelineState:p];
    [enc setTexture:src atIndex:0]; [enc setTexture:src atIndex:1]; [enc setTexture:dst atIndex:2];
    [enc setBuffer:x offset:0 atIndex:0]; [enc setBuffer:r offset:0 atIndex:1];
    [enc dispatchThreads:MTLSizeMake(n,1,1) threadsPerThreadgroup:MTLSizeMake(128,1,1)];
    [enc endEncoding]; [cm commit]; [cm waitUntilCompleted];
    if(cm.status!=MTLCommandBufferStatusCompleted) { NSLog(@"%@",cm.error); return 1; }
    FILE *f=fopen(argv[2],"wb");
    assert(f);
    for (id<MTLBuffer> b in @[x,r,y]) { size_t count=fwrite(b.contents,1,b.length,f); assert(count==b.length); }
    fclose(f);
    printf("%s %s %.3f us\n",gpu.name.UTF8String,argv[1],1.e6*(cm.GPUEndTime-cm.GPUStartTime));
    return 0;
} }
