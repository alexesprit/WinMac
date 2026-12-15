#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <assert.h>
static void check(BOOL passed, NSString *msg) {
    if (!passed) { NSLog(@"%@",msg); exit(2); }
}
#include "../../replay/src/archive.h"
int main(int argc, char **argv) { @autoreleasepool {
    assert(argc==3);
    id<MTLDevice> gpu=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> q=[gpu newCommandQueue];assert(q);
    NSString *libpath=@(argv[1]);
    NSError *err=nil;
    id<MTLLibrary> lib=[gpu newLibraryWithURL:[NSURL fileURLWithPath:libpath] error:&err];
    check(lib!=nil,err.description);
    MTLComputePipelineDescriptor *d=[MTLComputePipelineDescriptor new];
    d.computeFunction=[lib newFunctionWithName:@"word"];assert(d.computeFunction);
    studyArchive(gpu,d,libpath);
    id<MTLComputePipelineState> p=[gpu newComputePipelineStateWithDescriptor:d
        options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
    check(p!=nil,err.description);
    printf("%s width %lu\n",gpu.name.UTF8String,(unsigned long)p.threadExecutionWidth);
    FILE *f=fopen(argv[2],"wb");assert(f);
    unsigned sizes[]={1,7,8,31,32,257,4096,32768,65536};
    for(unsigned n=0;n<sizeof(sizes)/sizeof(*sizes);n++) @autoreleasepool {
        unsigned width=sizes[n];
        unsigned edge[]={0,width-1,width,width+1,width+7,2*width,0x40000000u,0x7fffffffu,0x80000000u,0xfffffffdu,0xfffffffeu,0xffffffffu};
        unsigned count=width+sizeof(edge)/sizeof(*edge);
        id<MTLBuffer> tex=[gpu newBufferWithLength:width*4 options:0];
        id<MTLBuffer> raw=[gpu newBufferWithLength:width*4 options:0];
        id<MTLBuffer> index=[gpu newBufferWithLength:count*4 options:0];
        id<MTLBuffer> out=[gpu newBufferWithLength:count*32 options:0];
        assert(tex && raw && index && out && tex!=raw);
        for(unsigned i=0;i<width;i++) {
            ((unsigned *)tex.contents)[i]=(i*2654435761u)^0x91d23b9du;
            ((unsigned *)index.contents)[i]=i;
        }
        memcpy(raw.contents,tex.contents,tex.length);
        memcpy((unsigned *)index.contents+width,edge,sizeof(edge));
        memset(out.contents,0xa5,out.length);
        MTLTextureDescriptor *desc=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:MTLPixelFormatR32Uint
             width:width resourceOptions:tex.resourceOptions usage:MTLTextureUsageShaderRead];
        id<MTLTexture> view=[tex newTextureWithDescriptor:desc offset:0 bytesPerRow:tex.length];
        assert(view && view.width==width);
        id<MTLCommandBuffer> cmd=[q commandBuffer];
        id<MTLComputeCommandEncoder> enc=[cmd computeCommandEncoder];
        [enc setComputePipelineState:p]; [enc setTexture:view atIndex:0];
        [enc setBuffer:raw offset:0 atIndex:0]; [enc setBuffer:index offset:0 atIndex:1];
        [enc setBuffer:out offset:0 atIndex:2]; [enc setBytes:&width length:4 atIndex:3];
        [enc dispatchThreads:MTLSizeMake(count,1,1) threadsPerThreadgroup:MTLSizeMake(32,1,1)];
        [enc endEncoding];[cmd commit];[cmd waitUntilCompleted];
        check(cmd.status==MTLCommandBufferStatusCompleted,cmd.error.description);
        assert(fwrite(out.contents,1,out.length,f)==out.length);
        printf("%u %u\n",width,count);
    }
    assert(!fclose(f));
} return 0; }
