#import <Metal/Metal.h>
#import <Foundation/Foundation.h>
static void check(BOOL ok,id why){if(!ok){NSLog(@"Gather reflection %@",why);exit(1);}}
#include "../../replay/src/archive.h"

// Producer only. Do not encode any dispatch in this executable.
int main(int argc,char **argv){ @autoreleasepool {
    auto dev=MTLCreateSystemDefaultDevice();
    check(dev!=nil,@"device");
    printf("file,strict,width,shared,count,mask,slot,access,used,name\n");
    for(int i=1;i<argc;++i) @autoreleasepool {
        NSError *err=nil;
        NSString *path=@(argv[i]);
        auto lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&err];
        check(lib!=nil && lib.functionNames.count==1,err.description);
        auto d=[MTLComputePipelineDescriptor new];
        d.computeFunction=[lib newFunctionWithName:lib.functionNames.firstObject];
        d.requiredThreadsPerThreadgroup=MTLSizeMake(8,4,1);
        d.maxTotalThreadsPerThreadgroup=32;
        studyArchive(dev,d,path);
        auto strict=MTLPipelineOptionFailOnBinaryArchiveMiss;
        auto plain=[dev newComputePipelineStateWithDescriptor:d options:strict reflection:nil error:&err];
        check(plain!=nil,err.description);
        MTLComputePipelineReflection *reflection=nil;
        auto ps=[dev newComputePipelineStateWithDescriptor:d options:(strict|MTLPipelineOptionBindingInfo) reflection:&reflection error:&err];
        bool ok=ps!=nil && reflection!=nil;
        if(!ok){
            NSLog(@"Strict reflection failed for %@ (%@)",path,err);
            d.binaryArchives=@[];
            ps=[dev newComputePipelineStateWithDescriptor:d options:MTLPipelineOptionBindingInfo reflection:&reflection error:&err];
        }
        check(ps!=nil && reflection!=nil,err.description);
        NSUInteger mask=0;
        id<MTLBinding> scratch=nil;
        for(id<MTLBinding> b in reflection.bindings){
            if(b.type!=MTLBindingTypeBuffer)continue;
            check(b.index<31 && !(mask&(1u<<b.index)),@"slot collision");
            mask|=1u<<b.index;
            if(b.index==3)scratch=b;
        }
        printf("%s,%u,%lu,%lu,%lu,%lu,%ld,%ld,%d,%s\n",path.lastPathComponent.UTF8String,(unsigned)ok,
            plain.threadExecutionWidth,plain.staticThreadgroupMemoryLength,reflection.bindings.count,mask,
            scratch?(long)scratch.index:-1L,scratch?(long)scratch.access:-1L,
            scratch?(int)scratch.used:-1,scratch?scratch.name.UTF8String:"-");
        fflush(stdout);
    }
    return 0;
}}
