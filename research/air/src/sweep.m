#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <assert.h>
#include <stdint.h>
static void check(BOOL ok,id err){if(!ok){NSLog(@"sweep failed %@",err);exit(1);}}
#include "../../replay/src/archive.h"

static uint32_t asword(float x){uint32_t z;memcpy(&z,&x,4);return z;}
static float value(uint32_t x){float z;memcpy(&z,&x,4);return z;}
static unsigned errors(const uint32_t *restrict got,const uint32_t *restrict x,unsigned n,int mask){
    unsigned bad=0;
    if(mask){
        for(unsigned i=0;i<n;i++){
            uint32_t w=x[i];
            uint32_t expected=(((w&0x7f800000u)==0)?3u:0u) | (((w&0x7fffffffu)==0)?4u:0u);
            bad+=(got[i]!=expected);
        }
    }else{
        for(unsigned i=0;i<n;i++){
            uint32_t w=x[i];
            uint32_t expected=(w&0x7fffffffu)>0x7f800000u?0x7fc00000u:asword((float)(_Float16)value(w));
            bad+=got[i]!=expected;
        }
    }
    return bad;
}
int main(int argc,char**argv){@autoreleasepool{
    assert(argc>=4 && argc<=10);
    unsigned kernels=argc-3;
    NSString *out=@(argv[1]);
    const uint32_t count=1u<<22;
    uint32_t chunks=atoi(argv[2]);
    assert(chunks>0 && chunks<=1024);
    const size_t bytes=count*4;
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> q=[dev newCommandQueue];
    check(q!=nil,@"Metal");
    id<MTLBuffer> x=[dev newBufferWithLength:bytes options:0];
    id<MTLBuffer> root=[dev newBufferWithLength:256 options:0];
    memset(root.contents,0,256);
    uint64_t cbv[]={root.gpuAddress,0,root.length};
    uint64_t zero[8]={0};
    NSMutableArray *states=[NSMutableArray array],*ys=[NSMutableArray array];
    for(unsigned i=0;i<kernels;i++)@autoreleasepool{
        NSError *err=nil;
        NSString *path=@(argv[i+3]);
        id<MTLLibrary> lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&err];
        check(lib.functionNames.count==1,err);
        MTLComputePipelineDescriptor *d=[MTLComputePipelineDescriptor new];
        d.computeFunction=[lib newFunctionWithName:lib.functionNames.firstObject];
        check(d.computeFunction!=nil,path);
        d.requiredThreadsPerThreadgroup=i?MTLSizeMake(64,1,1):MTLSizeMake(8,4,1);
        d.maxTotalThreadsPerThreadgroup=i?64:32;
        studyArchive(dev,d,[out stringByAppendingPathComponent:path.lastPathComponent]);
        id<MTLComputePipelineState> p=[dev newComputePipelineStateWithDescriptor:d
            options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(p && p.threadExecutionWidth==32,err);
        [states addObject:p];
        [ys addObject:[dev newBufferWithLength:bytes+256 options:0]];
    }
    puts("batch,first,last,kernel,words,errors,canary_errors,first_output,last_output,gpu_us");
    for(unsigned j=0;j<chunks;j++)@autoreleasepool{
        const unsigned segment=chunks==1024?j:(j*439u+1023)%1024;
        const uint32_t base=segment*count;
        uint32_t *input=x.contents;
        for(unsigned k=0;k<count;k++)input[k]=base+k;
        id<MTLCommandBuffer> cmd=[q commandBuffer];
        id<MTLComputeCommandEncoder> e=[cmd computeCommandEncoder];
        for(unsigned i=0;i<kernels;i++){
            id<MTLBuffer> y=ys[i];
            memset(y.contents,0xad,y.length);
            uint64_t records[]={x.gpuAddress,0,bytes,y.gpuAddress,0,bytes};
            [e setComputePipelineState:states[i]];
            [e setBytes:records length:sizeof records atIndex:0];
            [e setBytes:zero length:sizeof zero atIndex:1];
            [e setBytes:cbv length:sizeof cbv atIndex:2];
            [e useResource:x usage:MTLResourceUsageRead];
            [e useResource:y usage:MTLResourceUsageWrite];
            [e useResource:root usage:MTLResourceUsageRead];
            [e dispatchThreadgroups:MTLSizeMake(count/(i?256:32),1,1)
                threadsPerThreadgroup:i?MTLSizeMake(64,1,1):MTLSizeMake(8,4,1)];
        }
        [e endEncoding];[cmd commit];[cmd waitUntilCompleted];
        check(cmd.status==MTLCommandBufferStatusCompleted,cmd.error);
        for(unsigned i=0;i<kernels;i++){
            id<MTLBuffer> y=ys[i];
            uint32_t *got=y.contents;
            unsigned bad=errors(got,input,count,i==0),guard=0;
            for(unsigned k=count;k<count+64;k++)guard+=got[k]!=0xadadadad;
            printf("%u,%08x,%08x,%u,%u,%u,%u,%08x,%08x,%.3f\n",j,base,base+count-1,i,count,bad,guard,
                   got[0],got[count-1],1.e6*(cmd.GPUEndTime-cmd.GPUStartTime));
        }
        fflush(stdout);
    }
}}
