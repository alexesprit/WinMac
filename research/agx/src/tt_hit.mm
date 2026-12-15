// A strict lookup matrix. No dispatch. Use only the original named libraries.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <cstdio>
int main(int argc, char **argv) { @autoreleasepool {
    if (argc<4) return 2;
    auto dev=MTLCreateSystemDefaultDevice();
    if(!dev) return 3;
    auto url=[](const char *name) {return [NSURL fileURLWithPath:@(name)];};
    NSError *err=nil;
    auto lib=[dev newLibraryWithURL:url(argv[1]) error:&err];
    if(!lib || lib.functionNames.count!=1){NSLog(@"Source %@",err);return 4;}
    auto f=[lib newFunctionWithName:lib.functionNames.firstObject];
    if(!f || f.functionType!=MTLFunctionTypeKernel) return 5;
    unsigned n=atoi(argv[2]);
    puts("index,descriptor,opened,hit,width,code");
    for(int j=3;j<argc;j++) @autoreleasepool {
        MTLBinaryArchiveDescriptor *read=[MTLBinaryArchiveDescriptor new];
        read.url=url(argv[j]);
        err=nil;
        auto archive=[dev newBinaryArchiveWithDescriptor:read error:&err];
        if(!archive) NSLog(@"archive %d %@",j,err);
        for(int i=0;i<3;i++) {
            auto p=[MTLComputePipelineDescriptor new];
            p.computeFunction=f;
            if(i>0)p.maxTotalThreadsPerThreadgroup=n;
            if(i==2)p.requiredThreadsPerThreadgroup=MTLSizeMake(n,1,1);
            p.binaryArchives=archive?@[archive]:@[];
            err=nil;
            auto ps=[dev newComputePipelineStateWithDescriptor:p options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
            printf("%d,%d,%d,%d,%lu,%ld\n",j-3,i,archive!=nil,ps!=nil,ps.threadExecutionWidth,err.code);
            if(err)NSLog(@"archive %d descriptor %d %@",j-3,i,err);
        }
    }
}}
