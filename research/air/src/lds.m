#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
static void check(BOOL ok,id reason) {
    if (!ok) { NSLog(@"probe failed %@",reason); exit(1); }
}
#include "../../replay/src/archive.h"
int main(void) { @autoreleasepool {
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> q=[dev newCommandQueue];
    check(q!=nil,@"Metal queue");
    for(int w=8;w<=16;w*=2) for(NSString *tag in @[@"original",@"folded",@"wrong"]) {
        BOOL wrong=[tag isEqual:@"wrong"];
        if(w==8 && wrong) continue;
        NSString *spec=[NSString stringWithFormat:@"w%d-%@",w,tag];
        NSString *file=wrong?@"w8-folded":spec;
        NSString *input=[NSString stringWithFormat:@"air/artifacts/lds/%@.metallib",file];
        NSString *output=[NSString stringWithFormat:@"air/raw/lds-%@.bin",spec];
        NSError *err=nil;
        id<MTLLibrary> lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:input] error:&err];
        check(lib!=nil,err);
        MTLSize size=MTLSizeMake(w,64/w,1);
        MTLComputePipelineDescriptor *d=[MTLComputePipelineDescriptor new];
        d.computeFunction=[lib newFunctionWithName:@"probe"];
        check(d.computeFunction!=nil,input);
        d.requiredThreadsPerThreadgroup=size;
        d.maxTotalThreadsPerThreadgroup=64;
        studyArchive(dev,d,[NSString stringWithFormat:@"air/artifacts/lds/%@",spec]);
        id<MTLComputePipelineState> p=[dev newComputePipelineStateWithDescriptor:d
            options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(p!=nil,err);
        id<MTLBuffer> buf=[dev newBufferWithLength:4096+64 options:MTLResourceStorageModeShared];
        memset(buf.contents,0xa5,buf.length);
        id<MTLCommandBuffer> cm=[q commandBuffer];
        id<MTLComputeCommandEncoder> enc=[cm computeCommandEncoder];
        [enc setComputePipelineState:p];
        [enc setBuffer:buf offset:0 atIndex:0];
        [enc dispatchThreadgroups:MTLSizeMake(1,1,1) threadsPerThreadgroup:size];
        [enc endEncoding]; [cm commit]; [cm waitUntilCompleted];
        check(cm.status==MTLCommandBufferStatusCompleted,cm.error);
        for(int i=4096;i<4160;i++) check(((uint8_t*)buf.contents)[i]==0xa5,@"canary");
        check([[NSData dataWithBytes:buf.contents length:4096] writeToFile:output atomically:YES],output);
        printf("%s %s SIMD %lu\n",dev.name.UTF8String,spec.UTF8String,p.threadExecutionWidth);
    }
} }
