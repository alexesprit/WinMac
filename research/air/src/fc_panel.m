#import <Metal/Metal.h>
#import <Foundation/Foundation.h>
#include <time.h>
static void check(BOOL ok,NSString *reason){if(!ok){NSLog(@"%@",reason);exit(1);}}
#include "../../replay/src/archive.h"
#include "fc_loading.h"
static uint64_t tick(void){return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);}
int main(int argc,char **argv){ @autoreleasepool {
    assert(argc>=7);
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
    NSError *err=nil;
    uint64_t t0=tick();
    id<MTLLibrary> lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:@(argv[1])] error:&err];
    check(lib!=nil,err.description);
    verifyLayout(lib);
    uint64_t load=tick()-t0;
    MTLSize shape=MTLSizeMake(atoi(argv[2]),atoi(argv[3]),atoi(argv[4]));
    printf("key,simd,tg,open_ns,function_ns,archive_ns,reload_ns\n");
    for(int i=6;i<argc;i++)@autoreleasepool{
        int64_t key=strtoll(argv[i],NULL,10);
        MTLComputePipelineDescriptor *d=[MTLComputePipelineDescriptor new];
        uint64_t a=tick();
        d.computeFunction=withLayout(lib,key);
        uint64_t b=tick();
        d.requiredThreadsPerThreadgroup=shape;
        d.maxTotalThreadsPerThreadgroup=shape.width*shape.height*shape.depth;
        NSString *path=[@(argv[5]) stringByAppendingPathComponent:[@"key" stringByAppendingString:@(argv[i])]];
        studyArchive(dev,d,path);
        uint64_t c=tick();
        id<MTLComputePipelineState> ps=[dev newComputePipelineStateWithDescriptor:d
               options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        uint64_t f=tick();
        check(ps!=nil,err.description);
        printf("%lld,%zu,%zu,%llu,%llu,%llu,%llu\n",key,ps.threadExecutionWidth,ps.staticThreadgroupMemoryLength,
                load,b-a,c-b,f-c);
        fflush(stdout);
    }
    return 0;
}}
