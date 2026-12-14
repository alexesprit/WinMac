#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
static void check(BOOL ok,NSString *s){if(!ok){NSLog(@"%@",s);exit(1);}}
#include "../../replay/src/archive.h"
// Arguments are the numthreads of the selected DXIL followed by matching libraries.
int main(int argc,char **argv){ @autoreleasepool {
    if (argc<5) return 2;
    id<MTLDevice> gpu=MTLCreateSystemDefaultDevice();
    MTLSize shape=MTLSizeMake(atoi(argv[1]),atoi(argv[2]),atoi(argv[3]));
    for (int i=4;i<argc;i++) @autoreleasepool {
        NSString *path=@(argv[i]); NSError *err=nil;
        id<MTLLibrary> lib=[gpu newLibraryWithURL:[NSURL fileURLWithPath:path] error:&err];
        check(lib.functionNames.count==1,err.description);
        MTLComputePipelineDescriptor *desc=[MTLComputePipelineDescriptor new];
        desc.computeFunction=[lib newFunctionWithName:lib.functionNames.firstObject];
        desc.requiredThreadsPerThreadgroup=shape;
        desc.maxTotalThreadsPerThreadgroup=shape.width*shape.height*shape.depth;
        studyArchive(gpu,desc,path);
        id<MTLComputePipelineState> ps=[gpu newComputePipelineStateWithDescriptor:desc options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(ps!=nil,err.description);
        printf("%lu,%lu\n",ps.threadExecutionWidth,ps.staticThreadgroupMemoryLength);
    }
} }
