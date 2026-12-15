// Separate processes for compilation, read-only lookup, and wrong-key checks.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <time.h>
#include "fc_four.h"
static void ok(BOOL v,NSString *s) {if(!v){NSLog(@"%@",s);exit(1);}}
static uint64_t stamp(void) {return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);}
static int verify(id<MTLDevice> dev,id<MTLComputePipelineState> p,int key,NSString *file) {
    id<MTLCommandQueue> q=[dev newCommandQueue];
    id<MTLBuffer> b=[dev newBufferWithLength:512 options:MTLResourceStorageModeShared];
    memset(b.contents,0xcd,512);
    id<MTLCommandBuffer> cb=[q commandBuffer];
    id<MTLComputeCommandEncoder> enc=[cb computeCommandEncoder];
    [enc setComputePipelineState:p];[enc setBuffer:b offset:128 atIndex:0];
    [enc dispatchThreads:MTLSizeMake(64,1,1) threadsPerThreadgroup:MTLSizeMake(64,1,1)];
    [enc endEncoding];[cb commit];[cb waitUntilCompleted];
    ok(cb.status==MTLCommandBufferStatusCompleted,cb.error.description);
    uint32_t *v=b.contents;int errors=0;
    for(int i=0;i<128;i++){
        int j=i-32;
        uint32_t ref=j<0||j>=64?0xcdcdcdcd:(((key<0?j:key)&1)?j*7+3:j^83);
        errors+=v[i]!=ref;
    }
    ok([[NSData dataWithBytes:v length:512] writeToFile:file atomically:YES],@"output");
    return errors;
}
int main(int argc,char **argv){ @autoreleasepool{
    assert(argc>=10);
    // mode lib prefix out w h d and key:archive pairs. Zero width for synthetic.
    NSString *mode=@(argv[1]),*prefix=@(argv[3]),*dest=@(argv[4]);
    BOOL binary=[mode isEqual:@"binary"],scriptOnly=[mode isEqual:@"script"];
    BOOL dual=[mode isEqual:@"dual"];
    BOOL make=[mode isEqual:@"write"]||binary||scriptOnly||dual;
    ok(make||[mode isEqual:@"read"],@"bad action");
    MTLSize shape=MTLSizeMake(atoi(argv[5]),atoi(argv[6]),atoi(argv[7]));
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
    NSError *error=nil;
    uint64_t a=stamp();
    id<MTLLibrary> lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:@(argv[2])] error:&error];
    ok(lib && lib.functionNames.count==1,error.description);
    uint64_t library=stamp()-a;
    id<MTL4Compiler> compiler=nil;
    id<MTL4PipelineDataSetSerializer> capture=nil;
    if(make){
        MTL4PipelineDataSetSerializerDescriptor *sd=[MTL4PipelineDataSetSerializerDescriptor new];
        sd.configuration=(scriptOnly?0:MTL4PipelineDataSetSerializerConfigurationCaptureBinaries) |
                         (binary?0:MTL4PipelineDataSetSerializerConfigurationCaptureDescriptors);
        capture=[dev newPipelineDataSetSerializerWithDescriptor:sd];
        MTL4CompilerDescriptor *cd=[MTL4CompilerDescriptor new];
        cd.pipelineDataSetSerializer=capture;
        compiler=[dev newCompilerWithDescriptor:cd error:&error];
        ok(capture && compiler,error.description);
    }
    printf("index,key,slot,lib_ns,desc_ns,open_ns,create_ns,hit,error,simd,tg,bad\n");
    for(int i=8;i<argc;i++)@autoreleasepool{
        int key=-2,slot=-2;
        assert(sscanf(argv[i],"%d:%d",&key,&slot)==2 && key>=-1 && slot>=-1);
        uint64_t b=stamp();
        MTL4ComputePipelineDescriptor *d=fourDescriptor(lib,key,shape);
        uint64_t c=stamp();
        NSString *src=[NSString stringWithFormat:@"%@%d.archive",prefix,slot];
        NSError *e=nil;
        id<MTL4Archive> ar=nil;
        if(!make)ar=[dev newArchiveWithURL:[NSURL fileURLWithPath:src] error:&e];
        uint64_t m=stamp();
        id<MTLComputePipelineState> p=make?[compiler newComputePipelineStateWithDescriptor:d compilerTaskOptions:nil error:&e]:
            [ar newComputePipelineStateWithDescriptor:d error:&e];
        uint64_t n=stamp();
        int bad=-1;
        if(p){
            if(make&&!binary&&!dual){
                NSData *script=[capture serializeAsPipelinesScriptWithError:&e];
                if(script)ok([script writeToFile:[src stringByAppendingString:@".script"] atomically:YES],@"script");
                else fprintf(stderr,"script %s\n",e.description.UTF8String);
                e=nil;
            }
            if(make&&!scriptOnly){
                NSURL *url=[NSURL fileURLWithPath:src].absoluteURL;
                BOOL flushed=[capture serializeAsArchiveAndFlushToURL:url error:&e];
                if(!flushed)fprintf(stderr,"cannot flush %s error %s\n",url.fileSystemRepresentation,e.description.UTF8String);
                ok(flushed,@"serializer flush");
            }
            if(!shape.width)bad=verify(dev,p,key,[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"test%d.out",i-8]]);
        } else fprintf(stderr,"key %d slot %d open %d %s\n",key,slot,ar!=nil,e.description.UTF8String);
        printf("%d,%d,%d,%llu,%llu,%llu,%llu,%u,%ld,%zu,%zu,%d\n",i-8,key,slot,library,c-b,m-c,n-m,p!=nil,(long)e.code,
               p.threadExecutionWidth,p.staticThreadgroupMemoryLength,bad);
        fflush(stdout);
    }
    return 0;
}}
