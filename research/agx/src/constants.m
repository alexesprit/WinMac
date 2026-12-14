#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
static void check(BOOL ok,NSString *s){if(!ok){NSLog(@"%@",s);exit(1);}}
#include "../../replay/src/archive.h"
int main(int argc,char **argv){@autoreleasepool{
    id<MTLDevice> d=MTLCreateSystemDefaultDevice();
    NSError *err=nil;
    NSString *src=@"#include <metal_stdlib>\nusing namespace metal; constant bool high [[function_constant(0)]]; kernel void specialized(device uint *dst [[buffer(0)]], uint id [[thread_position_in_grid]]) {dst[id]=high ? id*7+3 : id^0x53;}";
    id<MTLLibrary> l=[d newLibraryWithSource:src options:nil error:&err];
    check(l!=nil,err.description);
    id<MTLCommandQueue> q=[d newCommandQueue];
    id<MTLBuffer> buf=[d newBufferWithLength:256 options:0];
    for(int i=0;i<2;i++){
        MTLFunctionConstantValues *v=[MTLFunctionConstantValues new]; bool high=i;
        [v setConstantValue:&high type:MTLDataTypeBool atIndex:0];
        MTLComputePipelineDescriptor *desc=[MTLComputePipelineDescriptor new];
        desc.computeFunction=[l newFunctionWithName:@"specialized" constantValues:v error:&err];
        check(desc.computeFunction!=nil,err.description);
        NSString *path=[NSString stringWithFormat:@"agx/artifacts/spec%d",i];
        if(argc==1)studyArchive(d,desc,path);
        else{
            MTLBinaryArchiveDescriptor *ad=[MTLBinaryArchiveDescriptor new];
            ad.url=[NSURL fileURLWithPath:[NSString stringWithFormat:@"agx/artifacts/spec%d.archive",1-i]];
            id<MTLBinaryArchive> a=[d newBinaryArchiveWithDescriptor:ad error:&err];check(a!=nil,err.description);
            desc.binaryArchives=@[a];
        }
        id<MTLComputePipelineState> p=[d newComputePipelineStateWithDescriptor:desc options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        if(argc!=1 && !p){printf("opposite %d miss %s\n",i,err.description.UTF8String);continue;}
        check(p!=nil,err.description);
        memset(buf.contents,0xcc,256);
        id<MTLCommandBuffer> cb=[q commandBuffer];id<MTLComputeCommandEncoder> e=[cb computeCommandEncoder];
        [e setComputePipelineState:p];[e setBuffer:buf offset:0 atIndex:0];
        [e dispatchThreads:MTLSizeMake(64,1,1) threadsPerThreadgroup:MTLSizeMake(64,1,1)];
        [e endEncoding];[cb commit];[cb waitUntilCompleted];check(cb.status==MTLCommandBufferStatusCompleted,cb.error.description);
        for(unsigned j=0;j<64;j++)check(((uint32_t*)buf.contents)[j]==(i?j*7+3:j^0x53),@"word mismatch");
        printf("specialization=%d hit verified 64 words\n",i);
    }
}}
