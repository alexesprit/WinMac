// File-based counterpart to agx/src/constants.m. Exercise undefined, 0, 1,
// and aliases 2, 3. Use only the authored 64-lane kernels in this host.
#import <Metal/Metal.h>
#import <Foundation/Foundation.h>
static void check(BOOL ok, NSString *s){if(!ok){NSLog(@"%@",s);exit(1);}}
#include "../../replay/src/archive.h"
int main(int argc, char **argv){ @autoreleasepool {
    assert(argc==3);
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> q=[dev newCommandQueue];check(q!=nil,@"queue");
    NSError *err=nil;
    NSString *dir=@(argv[2]);
    id<MTLLibrary> lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:@(argv[1])] error:&err];
    check(lib!=nil,err.description);
    id<MTLFunction> base=[lib newFunctionWithName:@"specialized"];
    check(base!=nil,@"entry");
    MTLFunctionConstant *k=base.functionConstantsDictionary[@"layoutBits"];
    printf("reflect %zu %zu %zu %u\n",base.functionConstantsDictionary.count,k.index,k.type,k.required);
    fflush(stdout);
    if(!k || k.index!=42 || k.type!=MTLDataTypeUInt || k.required)return 3;
    for(int b=-1;b<4;b++)@autoreleasepool{
        MTLFunctionConstantValues *v=[MTLFunctionConstantValues new];
        if(b>=0){uint32_t w=b;[v setConstantValue:&w type:MTLDataTypeUInt atIndex:42];}
        MTLComputePipelineDescriptor *desc=[MTLComputePipelineDescriptor new];
        desc.computeFunction=[lib newFunctionWithName:base.name constantValues:v error:&err];
        check(desc.computeFunction!=nil,err.description);
        NSString *path=[dir stringByAppendingPathComponent:[NSString stringWithFormat:@"case%d",b]];
        studyArchive(dev,desc,path);
        id<MTLComputePipelineState> ps=[dev newComputePipelineStateWithDescriptor:desc
            options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(ps!=nil,err.description);
        id<MTLBuffer> buffer=[dev newBufferWithLength:512 options:0];
        memset(buffer.contents,0xcd,buffer.length);
        id<MTLCommandBuffer> command=[q commandBuffer];
        id<MTLComputeCommandEncoder> encoder=[command computeCommandEncoder];
        [encoder setComputePipelineState:ps];[encoder setBuffer:buffer offset:128 atIndex:0];
        [encoder dispatchThreads:MTLSizeMake(64,1,1) threadsPerThreadgroup:MTLSizeMake(64,1,1)];
        [encoder endEncoding];[command commit];[command waitUntilCompleted];
        check(command.status==MTLCommandBufferStatusCompleted,command.error.description);
        NSData *result=[NSData dataWithBytes:buffer.contents length:buffer.length];
        check([result writeToFile:[path stringByAppendingString:@".out"] atomically:YES],@"write");
        uint32_t *val=buffer.contents;
        int different=0;
        for(unsigned j=0;j<64;j++){
            bool high=(b<0?j:b)&1;
            different+=val[j+32]!=(high?j*7+3:j^0x53);
        }
        printf("key %d different %d simd %zu\n",b,different,ps.threadExecutionWidth);
        fflush(stdout);
    }
    return 0;
}}
