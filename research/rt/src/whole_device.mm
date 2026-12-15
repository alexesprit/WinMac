#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include "whole_data.hpp"
#include <mach/mach_time.h>
static void check(BOOL ok,id why){if(!ok){NSLog(@"Gather fixture %@",why);exit(1);}}
#include "../../replay/src/archive.h"
using namespace Fixture;
struct Entry { uint64_t address,resource,meta; };
static_assert(sizeof(Entry)==24);
using Texture=id<MTLTexture>;
static void transfer(Texture t,Image &im,bool write){
    unsigned n=im.kind==7?im.d:1,d=im.kind==4||im.kind==4100?im.d:1;
    auto region=MTLRegionMake3D(0,0,0,im.w,im.h,d);
    for(U j=0;j<n;j++){
        V *data=im.data.data()+j*im.w*im.h;
        if(write)
            [t replaceRegion:region mipmapLevel:0 slice:j withBytes:data bytesPerRow:16*im.w bytesPerImage:16*im.w*im.h];
        else
            [t getBytes:data bytesPerRow:16*im.w bytesPerImage:16*im.w*im.h fromRegion:region mipmapLevel:0 slice:j];
    }
}
static Texture makeImage(id<MTLDevice> dev,id<MTLCommandQueue> q,U slot,Image &im){
    auto td=[MTLTextureDescriptor new];
    td.textureType=im.kind==7?MTLTextureType2DArray:(im.kind==4||im.kind==4100)?MTLTextureType3D:MTLTextureType2D;
    bool depth=slot==36;
    td.storageMode=depth?MTLStorageModePrivate:MTLStorageModeShared;
    td.pixelFormat=depth?MTLPixelFormatDepth32Float:MTLPixelFormatRGBA32Float;
    td.usage=MTLTextureUsageShaderRead|(im.kind>=4096?MTLTextureUsageShaderWrite:0);
    td.width=im.w;td.height=im.h;
    if(im.kind==7)td.arrayLength=im.d;
    else td.depth=im.d;
    Texture t=[dev newTextureWithDescriptor:td];check(t!=nil,@(slot));
    if(!depth)transfer(t,im,true);
    else {
        NSUInteger row=((im.w*4+255)/256)*256;
        id<MTLBuffer> b=[dev newBufferWithLength:im.h*row options:0];
        check(b!=nil,@"depth data");
        for(U y=0;y<im.h;y++)for(U x=0;x<im.w;x++)
            ((U*)b.contents)[x+y*(row/4)]=im.data[y*im.w+x][0];
        auto cmd=[q commandBuffer];
        auto e=[cmd blitCommandEncoder];
        [e copyFromBuffer:b sourceOffset:0 sourceBytesPerRow:row sourceBytesPerImage:0
            sourceSize:MTLSizeMake(im.w,im.h,1) toTexture:t destinationSlice:0 destinationLevel:0 destinationOrigin:MTLOriginMake(0,0,0)];
        [e endEncoding];[cmd commit];[cmd waitUntilCompleted];
        check(cmd.status==MTLCommandBufferStatusCompleted,cmd.error);
    }
    return t;
}
int main(int argc,char **argv){@autoreleasepool {
    assert(argc>=7);
    NSString *dest=@(argv[1]);
    U mode=atoi(argv[3]),groups=atoi(argv[4]),reps=atoi(argv[5]),count=argc-6;
    assert(mode<=5 && groups>=1 && groups<=1024 && reps<=32);
    Inputs in(argv[2],mode);
    auto dev=MTLCreateSystemDefaultDevice();auto q=[dev newCommandQueue];check(q!=nil,@"queue");
    auto shape=MTLSizeMake(8,4,1);
    NSMutableArray *states=[NSMutableArray array],*keep=[NSMutableArray array],*samplers=[NSMutableArray array];
    NSMutableDictionary<NSNumber*,id<MTLTexture>> *images=[NSMutableDictionary dictionary];
    for(unsigned i=0;i<count;i++){
        NSError *error=nil;
        NSString *path=@(argv[6+i]);
        id<MTLLibrary> lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];
        check(lib && lib.functionNames.count==1,error);
        auto d=[MTLComputePipelineDescriptor new];
        d.computeFunction=[lib newFunctionWithName:lib.functionNames.firstObject];
        d.requiredThreadsPerThreadgroup=shape;d.maxTotalThreadsPerThreadgroup=32;
        studyArchive(dev,d,path);
        auto ps=[dev newComputePipelineStateWithDescriptor:d options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&error];
        check(ps && ps.threadExecutionWidth==32 && ps.staticThreadgroupMemoryLength==0,error);
        [states addObject:ps];fprintf(stderr,"state %u width=32 shared=0 %s\n",i,argv[6+i]);
    }
    Entry h[320]={},s[8]={};
    for(U j=0;j<8;j++){
        auto d=[MTLSamplerDescriptor new];
        d.normalizedCoordinates=YES;d.supportArgumentBuffers=YES;
        d.minFilter=d.magFilter=MTLSamplerMinMagFilterNearest;d.mipFilter=MTLSamplerMipFilterNotMipmapped;
        d.sAddressMode=d.tAddressMode=d.rAddressMode=MTLSamplerAddressModeClampToEdge;
        if(j==7)d.compareFunction=MTLCompareFunctionLessEqual;
        auto obj=[dev newSamplerStateWithDescriptor:d];check(obj!=nil,@"sampler");
        s[j].address=obj.gpuResourceID._impl;[samplers addObject:obj];
    }
    id<MTLBuffer> stat=[dev newBufferWithBytes:s length:sizeof(s) options:0];
    [keep addObject:stat];
    uint64_t root[6]={};memcpy(root,in.root,32);root[5]=stat.gpuAddress;
    for(auto &[idx,words]:in.buf) {
        auto b=[dev newBufferWithBytes:words.data() length:words.size()*4 options:0];check(b!=nil,@(idx));
        if(idx==999)root[4]=b.gpuAddress;
        else h[idx]={b.gpuAddress,0,b.length};
        [keep addObject:b];
    }
    for(auto &[idx,im]:in.tex) {
        auto t=makeImage(dev,q,idx,im);
        images[@(idx)]=t;h[idx].resource=t.gpuResourceID._impl;
    }
    auto cb=[dev newBufferWithBytes:in.classes.data() length:in.classes.size()*4 options:0];
    auto td=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:MTLPixelFormatR32Uint width:in.classes.size() resourceOptions:0 usage:MTLTextureUsageShaderRead];
    auto classify=[cb newTextureWithDescriptor:td offset:0 bytesPerRow:cb.length];
    check(classify!=nil,@"classification view");[keep addObject:cb];[keep addObject:classify];
    h[273]={cb.gpuAddress,classify.gpuResourceID._impl,cb.length};
    auto heap=[dev newBufferWithBytes:h length:sizeof h options:0];check(heap!=nil,@"heap");
    auto out=in.tex;
#ifdef WHOLE_COUNTERS
#include "whole_time.inc"
#else
    printf("trial,position,index,us\n");fflush(stdout);
    for(U trial=0;trial<=reps;trial++)for(U j=0;j<count;j++)@autoreleasepool{
        U i=(j+trial)%count;
        for(auto &[idx,im]:in.tex)if(im.kind>=4096)transfer(images[@(idx)],im,true);
        auto cmd=[q commandBuffer];
        auto e=[cmd computeCommandEncoder];
        [e setComputePipelineState:states[i]];
        [e setBuffer:heap offset:0 atIndex:0];
        [e setBytes:s length:sizeof(s) atIndex:1];
        [e setBytes:root length:sizeof(root) atIndex:2];
        for(id<MTLResource> b in keep)[e useResource:b usage:MTLResourceUsageRead];
        for(auto &[idx,im]:in.tex)
            [e useResource:images[@(idx)] usage:MTLResourceUsageRead|(im.kind>=4096?MTLResourceUsageWrite:0)];
        [e dispatchThreadgroups:MTLSizeMake(groups,1,1) threadsPerThreadgroup:shape];
        [e endEncoding];[cmd commit];[cmd waitUntilCompleted];
        check(cmd.status==MTLCommandBufferStatusCompleted,cmd.error);
        check(samplers.count==8,@"sampler lifetime");
        printf("%u,%u,%u,%.6f\n",trial,j,i,1e6*(cmd.GPUEndTime-cmd.GPUStartTime));fflush(stdout);
        for(auto &[idx,im]:out)if(im.kind>=4096){
            transfer(images[@(idx)],im,false);
            NSString *path=[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"gpu-%u-%u.bin",i,idx]];
            auto data=[NSData dataWithBytesNoCopy:im.data.data() length:16*im.data.size() freeWhenDone:NO];
            if(!trial)check([data writeToFile:path atomically:YES],path);
            else check([data isEqualToData:[NSData dataWithContentsOfFile:path options:NSDataReadingMappedIfSafe error:nil]],path);
        }
    }
#endif
}}
