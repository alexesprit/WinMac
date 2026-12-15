#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
static void check(BOOL ok,NSString *s){if(!ok){NSLog(@"%@",s);exit(1);}}
#include "../../replay/src/archive.h"
typedef struct { uint64_t address,object,metadata; } Slot;
static void save(NSString *name,const void *data,size_t bytes){
    NSString *path=[@(getenv("DEST")) stringByAppendingPathComponent:name];
    check([[NSData dataWithBytes:data length:bytes] writeToFile:path atomically:YES],@"save");
}
static unsigned pixel(unsigned t,unsigned x,unsigned y){return 256*t+16*y+x+1;}
static uint32_t expected(unsigned v){
    if(!(v&128))return 0xabad1dea;
    unsigned x=(v>>8)&7,y=(v>>11)&7,tex=v&31,s=(v>>5)&3;
    float value=s==3?0:pixel(tex,s==0?7:s==1?x:7-x,y);
    uint32_t u;memcpy(&u,&value,4);return u;
}
int main(int argc,char **argv){ @autoreleasepool {
    id<MTLDevice> gpu=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> queue=[gpu newCommandQueue];
    check(queue && argc>1,@"device and libraries");
    const unsigned n=65536,guards=64;
    NSMutableArray *ps=[NSMutableArray array],*names=[NSMutableArray array];
    for(int i=1;i<argc;i++){
        NSString *path=@(argv[i]);NSError *err=nil;
        id<MTLLibrary> lib=[gpu newLibraryWithURL:[NSURL fileURLWithPath:path] error:&err];
        check(lib.functionNames.count==1,err.description);
        MTLComputePipelineDescriptor *desc=[MTLComputePipelineDescriptor new];
        desc.computeFunction=[lib newFunctionWithName:lib.functionNames.firstObject];
        desc.requiredThreadsPerThreadgroup=MTLSizeMake(32,1,1);
        desc.maxTotalThreadsPerThreadgroup=32;
        studyArchive(gpu,desc,path);
        id<MTLComputePipelineState> p=[gpu newComputePipelineStateWithDescriptor:desc options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(p && p.threadExecutionWidth==32,err.description);
        [ps addObject:p];[names addObject:path.lastPathComponent.stringByDeletingPathExtension];
        fprintf(stderr,"%s %s width=%lu tg=%lu\n",gpu.name.UTF8String,argv[i],p.threadExecutionWidth,p.staticThreadgroupMemoryLength);
    }
    id<MTLBuffer> x=[gpu newBufferWithLength:n*4 options:MTLResourceStorageModeShared];
    id<MTLBuffer> y=[gpu newBufferWithLength:(n+guards)*4 options:MTLResourceStorageModeShared];
    uint32_t *input=x.contents,*output=y.contents,*want=calloc(n,4);
    Slot heap[34]={{x.gpuAddress,0,x.length},{y.gpuAddress,0,n*4}},samp[4]={0};
    NSMutableArray *textures=[NSMutableArray array];
    NSMutableArray * __attribute__((objc_precise_lifetime)) samplers=[NSMutableArray array];
    MTLSamplerAddressMode modes[]={MTLSamplerAddressModeClampToEdge,MTLSamplerAddressModeRepeat,MTLSamplerAddressModeMirrorRepeat,MTLSamplerAddressModeClampToZero};
    for(int i=0;i<4;i++){
        MTLSamplerDescriptor *sd=[MTLSamplerDescriptor new];sd.supportArgumentBuffers=YES;
        sd.sAddressMode=modes[i];sd.tAddressMode=MTLSamplerAddressModeClampToEdge;
        sd.minFilter=sd.magFilter=MTLSamplerMinMagFilterNearest;
        id<MTLSamplerState> s=[gpu newSamplerStateWithDescriptor:sd];
        check(s!=nil,@"sampler");[samplers addObject:s];samp[i].address=s.gpuResourceID._impl;
    }
    MTLTextureDescriptor *td=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatR32Float width:8 height:8 mipmapped:NO];
    td.storageMode=MTLStorageModeShared;td.usage=MTLTextureUsageShaderRead;
    for(int i=0;i<32;i++){
        id<MTLTexture> t=[gpu newTextureWithDescriptor:td];check(t!=nil,@"texture");
        float texels[64];for(int j=0;j<64;j++)texels[j]=pixel(i,j%8,j/8);
        [t replaceRegion:MTLRegionMake2D(0,0,8,8) mipmapLevel:0 withBytes:texels bytesPerRow:32];
        heap[i+2].object=t.gpuResourceID._impl;[textures addObject:t];
    }
    struct Fixture{ const char *name;unsigned images,samplers,mask; } cases[]={
        {"u1",1,1,0},{"i2",2,1,0},{"i8",8,1,0},{"i32",32,1,0},
        {"s2i1",1,2,0},{"s2i4",4,2,0},{"s4i8",8,4,0},
        {"holes",8,2,1},{"singletons",32,4,2},{"empty",8,2,3},{"random",32,4,4}};
    puts("case,trial,name,us,errors,guards,active");
    for(unsigned c=0;c<sizeof cases/sizeof *cases;c++){
        struct Fixture f=cases[c];
        unsigned active=0,seed=291;
        for(unsigned i=0;i<n;i++){
            unsigned lane=i&31,group=i>>5;
            unsigned r=seed=1664525u*seed+1013904223u;
            unsigned texture=((lane%f.images)+group*7u)&31;
            unsigned sampler=((lane/f.images)%f.samplers+group%3)%4;
            BOOL live=f.mask==0?YES:f.mask==1?(r>>31):f.mask==2?(lane==(group&31)):f.mask==3?NO:!!(r>>30);
            if(f.mask==4){texture=(r>>14)&31;sampler=(r>>19)&3;}
            input[i]=texture|(sampler<<5)|(live<<7)|(r&0x3f00u);active+=live;
            want[i]=expected(input[i]);
        }
        save([NSString stringWithFormat:@"%s.in",f.name],input,4*n);
        save([NSString stringWithFormat:@"%s.expected",f.name],want,4*n);
        int trials=getenv("SHORT")?3:16;
        for(int trial=0;trial<trials;trial++)for(int k=0;k<argc-1;k++) @autoreleasepool {
            int i=(k+trial+c)%(argc-1);
            memset(output,0xcc,(n+guards)*4);
            id<MTLCommandBuffer> cb=[queue commandBuffer];
            id<MTLComputeCommandEncoder> e=[cb computeCommandEncoder];
            [e setComputePipelineState:ps[i]];
            uint32_t zero[16]={0};
            [e setBytes:heap length:sizeof heap atIndex:0];
            [e setBytes:samp length:sizeof samp atIndex:1];
            [e setBytes:zero length:sizeof zero atIndex:2];
            [e useResource:x usage:MTLResourceUsageRead];[e useResource:y usage:MTLResourceUsageWrite];
            for(id<MTLTexture> t in textures)[e useResource:t usage:MTLResourceUsageRead];
            [e dispatchThreadgroups:MTLSizeMake(n/32,1,1) threadsPerThreadgroup:MTLSizeMake(32,1,1)];
            [e endEncoding];[cb commit];[cb waitUntilCompleted];
            check(cb.status==MTLCommandBufferStatusCompleted,cb.error.description);
            unsigned errors=0,damage=0;
            for(unsigned j=0;j<n;j++)if(output[j]!=want[j]){
                if(trial==0&&errors<2)fprintf(stderr,"%s %s i%u input:%x got:%08x want:%08x\n",f.name,[names[i] UTF8String],j,input[j],output[j],want[j]);
                errors++;
            }
            for(unsigned j=n;j<n+guards;j++)damage+=output[j]!=0xcccccccc;
            if(!trial)save([NSString stringWithFormat:@"%s.%@.out",f.name,names[i]],output,(n+guards)*4);
            printf("%s,%d,%s,%.6f,%u,%u,%u\n",f.name,trial,[names[i] UTF8String],(cb.GPUEndTime-cb.GPUStartTime)*1e6,errors,damage,active);
            fflush(stdout);
        }
    }
    free(want);
} }
