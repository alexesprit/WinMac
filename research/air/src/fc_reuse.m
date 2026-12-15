// No dispatch. Strict lookup probes are independent of output and timing tests.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <time.h>
static void check(BOOL ok,NSString *msg){if(!ok){NSLog(@"%@",msg);exit(1);}}
#include "fc_loading.h"
static uint64_t tick(void){return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);}
static id<MTLLibrary> openLibrary(id<MTLDevice> d,NSString *path){
    NSError *e=nil;
    id<MTLLibrary> lib=[d newLibraryWithURL:[NSURL fileURLWithPath:path] error:&e];
    check(lib!=nil,e.description);
    return lib;
}
static id<MTLBinaryArchive> openArchive(id<MTLDevice> d,NSString *path) {
    NSError *e=nil;
    MTLBinaryArchiveDescriptor *ad=[MTLBinaryArchiveDescriptor new];
    ad.url=[NSURL fileURLWithPath:[path stringByAppendingString:@".archive"]];
    id<MTLBinaryArchive> a=[d newBinaryArchiveWithDescriptor:ad error:&e];
    check(a!=nil,e.description);
    return a;
}
static void probe(id<MTLDevice> dev,id<MTLFunction> f,id<MTLBinaryArchive> a,
                  const char *kind,int round,int key,int slot,uint64_t elapsed,BOOL same) {
    MTLComputePipelineDescriptor *d=[MTLComputePipelineDescriptor new];
    d.computeFunction=f;d.binaryArchives=@[a];
    d.requiredThreadsPerThreadgroup=MTLSizeMake(8,4,1);
    d.maxTotalThreadsPerThreadgroup=32;
    NSError *err=nil;
    uint64_t t=tick();
    id<MTLComputePipelineState> p=[dev newComputePipelineStateWithDescriptor:d
            options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
    uint64_t build=tick()-t;
    if(p)check(p.threadExecutionWidth==32 && p.staticThreadgroupMemoryLength==0,@"geometry");
    else fprintf(stderr,"%s %d %d %s\n",kind,key,slot,err.description.UTF8String);
    printf("%s,%d,%d,%d,%llu,%llu,%u,%u,%ld\n",kind,round,key,slot,elapsed,build,same,p!=nil,(long)err.code);
    fflush(stdout);
}
int main(int argc,char **argv){ @autoreleasepool{
    assert(argc==8);
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
    id<MTLLibrary> library=openLibrary(dev,@(argv[1]));verifyLayout(library);
    NSMutableArray *ref=[NSMutableArray array],*base=[NSMutableArray array],*ars=[NSMutableArray array];
    NSMutableArray *funcs=[NSMutableArray array];
    for(int i=-1;i<4;i++){
        NSString *p=@(argv[3+i+1]);
        [ref addObject:openLibrary(dev,p)];
        [base addObject:openArchive(dev,p)];
        [ars addObject:openArchive(dev,[@(argv[2]) stringByAppendingPathComponent:[NSString stringWithFormat:@"key%d",i]])];
    }
    printf("kind,round,key,archive,function_ns,pso_ns,same_object,hit,code\n");
    for(int round=0;round<4;round++)@autoreleasepool {
        id<MTLLibrary> lib=round==3?openLibrary(dev,@(argv[1])):library;
        for(int j=0;j<5;j++)@autoreleasepool {
            int n=(j+round)%5,b=n-1;
            id<MTLLibrary> other=ref[n];
            uint64_t t=tick();
            id<MTLFunction> prev=[other newFunctionWithName:other.functionNames.firstObject];
            uint64_t baseTime=tick()-t;
            check(prev!=nil,@"baseline function");
            probe(dev,prev,base[n],"fixed",round,b,b,baseTime,NO);
            t=tick();
            id<MTLFunction> fn=withLayout(lib,b);
            uint64_t elapsed=tick()-t;
            if(!round)[funcs addObject:fn];
            probe(dev,fn,ars[n],"keyed",round,b,b,elapsed,round && fn==funcs[n]);
        }
    }
    for(int n=0;n<5;n++)for(int j=0;j<5;j++)@autoreleasepool {
        probe(dev,funcs[n],ars[j],"cross",0,n-1,j-1,0,YES);
    }
    for(int key=4;key<8;key++)@autoreleasepool {
        uint64_t t=tick();
        id<MTLFunction> f=withLayout(library,key);
        uint64_t elapsed=tick()-t;
        probe(dev,f,ars[1+(key&3)],"alias",0,key,key&3,elapsed,f==funcs[1+(key&3)]);
    }
    return 0;
}}
