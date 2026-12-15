#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <assert.h>
static void check(BOOL ok,id error){if(!ok){NSLog(@"%@",error);exit(1);}}
#include "archive.h"
int main(int argc,const char**argv){@autoreleasepool {
    assert(argc==2);
    id<MTLDevice> gpu=MTLCreateSystemDefaultDevice();NSError *error=nil;
    check(gpu && [gpu supportsFamily:MTLGPUFamilyApple10],@"Apple 10");
    NSString *file=@(argv[1]);
    id<MTLLibrary> lib=[gpu newLibraryWithURL:[NSURL fileURLWithPath:file] error:&error];
    check(lib!=nil,error);
    MTLComputePipelineDescriptor *d=[MTLComputePipelineDescriptor new];
    d.computeFunction=[lib newFunctionWithName:@"ownership"];
    d.requiredThreadsPerThreadgroup=MTLSizeMake(32,1,1);d.maxTotalThreadsPerThreadgroup=32;
    studyArchive(gpu,d,file);
    id<MTLComputePipelineState> ps=[gpu newComputePipelineStateWithDescriptor:d options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&error];
    check(ps && ps.threadExecutionWidth==32,error);
    id<MTLBuffer> result=[gpu newBufferWithLength:1024 options:MTLResourceStorageModeShared];
    memset(result.contents,0xfe,1024);
    id<MTLCommandQueue> queue=[gpu newCommandQueue];id<MTLCommandBuffer> cb=[queue commandBuffer];
    id<MTLComputeCommandEncoder> enc=[cb computeCommandEncoder];
    [enc setComputePipelineState:ps];[enc setBuffer:result offset:0 atIndex:0];
    [enc dispatchThreadgroups:MTLSizeMake(1,1,1) threadsPerThreadgroup:MTLSizeMake(32,1,1)];
    [enc endEncoding];[cb commit];[cb waitUntilCompleted];check(cb.status==MTLCommandBufferStatusCompleted,cb.error);
    float *a=result.contents;_Float16 *b=(_Float16 *)(a+64);
    puts("index,fp32,fp16,left,right");
    for(int k=0;k<64;k++)printf("%d,%.9g,%.9g,%.9g,%.9g\n",k,a[k],(float)b[k],a[k+96],a[k+160]);
    for(int k=224;k<256;k++)assert(((uint32_t*)result.contents)[k]==0xfefefefe);
}}
