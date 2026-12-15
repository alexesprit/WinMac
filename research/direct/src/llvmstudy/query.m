#import <Foundation/Foundation.h>
#import <Metal/Metal.h>

static void check(BOOL ok, NSString *why) {
    if (!ok) { fprintf(stderr, "%s\n", (why ?: @"failed").UTF8String); exit(1); }
}
#include "../../../replay/src/archive.h"

static id<MTLTexture> image(id<MTLDevice> d, BOOL volume, uint32_t *size) {
    MTLTextureDescriptor *t=[MTLTextureDescriptor new];
    t.textureType=volume ? MTLTextureType3D : MTLTextureType2D;
    t.pixelFormat=MTLPixelFormatR32Float;
    t.width=size[0]; t.height=size[1]; t.depth=volume ? size[4] : 1;
    t.mipmapLevelCount=size[2];
    t.usage=MTLTextureUsageShaderRead;
    return [d newTextureWithDescriptor:t];
}
int main(int argc,char **argv) { @autoreleasepool {
    id<MTLDevice> d=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> q=[d newCommandQueue];
    check(q && argc==5,@"device and four query libraries required");
    fprintf(stderr,"%s\n",d.name.UTF8String);
    puts("library,trial,w2,h2,mips2,w3,h3,mips3,d3,words,wrong,guards");
    const int n=256, count=n*9;
    for (int i=1; i<argc; ++i) {
        NSString *path=@(argv[i]);
        BOOL nested=[path.lastPathComponent hasPrefix:@"nested"];
        NSError *err=nil;
        id<MTLLibrary> lib=[d newLibraryWithURL:[NSURL fileURLWithPath:path] error:&err];
        check(lib!=nil,err.description);
        MTLComputePipelineDescriptor *desc=[MTLComputePipelineDescriptor new];
        desc.computeFunction=[lib newFunctionWithName:@"query"];
        desc.requiredThreadsPerThreadgroup=MTLSizeMake(64,1,1);
        studyArchive(d,desc,path);
        id<MTLComputePipelineState> state=[d newComputePipelineStateWithDescriptor:desc
            options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(state && state.threadExecutionWidth==32,err.description);
        for (uint32_t j=0; j<8; ++j) @autoreleasepool {
            uint32_t sizes[]={17+3*j,29-j,1+j%4,0,37-j,7+3*j,1+(j+1)%3,0,5+j};
            id<MTLTexture> t2=image(d,NO,sizes), t3=image(d,YES,sizes+4);
            id<MTLBuffer> result=[d newBufferWithLength:4*(count+32) options:0];
            check(t2 && t3 && result,@"allocate");
            memset(result.contents,0x9b,result.length);
            uint64_t fields[]={result.gpuAddress+64,t2.gpuResourceID._impl,t3.gpuResourceID._impl};
            id<MTLBuffer> tbl=[d newBufferWithBytes:fields length:sizeof fields options:0];
            check(tbl!=nil,@"allocate table");
            uint64_t addr=tbl.gpuAddress;
            id<MTLCommandBuffer> cb=[q commandBuffer];
            id<MTLComputeCommandEncoder> e=[cb computeCommandEncoder];
            [e setComputePipelineState:state];
            if (nested) {
                [e useResource:tbl usage:MTLResourceUsageRead];
                [e setBytes:&addr length:sizeof addr atIndex:0];
            } else [e setBuffer:tbl offset:0 atIndex:0];
            [e useResource:t2 usage:MTLResourceUsageRead];
            [e useResource:t3 usage:MTLResourceUsageRead];
            [e useResource:result usage:MTLResourceUsageWrite];
            [e dispatchThreadgroups:MTLSizeMake(n/64,1,1) threadsPerThreadgroup:MTLSizeMake(64,1,1)];
            [e endEncoding];[cb commit];[cb waitUntilCompleted];
            check(cb.status==MTLCommandBufferStatusCompleted,cb.error.description);
            uint32_t *v=result.contents;
            unsigned wrong=0, guards=0;
            for (int k=0;k<count;k++) wrong+=v[k+16]!=sizes[k%9];
            for (int k=0;k<16;k++) guards+=(v[k]!=0x9b9b9b9b)+(v[k+16+count]!=0x9b9b9b9b);
            printf("%s,%u,%u,%u,%u,%u,%u,%u,%u,%d,%u,%u\n",argv[i],j,sizes[0],sizes[1],
                   sizes[2],sizes[4],sizes[5],sizes[6],sizes[8],count,wrong,guards);
            fflush(stdout);
            check(!guards && !wrong,@"bad query");
        }
    }
    return 0;
}}
