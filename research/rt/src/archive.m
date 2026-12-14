#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
static void check(BOOL ok,NSString *s){if(!ok){NSLog(@"%@",s);exit(1);}}
#include "../../replay/src/archive.h"
int main(int argc,char **argv){@autoreleasepool{
    id<MTLDevice> d=MTLCreateSystemDefaultDevice();
    for(int i=1;i<argc;i++)@autoreleasepool{
        NSString *p=@(argv[i]); NSError *err=nil;
        id<MTLLibrary> l=[d newLibraryWithURL:[NSURL fileURLWithPath:p] error:&err];
        check(l && l.functionNames.count==1,err.description);
        MTLComputePipelineDescriptor *desc=[MTLComputePipelineDescriptor new];
        desc.computeFunction=[l newFunctionWithName:l.functionNames.firstObject];
        if(!getenv("NO_SHAPE"))desc.requiredThreadsPerThreadgroup=[p.lastPathComponent hasPrefix:@"9a6e"]?MTLSizeMake(32,1,1):MTLSizeMake(8,4,1);
        desc.maxTotalThreadsPerThreadgroup=32;
        studyArchive(d,desc,p);
        id<MTLComputePipelineState> ps=[d newComputePipelineStateWithDescriptor:desc options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(ps!=nil,err.description);
        printf("%s width=%lu threads=%lu tg=%lu\n",argv[i],ps.threadExecutionWidth,ps.maxTotalThreadsPerThreadgroup,ps.staticThreadgroupMemoryLength);
    }
}}
