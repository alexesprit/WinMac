// Valid only on the restricted synthetic layouts specified by class_inputs.hpp.
// Caller supplies Foundation, Metal, and check(). Preserve archived descriptors.
#pragma once
#include "class_inputs.hpp"
struct ClassEntry {uint64_t address,resource,meta;};
static_assert(sizeof(ClassEntry)==24);
static id<MTLComputePipelineState> classPSO(id<MTLDevice> dev,NSString *path){
    NSError *error=nil;
    auto lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];
    check(lib && lib.functionNames.count==1,error);
    auto d=[MTLComputePipelineDescriptor new];
    d.computeFunction=[lib newFunctionWithName:lib.functionNames.firstObject];
    d.requiredThreadsPerThreadgroup=MTLSizeMake(8,4,1);d.maxTotalThreadsPerThreadgroup=32;
    auto ad=[MTLBinaryArchiveDescriptor new];
    ad.url=[NSURL fileURLWithPath:[path stringByAppendingString:@".archive"]];
    auto saved=[dev newBinaryArchiveWithDescriptor:ad error:&error];check(saved!=nil,error);
    d.binaryArchives=@[saved];
    auto ps=[dev newComputePipelineStateWithDescriptor:d options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&error];
    check(ps && ps.threadExecutionWidth==32 && ps.staticThreadgroupMemoryLength==0,error);
    return ps;
}
struct ClassBuffers {
    static constexpr U guard=4096;
    NSMutableArray<id<MTLResource>> *readers=[NSMutableArray array],*writers=[NSMutableArray array];
    NSMutableDictionary<NSNumber *,id<MTLBuffer>> *raw=[NSMutableDictionary dictionary];
    NSMutableDictionary<NSNumber *,id<MTLTexture>> *views=[NSMutableDictionary dictionary];
    id<MTLBuffer> heap,table;
    uint64_t rootData[6]={};
    U width,height;
    explicit ClassBuffers(id<MTLDevice> dev,ClassInputs &in):width(in.width),height(in.height){
        ClassEntry h[320]={},s[8]={};memcpy(rootData,in.root,32);
        table=[dev newBufferWithBytes:s length:sizeof(s) options:0];
        [readers addObject:table];rootData[5]=table.gpuAddress;
        for(auto &[i,words]:in.buf){
            auto b=[dev newBufferWithBytes:words.data() length:4*words.size() options:0];check(b!=nil,@(i));
            [readers addObject:b];
            if(i==999)rootData[4]=b.gpuAddress;
            else h[i]={b.gpuAddress,0,b.length};
        }
        for(auto &[i,im]:in.tex){
            auto td=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA32Float width:im.w height:im.h mipmapped:NO];
            td.storageMode=MTLStorageModeShared;td.usage=MTLTextureUsageShaderRead;
            auto t=[dev newTextureWithDescriptor:td];check(t!=nil,@(i));
            [t replaceRegion:MTLRegionMake2D(0,0,im.w,im.h) mipmapLevel:0 withBytes:im.data.data() bytesPerRow:16*im.w];
            [readers addObject:t];h[i].resource=t.gpuResourceID._impl;
        }
        for(U i:{272,278,279,280,281}){
            bool list=i==279||i==280;
            NSUInteger bytes=i==272?4*in.classes.size():(list?32*width*height*4:1024);
            auto b=[dev newBufferWithLength:2*guard+bytes options:0];check(b!=nil,@(i));
            raw[@(i)]=b;
            memset(b.contents,0xa7,b.length);h[i]={b.gpuAddress+guard,0,bytes};
            if(i==272)memcpy((char *)b.contents+guard,in.classes.data(),bytes);
            auto keep=i==272?readers:writers;
            [keep addObject:b];
            if(list||i==272){
                auto use=MTLTextureUsageShaderRead|(list?MTLTextureUsageShaderWrite:0);
                auto td=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:MTLPixelFormatR32Uint width:bytes/4 resourceOptions:0 usage:use];
                auto view=[b newTextureWithDescriptor:td offset:guard bytesPerRow:bytes];
                check(view!=nil,@(i));
                [keep addObject:view];views[@(i)]=view;h[i].resource=view.gpuResourceID._impl;
            }
        }
        heap=[dev newBufferWithBytes:h length:sizeof(h) options:0];check(heap!=nil,@"classifier heap");
    }
    void init(const ClassOutput &fresh){
        for(auto &[i,words]:fresh.buf){
            auto b=raw[@(i)];assert(b.length==words.size()*4+2*guard);
            memcpy((char*)b.contents+guard,words.data(),words.size()*4);
        }
    }
    void encode(id<MTLComputeCommandEncoder> e,id<MTLComputePipelineState> pipeline){
        [e setComputePipelineState:pipeline];
        [e setBuffer:heap offset:0 atIndex:0];
        [e setBuffer:table offset:0 atIndex:1];
        [e setBytes:rootData length:sizeof(rootData) atIndex:2];
        for(id<MTLResource> b in readers)[e useResource:b usage:MTLResourceUsageRead];
        for(id<MTLResource> b in writers)[e useResource:b usage:MTLResourceUsageRead|MTLResourceUsageWrite];
        [e dispatchThreadgroups:MTLSizeMake(width,height,1) threadsPerThreadgroup:MTLSizeMake(8,4,1)];
    }
    void read(const ClassInputs &in,ClassOutput &out){
        for(NSNumber *slot in raw){
            auto b=raw[slot];auto data=(const unsigned char *)b.contents;
            for(U i=0;i<guard;i++)assert(data[i]==0xa7&&data[b.length-guard+i]==0xa7);
            U j=slot.unsignedIntValue;
            if(j==272)assert(!memcmp(data+guard,in.classes.data(),in.classes.size()*4));
            else memcpy(out.buf.at(j).data(),data+guard,b.length-2*guard);
        }
    }
};
