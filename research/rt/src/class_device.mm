#import <Metal/Metal.h>
#import <Foundation/Foundation.h>
static void check(BOOL ok,id why){if(!ok){NSLog(@"classify %@",why);exit(1);}}
#include "class_gpu.hpp"
int main(int argc,char **argv){@autoreleasepool{
    assert(argc>=10);
    auto dev=MTLCreateSystemDefaultDevice();auto q=[dev newCommandQueue];check(q!=nil,@"queue");
    ClassInputs in(atoi(argv[2]),atoi(argv[3]),atoi(argv[4]),atoi(argv[5]),atoi(argv[6]));
    ClassBuffers resources(dev,in);
    U reps=atoi(argv[7]),count=argc-8;assert(reps>0&&reps<32);
    ClassOutput fresh(in.width*in.height),out=fresh;
    NSMutableArray *states=[NSMutableArray array];
    for(int i=8;i<argc;i++)[states addObject:classPSO(dev,@(argv[i]))];
    check([dev supportsCounterSampling:MTLCounterSamplingPointAtStageBoundary],@"timestamps");
    auto desc=[MTLCounterSampleBufferDescriptor new];
    for(id<MTLCounterSet> set in dev.counterSets)if([set.name isEqual:MTLCommonCounterSetTimestamp])desc.counterSet=set;
    desc.sampleCount=2;desc.storageMode=MTLStorageModeShared;
    NSError *err=nil;
    auto samples=[dev newCounterSampleBufferWithDescriptor:desc error:&err];check(samples!=nil,err);
    printf("trial,position,index,us,command,c0,c1,g0,g1,begin,end\n");fflush(stdout);
    for(U r=0;r<=reps;r++)for(U j=0;j<count;j++)@autoreleasepool{
        U i=(r+j)%count;
        resources.init(fresh);
        auto cmd=[q commandBuffer];auto d=[MTLComputePassDescriptor computePassDescriptor];
        d.sampleBufferAttachments[0].sampleBuffer=samples;
        d.sampleBufferAttachments[0].startOfEncoderSampleIndex=0;
        d.sampleBufferAttachments[0].endOfEncoderSampleIndex=1;
        auto e=[cmd computeCommandEncoderWithDescriptor:d];
        resources.encode(e,states[i]);[e endEncoding];
        MTLTimestamp c0=0,c1=0,g0=0,g1=0;
        [dev sampleTimestamps:&c0 gpuTimestamp:&g0];[cmd commit];[cmd waitUntilCompleted];
        [dev sampleTimestamps:&c1 gpuTimestamp:&g1];check(cmd.status==MTLCommandBufferStatusCompleted,cmd.error);
        NSData *data=[samples resolveCounterRange:NSMakeRange(0,2)];
        assert(data.length==2*sizeof(MTLCounterResultTimestamp));
        auto ts=(const MTLCounterResultTimestamp *)data.bytes;
        auto b=ts[0].timestamp,t=ts[1].timestamp;
        assert(g0<=b&&t<=g1&&t>b&&c1>c0);
        double us=1.e-3*(t-b)*(c1-c0)/(g1-g0);
        printf("%u,%u,%u,%.6f,%.6f,%llu,%llu,%llu,%llu,%llu,%llu\n",r,j,i,us,1.e6*(cmd.GPUEndTime-cmd.GPUStartTime),c0,c1,g0,g1,b,t);
        fflush(stdout);
        resources.read(in,out);
        out.write(std::string(argv[1])+"/"+std::to_string(r)+"-"+std::to_string(i));
    }
}}
