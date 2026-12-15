#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
static void check(BOOL ok,id why){ if(!ok){NSLog(@"Gather %@",why);exit(1);} }
#include "../../replay/src/archive.h"
typedef struct {uint64_t address, object, bytes;} Record;
static NSData *readFile(NSString *dir,NSString *name,size_t length){
    NSData *d=[NSData dataWithContentsOfFile:[dir stringByAppendingPathComponent:name]];
    check(d && (!length || d.length==length),name);
    return d;
}
int main(int argc,char **argv){ @autoreleasepool{
    if(argc<7)return 2;
    NSString *dir=@(argv[1]),*dest=@(argv[2]);
    int trials=atoi(argv[3]),reps=atoi(argv[4]),variants=argc-6;
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> queue=[dev newCommandQueue];
    check(queue!=nil,@"device");
    NSMutableArray *states=[NSMutableArray array];
    NSError *err=nil;
    MTLSize shape=MTLSizeMake(8,4,1);
    for(int i=0;i<variants;i++){
        NSString *name=[@(argv[6+i]) stringByAppendingString:@".metallib"];
        NSString *file=[dir stringByAppendingPathComponent:name];
        id<MTLLibrary> lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:file] error:&err];
        check(lib!=nil,err);
        MTLComputePipelineDescriptor *d=[MTLComputePipelineDescriptor new];
        d.computeFunction=[lib newFunctionWithName:@"main"];
        check(d.computeFunction!=nil,file);
        d.requiredThreadsPerThreadgroup=shape;
        d.maxTotalThreadsPerThreadgroup=32;
        studyArchive(dev,d,[dest stringByAppendingPathComponent:name]);
        id<MTLComputePipelineState> ps=[dev newComputePipelineStateWithDescriptor:d
            options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(ps && ps.threadExecutionWidth==32 && !ps.staticThreadgroupMemoryLength,err);
        [states addObject:ps];
    }
    NSUInteger X=32,size=8*X*X*X;
    NSData *tex=readFile(dir,@"textures.bin",5*size);
    NSData *table=readFile(dir,@"tables.bin",8192);
    id<MTLBuffer> values=[dev newBufferWithBytes:table.bytes length:8192 options:0];
    Record heap[9]={0};
    heap[2]=(Record){values.gpuAddress,0,4096};
    heap[3]=(Record){values.gpuAddress+4096,0,4096};
    NSMutableArray *textures=[NSMutableArray array];
    for(int j=0;j<5;j++){
        MTLTextureDescriptor *td=[MTLTextureDescriptor new];
        td.textureType=MTLTextureType3D;td.width=td.height=td.depth=X;
        td.pixelFormat=MTLPixelFormatRGBA16Float;td.usage=MTLTextureUsageShaderRead;
        td.storageMode=MTLStorageModeShared;
        id<MTLTexture> t=[dev newTextureWithDescriptor:td];
        check(t!=nil,@"texture");
        [t replaceRegion:MTLRegionMake3D(0,0,0,X,X,X) mipmapLevel:0 slice:0
                withBytes:(const char*)tex.bytes+j*size bytesPerRow:X*8 bytesPerImage:X*X*8];
        heap[4+j].object=t.gpuResourceID._impl;
        [textures addObject:t];
    }
    printf("distribution,trial,name,us,words,repeat_changes,guard_errors\n");
    for(const char *cases=argv[5];*cases;cases++) @autoreleasepool{
        int c=*cases-'0';
        NSData *data=readFile(dir,[NSString stringWithFormat:@"%d.bin",c],0);
        NSUInteger n=data.length/64;
        check(n%32==0 && n*64==data.length && n && n<=262144,@"size");
        id<MTLBuffer> x=[dev newBufferWithBytes:data.bytes length:data.length options:0];
        id<MTLBuffer> y=[dev newBufferWithLength:data.length+256 options:0];
        heap[0]=(Record){x.gpuAddress,0,data.length};
        heap[1]=(Record){y.gpuAddress,0,data.length};
        MTLSamplerDescriptor *sd=[MTLSamplerDescriptor new];
        sd.normalizedCoordinates=YES;sd.supportArgumentBuffers=YES;
        sd.minFilter=sd.magFilter=c==6?MTLSamplerMinMagFilterLinear:MTLSamplerMinMagFilterNearest;
        sd.rAddressMode=sd.sAddressMode=sd.tAddressMode=MTLSamplerAddressModeClampToEdge;
        id<MTLSamplerState> samp=[dev newSamplerStateWithDescriptor:sd];
        check(samp!=nil,@"sampler");
        Record sample={samp.gpuResourceID._impl,0,0};
        uint64_t root[8]={0};
        NSMutableDictionary *images=[NSMutableDictionary dictionary];
        for(int trial=-1;trial<trials;trial++)for(int j=0;j<variants;j++)@autoreleasepool{
            int v=(trial+1+j)%variants;
            NSString *name=@(argv[6+v]);
            memset(y.contents,0xad,y.length);
            id<MTLCommandBuffer> cb=[queue commandBuffer];
            id<MTLComputeCommandEncoder> e=[cb computeCommandEncoder];
            [e setComputePipelineState:states[v]];
            [e setBytes:heap length:sizeof heap atIndex:0];
            [e setBytes:&sample length:sizeof sample atIndex:1];
            [e setBytes:root length:sizeof root atIndex:2];
            [e useResource:x usage:MTLResourceUsageRead];
            [e useResource:y usage:MTLResourceUsageWrite];
            [e useResource:values usage:MTLResourceUsageRead];
            for(id<MTLTexture> t in textures)[e useResource:t usage:MTLResourceUsageRead];
            int repeat=trial<0?1:reps;
            for(int k=0;k<repeat;k++){
                if(k)[e memoryBarrierWithScope:MTLBarrierScopeBuffers];
                [e dispatchThreadgroups:MTLSizeMake(n/32,1,1) threadsPerThreadgroup:shape];
            }
            [e endEncoding];[cb commit];[cb waitUntilCompleted];
            check(cb.status==MTLCommandBufferStatusCompleted,cb.error);
            NSUInteger guard=0;
            for(NSUInteger k=data.length;k<y.length;k++)guard+=((uint8_t*)y.contents)[k]!=0xad;
            if(trial<0){
                NSData *out=[NSData dataWithBytes:y.contents length:data.length];
                images[name]=out;
                NSString *file=[NSString stringWithFormat:@"%d-%@.bin",c,name];
                check([out writeToFile:[dest stringByAppendingPathComponent:file] atomically:YES],file);
            }
            int diff=memcmp(y.contents,[images[name] bytes],data.length)!=0;
            printf("%d,%d,%s,%.7f,%lu,%d,%lu\n",c,trial,name.UTF8String,
                1e6*(cb.GPUEndTime-cb.GPUStartTime)/repeat,n*16,diff,guard);
            fflush(stdout);
            check(!diff && !guard,name);
            // Keep the argument-buffer sampler strongly referenced through completion.
            check(samp.gpuResourceID._impl==sample.address,@"sampler lifetime");
        }
    }
} }
