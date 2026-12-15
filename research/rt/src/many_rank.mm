#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <cassert>
static void check(BOOL ok,id why){if(!ok){NSLog(@"rank %@",why);exit(1);}}
#include "../../replay/src/archive.h"
#include "many_rank.hpp"
using U=uint32_t;
static id<MTLBuffer> data(id<MTLDevice> dev,NSString *d,NSString *k){
    auto blob=[NSData dataWithContentsOfFile:[d stringByAppendingPathComponent:k]];
    check(blob!=nil,k);return [dev newBufferWithBytes:blob.bytes length:blob.length options:0];
}
static void save(id<MTLBuffer> b,NSString *d,NSString *k){
    auto blob=[NSData dataWithBytes:b.contents length:b.length];
    check([blob writeToFile:[d stringByAppendingPathComponent:k] atomically:YES],k);
}
int main(int argc,char **argv){@autoreleasepool{
    assert(argc>=3);
    auto dev=MTLCreateSystemDefaultDevice();auto q=[dev newCommandQueue];check(q!=nil,@"queue");
    for(int i=2;i<argc;i++)@autoreleasepool{
        NSString *d=@(argv[i]);auto cfg=data(dev,d,@"config");
        assert(cfg.length==36*4);auto p=(U *)cfg.contents;
        auto keys=data(dev,d,@"input");auto counts=data(dev,d,@"headers");
        ManyRank rank(dev,@(argv[1]),p[0],p[1],i==2);rank.reset();
        auto cmd=[q commandBuffer];auto e=[cmd computeCommandEncoder];
        rank.encode(e,keys,counts,p+4,32,p[2],p[3]);
        [e endEncoding];[cmd commit];[cmd waitUntilCompleted];
        check(cmd.status==MTLCommandBufferStatusCompleted,cmd.error);
        save(keys,d,@"input.out");save(counts,d,@"headers.out");
        save(rank.result,d,@"output");save(rank.status,d,@"status");
        printf("%d,%llu,%f\n",i-2,(unsigned long long)rank.pipeline.staticThreadgroupMemoryLength,1e6*(cmd.GPUEndTime-cmd.GPUStartTime));fflush(stdout);
    }
}}
