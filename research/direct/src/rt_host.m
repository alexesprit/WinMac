#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
static void check(BOOL ok,id why){ if(!ok){NSLog(@"fixture %@",why);exit(1);} }
#include "../../replay/src/archive.h"
typedef struct { uint64_t va,id64,metadata; } Entry;
enum { groups=32, lanes=32, n=groups*lanes };
static id<MTLTexture> image(id<MTLDevice> d,unsigned index){
    MTLTextureDescriptor *td=[MTLTextureDescriptor new];
    td.textureType=(index==3 || index==8)?MTLTextureType3D:(index==4?MTLTextureTypeCube:MTLTextureType2D);
    td.pixelFormat=index==8?MTLPixelFormatRGBA32Float:MTLPixelFormatRGBA16Float;
    td.storageMode=MTLStorageModeShared;
    td.usage=index==8?MTLTextureUsageShaderWrite:MTLTextureUsageShaderRead;
    td.width=index==8?8:index==3?8:index==4?4:16;
    td.height=index==8?4:index==7?1:td.width;
    td.depth=index==8?groups:index==3?8:1;
    td.mipmapLevelCount=index==8?1:index==4?3:index==3?4:5;
    id<MTLTexture> t=[d newTextureWithDescriptor:td];
    check(t!=nil,@"image");
    if(index==8)return t;
    for(unsigned face=0;face<(index==4?6:1);face++)
    for(unsigned level=0;level<td.mipmapLevelCount;level++){
        NSUInteger x=MAX(1,td.width>>level),y=MAX(1,td.height>>level),z=MAX(1,td.depth>>level);
        __fp16 *data=calloc(x*y*z*4,sizeof(__fp16));
        for(unsigned k=0;k<z;k++)for(unsigned j=0;j<y;j++)for(unsigned i=0;i<x;i++){
            unsigned pos=((k*y+j)*x+i);
            unsigned value=index*128+level*256+face*16+pos;
            for(unsigned c=0;c<4;c++)data[pos*4+c]=value+c;
        }
        [t replaceRegion:MTLRegionMake3D(0,0,0,x,y,z) mipmapLevel:level slice:face withBytes:data bytesPerRow:x*8 bytesPerImage:x*y*8];
        free(data);
    }
    return t;
}
static void save(NSString *path,NSString *tag,void *data,NSUInteger len){
    NSString *name=[path stringByAppendingString:tag];
    check([[NSData dataWithBytes:data length:len] writeToFile:name atomically:YES],name);
}
int main(int argc,char **argv){@autoreleasepool{
    if(argc<5)return 2;
    NSString *folder=@(argv[1]), *dest=@(argv[2]);
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> queue=[dev newCommandQueue];
    check(queue!=nil,@"device");
    NSMutableArray *states=[NSMutableArray array], *textures=[NSMutableArray array], *samplers=[NSMutableArray array];
    NSError *err=nil;
    BOOL line=[@(argv[3]) hasPrefix:@"rtline"];
    MTLSize shape=line?MTLSizeMake(32,1,1):MTLSizeMake(8,4,1);
    for(int i=3;i<argc;i++){
        check([@(argv[i]) hasPrefix:@"rtline"]==line,@"matching geometry");
        NSString *path=[folder stringByAppendingPathComponent:[@(argv[i]) stringByAppendingString:@".metallib"]];
        id<MTLLibrary> lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&err];
        check(lib!=nil,err);
        MTLComputePipelineDescriptor *desc=[MTLComputePipelineDescriptor new];
        check(lib.functionNames.count==1,@"one compute entry");
        desc.computeFunction=[lib newFunctionWithName:lib.functionNames.firstObject];
        desc.requiredThreadsPerThreadgroup=shape;desc.maxTotalThreadsPerThreadgroup=32;
        studyArchive(dev,desc,path);
        id<MTLComputePipelineState> ps=[dev newComputePipelineStateWithDescriptor:desc options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(ps && ps.threadExecutionWidth==32 && ps.staticThreadgroupMemoryLength==0,err);
        [states addObject:ps];
    }
    Entry heap[11]={}, dynamic[2]={};
    for(unsigned i=0;i<2;i++){
        MTLSamplerDescriptor *sd=[MTLSamplerDescriptor new];
        sd.supportArgumentBuffers=YES;
        sd.normalizedCoordinates=YES;
        sd.minFilter=sd.magFilter=i?MTLSamplerMinMagFilterLinear:MTLSamplerMinMagFilterNearest;
        sd.mipFilter=MTLSamplerMipFilterNearest;
        sd.sAddressMode=sd.tAddressMode=sd.rAddressMode=MTLSamplerAddressModeClampToEdge;
        id<MTLSamplerState> sampler=[dev newSamplerStateWithDescriptor:sd];
        check(sampler!=nil,@"sampler");
        [samplers addObject:sampler];dynamic[i].va=sampler.gpuResourceID._impl;
    }
    id<MTLTexture> volume=nil;
    for(unsigned i=1;i<=8;i++){
        if(i==5 || i==6)continue;
        id<MTLTexture> t=image(dev,i);
        heap[i].id64=t.gpuResourceID._impl;
        [textures addObject:t];
        if(i==8)volume=t;
    }
    id<MTLBuffer> output=[dev newBufferWithLength:n*128+256 options:0];
    id<MTLBuffer> table=[dev newBufferWithLength:n*20 options:0];
    id<MTLBuffer> atom=[dev newBufferWithLength:n*4+256 options:0];
    id<MTLBuffer> typed=[dev newBufferWithLength:n*16+256 options:0];
    id<MTLBuffer> rootTable=[dev newBufferWithLength:256 options:0];
    id<MTLBuffer> staticSmp=[dev newBufferWithBytes:dynamic length:sizeof(Entry) options:0];
    check(output&&table&&atom&&typed&&rootTable&&staticSmp,@"buffers");
    for(unsigned i=0;i<n*5;i++)((uint32_t*)table.contents)[i]=0x3f700000u+i;
    ((uint32_t*)rootTable.contents)[0]=0x3f765432u;
    MTLTextureDescriptor *td=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:MTLPixelFormatRGBA32Uint width:n resourceOptions:0 usage:MTLTextureUsageShaderWrite];
    id<MTLTexture> view=[typed newTextureWithDescriptor:td offset:0 bytesPerRow:n*16];
    check(view!=nil,@"typed view");
    heap[0]=(Entry){output.gpuAddress,0,n*128};
    heap[5]=(Entry){table.gpuAddress,0,n*20};
    heap[6]=(Entry){atom.gpuAddress,0,n*4};
    heap[9]=(Entry){typed.gpuAddress,view.gpuResourceID._impl,n*16};
    heap[10]=(Entry){rootTable.gpuAddress,0,256};
    uint64_t root[6]={0x5281u,1,0,0xd41700000000ull,rootTable.gpuAddress,staticSmp.gpuAddress};
    uint8_t readback[n*16];
    printf("case,name,us\n");
    for(unsigned profile=0;profile<3;profile++){
        heap[1].metadata=profile==1?0x40000000:0;
        heap[3].metadata=profile==1?0x3f800000:0;
        root[0]=profile==2?0x100005281ull:0x5281u;
        root[1]=profile==2?0:1;
        for(int i=3;i<argc;i++)@autoreleasepool{
            memset(output.contents,0xa5,output.length);
            memset(typed.contents,0xc9,typed.length);
            memset(atom.contents,0xe3,atom.length);
            for(unsigned j=0;j<n;j++)((uint32_t*)atom.contents)[j]=0xb400u+j;
            memset(readback,0xcc,sizeof readback);
            [volume replaceRegion:MTLRegionMake3D(0,0,0,8,4,groups) mipmapLevel:0 slice:0 withBytes:readback bytesPerRow:8*16 bytesPerImage:8*4*16];
            id<MTLCommandBuffer> cb=[queue commandBuffer];
            id<MTLComputeCommandEncoder> e=[cb computeCommandEncoder];
            [e setComputePipelineState:states[i-3]];
            [e setBytes:heap length:sizeof heap atIndex:0];
            [e setBytes:dynamic length:sizeof dynamic atIndex:1];
            [e setBytes:root length:sizeof root atIndex:2];
            for(id<MTLTexture> t in textures)[e useResource:t usage:(t==volume?MTLResourceUsageWrite:MTLResourceUsageRead)];
            for(id<MTLBuffer> buf in @[rootTable,table,staticSmp])[e useResource:buf usage:MTLResourceUsageRead];
            [e useResource:view usage:MTLResourceUsageWrite];
            [e useResource:atom usage:MTLResourceUsageRead|MTLResourceUsageWrite];
            [e useResource:output usage:MTLResourceUsageWrite];
            [e dispatchThreadgroups:MTLSizeMake(groups,1,1) threadsPerThreadgroup:shape];
            [e endEncoding]; [cb commit]; [cb waitUntilCompleted];
            check(cb.status==MTLCommandBufferStatusCompleted,cb.error);
            NSString *prefix=[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"%d-%s",profile,argv[i]]];
            save(prefix,@".main",output.contents,output.length);
            save(prefix,@".typed",typed.contents,typed.length);
            save(prefix,@".atom",atom.contents,atom.length);
            [volume getBytes:readback bytesPerRow:8*16 bytesPerImage:8*4*16 fromRegion:MTLRegionMake3D(0,0,0,8,4,groups) mipmapLevel:0 slice:0];
            save(prefix,@".volume",readback,sizeof readback);
            printf("%u,%s,%.5f\n",profile,argv[i],(cb.GPUEndTime-cb.GPUStartTime)*1e6);
            check(samplers.count==2,@"sampler lifetime");
        }
    }
}}
