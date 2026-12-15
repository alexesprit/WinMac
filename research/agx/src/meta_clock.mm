// Reuse the whole-shader timestamp fixture and the study probe's strict archive lookup.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <mach/mach_time.h>
#include <vector>
#include <cassert>
using U=uint32_t;
static void check(bool ok,id message){if(!ok){NSLog(@"meta timer %@",message);exit(1);}}
int main(int argc,const char **argv){@autoreleasepool {
    assert(argc>=9);
    const U words=atoi(argv[1]),groups=atoi(argv[2]),reps=atoi(argv[3]),bits=atoi(argv[4]),count=argc-6;
    const U lanes=64*groups;
    assert(words>0 && lanes>0 && 64*words+lanes<=65536 && (bits==16||bits==32));
    auto dev=MTLCreateSystemDefaultDevice();auto q=[dev newCommandQueue];check(q!=nil,@"GPU");
    NSMutableArray<id<MTLComputePipelineState>> *states=[NSMutableArray array];
    NSMutableArray *functions=[NSMutableArray array];
    for(int j=6;j<argc;j++){
        NSError *error=nil;
        auto prefix=@(argv[j]);
        auto source=[NSString stringWithContentsOfFile:[prefix stringByAppendingString:@".metal"]
                    encoding:NSUTF8StringEncoding error:&error];check(source!=nil,error);
        auto opts=[MTLCompileOptions new];opts.mathMode=MTLMathModeSafe;opts.preprocessorMacros=@{@"VARIANT":@0};
        auto lib=[dev newLibraryWithSource:source options:opts error:&error];check(lib!=nil,error);
        auto d=[MTLComputePipelineDescriptor new];d.computeFunction=[lib newFunctionWithName:@"test"];
        check(d.computeFunction!=nil,@"kernel");
        for(id fn in functions)check(fn!=d.computeFunction,@"duplicate function identity");
        [functions addObject:d.computeFunction];
        auto ad=[MTLBinaryArchiveDescriptor new];
        ad.url=[NSURL fileURLWithPath:[prefix stringByAppendingString:@".archive"]];
        auto ar=[dev newBinaryArchiveWithDescriptor:ad error:&error];check(ar!=nil,error);
        d.binaryArchives=@[ar];
        auto state=[dev newComputePipelineStateWithDescriptor:d options:MTLPipelineOptionFailOnBinaryArchiveMiss
                   reflection:nil error:&error];
        check(state && state.threadExecutionWidth==32 && state.maxTotalThreadsPerThreadgroup>=64,error);
        [states addObject:state];
    }
    auto x=[dev newBufferWithLength:65536*sizeof(U) options:MTLResourceStorageModeShared];
    U *in=(U*)x.contents;
    for(U j=0;j<65536;j++) {
        U u=(j+37u)*747796405u+2891336453u;
        u=((u>>((u>>28u)+4u))^u)*277803737u;
        in[j]=((u>>22u)^u)&(bits==16?0xffffu:~0u);
    }
    std::vector<U> expected(lanes*8+64,0xcccccccc);
    for(U i=0;i<lanes;i++){
        U h=i+12345;
        for(U j=words;j>0;j--)h=(h^in[(j-1)*64+i])*0x01000193u;
        expected[8*i]=h;
    }
    // SETUP
    NSMutableArray<id<MTLBuffer>> *out=[NSMutableArray array];
    for(U k=0;k<=runs;k++){
        auto buf=[dev newBufferWithLength:expected.size()*sizeof(U) options:MTLResourceStorageModeShared];
        check(buf!=nil,@"output");memset(buf.contents,0xcc,buf.length);[out addObject:buf];
    }
    auto cmd=[q commandBuffer];
    const int pre=3*int(count);
    for(int step=-pre;step<int(runs);step++){
        U pos=step<0?step+3*count:step;
        U i=(pos/count+pos%count)%count;
        auto desc=[MTLComputePassDescriptor computePassDescriptor];
        if(step>=0){
            auto mark=desc.sampleBufferAttachments[0];mark.sampleBuffer=counters;
            mark.startOfEncoderSampleIndex=step*2;mark.endOfEncoderSampleIndex=step*2+1;
        }
        auto e=[cmd computeCommandEncoderWithDescriptor:desc];
        [e setComputePipelineState:states[i]];
        [e setBuffer:x offset:0 atIndex:0];
        [e setBuffer:out[step<0?runs:step] offset:0 atIndex:1];
        [e dispatchThreadgroups:MTLSizeMake(groups,1,1) threadsPerThreadgroup:MTLSizeMake(64,1,1)];
        [e endEncoding];
    }
    // RESOLVE
        auto output=out[step];
        check(!memcmp(output.contents,expected.data(),output.length),@"output or sentinel error");
    }
    auto memory=[NSData dataWithBytes:expected.data() length:expected.size()*sizeof(U)];
    check([memory writeToFile:@(argv[5]) atomically:YES],@"reference");
    fprintf(stderr,"passed=%u lanes=%u guard=64\n",runs,lanes);
    return 0;
}}
