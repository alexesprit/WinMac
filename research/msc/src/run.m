#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
static void check(BOOL ok, NSError *e, const char *stage){
    if(!ok){fprintf(stderr,"%s: %s\n",stage,e.description.UTF8String?:"failed");exit(1);}
}
int main(int argc,char **argv){@autoreleasepool{
    id<MTLDevice> d=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> q=[d newCommandQueue];
    check(q && argc>1,nil,"device or arguments");
    fprintf(stderr,"%s\n",d.name.UTF8String);
    for(id<MTLCounterSet> s in d.counterSets)fprintf(stderr,"counter set: %s\n",s.name.UTF8String);
    const int n=1<<20;
    id<MTLBuffer> x=[d newBufferWithLength:n*4 options:0],y=[d newBufferWithLength:n*4 options:0];
    uint32_t *a=x.contents,*b=y.contents,seed=173;
    for(int i=0;i<n;i++)a[i]=(seed=1664525u*seed+1013904223u);
    a[0]=0;a[1]=~0u;a[2]=0x80000000;
    int j=3;
    for(int e=24;e<32;e++)for(int k=0;k<1000;k++)for(int t=-1;t<=1;t++)
        a[j++]=(1u<<e)+(2*k+1)*(1u<<(e-24))+t;
    BOOL rounding=getenv("ROUND_TEST")!=NULL;
    if(rounding){
        j=0;
        for(unsigned h=0;h<65536;h++){
            _Float16 v;uint16_t bits=h;memcpy(&v,&bits,2);
            float f=v;uint32_t u;memcpy(&u,&f,4);
            a[j++]=u;
            if((h&0x7fff)<0x7c00){
                bits=h+1;memcpy(&v,&bits,2);
                float next=(h&0x7fff)==0x7bff?copysignf(65536,f):(float)v;
                float mid=(f+next)*0.5f;memcpy(&u,&mid,4);
                a[j++]=u-1;a[j++]=u;a[j++]=u+1;
            }
        }
        for(uint32_t sign=0;sign<2;sign++)for(unsigned m=0;m<1024;m++)
            for(unsigned l=0;l<3;l++)a[j++]=(sign<<31)|0x7f800000|(m<<13)|(l==2?8191:l);
        fprintf(stderr,"edge words=%d\n",j);
    }
    uint64_t heap[]={x.gpuAddress,0,n*4,y.gpuAddress,0,n*4};
    uint32_t zero[8]={};
    NSMutableArray *ps=[NSMutableArray array];
    for(int i=1;i<argc;i++){
        NSString *path=@(argv[i]); NSError *err=nil;
        id<MTLLibrary> lib;
        if([path hasSuffix:@".metal"]){
            MTLCompileOptions *opt=[MTLCompileOptions new];
            opt.mathMode=MTLMathModeSafe;
            lib=[d newLibraryWithSource:[NSString stringWithContentsOfFile:path encoding:NSUTF8StringEncoding error:&err] options:opt error:&err];
        }else lib=[d newLibraryWithURL:[NSURL fileURLWithPath:path] error:&err];
        check(lib!=nil,err,"library");
        MTLComputePipelineDescriptor *desc=[MTLComputePipelineDescriptor new];
        desc.computeFunction=[lib newFunctionWithName:lib.functionNames.firstObject];
        id<MTLBinaryArchive> ar=[d newBinaryArchiveWithDescriptor:[MTLBinaryArchiveDescriptor new] error:&err];
        check([ar addComputePipelineFunctionsWithDescriptor:desc error:&err],err,"archive");
        NSURL *url=[NSURL fileURLWithPath:[path stringByAppendingString:@".archive"]];
        check([ar serializeToURL:url error:&err],err,"save");
        MTLBinaryArchiveDescriptor *ad=[MTLBinaryArchiveDescriptor new];ad.url=url;
        id<MTLBinaryArchive> hit=[d newBinaryArchiveWithDescriptor:ad error:&err];check(hit!=nil,err,"reload");
        desc.binaryArchives=@[hit];
        id<MTLComputePipelineState> p=[d newComputePipelineStateWithDescriptor:desc options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(p!=nil,err,"strict pipeline");
        fprintf(stderr,"%s width=%lu max=%lu tg=%lu\n",argv[i],p.threadExecutionWidth,p.maxTotalThreadsPerThreadgroup,p.staticThreadgroupMemoryLength);
        [ps addObject:p];
    }
    puts("trial,path,us,errors,first1");
    for(int t=0;t<14;t++)for(int k=0;k<argc-1;k++)@autoreleasepool{
        int i=1+(k+t)%(argc-1);
        memset(b,0xa5,n*4);
        id<MTLCommandBuffer> cb=[q commandBuffer];
        id<MTLComputeCommandEncoder> e=[cb computeCommandEncoder];
        [e setComputePipelineState:ps[i-1]];
        uint64_t pair[]={x.gpuAddress,y.gpuAddress};
        if ([@(argv[i]).lastPathComponent isEqual:@"two.metallib"]) [e setBytes:pair length:sizeof pair atIndex:0];
        else [e setBytes:heap length:sizeof heap atIndex:0];
        [e setBytes:zero length:sizeof zero atIndex:1];
        [e setBytes:zero length:sizeof zero atIndex:2];
        [e useResource:x usage:MTLResourceUsageRead];[e useResource:y usage:MTLResourceUsageWrite];
        for(int r=0;r<16;r++){
            if(r)[e memoryBarrierWithScope:MTLBarrierScopeBuffers];
            [e dispatchThreadgroups:MTLSizeMake(n/256,1,1) threadsPerThreadgroup:MTLSizeMake(64,1,1)];
        }
        [e endEncoding];[cb commit];[cb waitUntilCompleted];
        check(cb.status==MTLCommandBufferStatusCompleted,cb.error,"dispatch");
        unsigned errors=0;
        BOOL scale=strstr(argv[i],"scale.")!=NULL;
        for(int l=0;l<n;l++){
            float want=scale?(float)((a[l]>>16)*32768u+(a[l]&65535u)):(float)a[l];
            uint32_t v;memcpy(&v,&want,4);
            if(rounding){
                float f;memcpy(&f,a+l,4);_Float16 h=f;
                uint16_t u;memcpy(&u,&h,2);
                v=(a[l]&0x7fffffff)>0x7f800000 ? ((a[l]>>16)&32768)|32256|((a[l]>>13)&511) : u;
                if(!t && v!=b[l] && errors<4)fprintf(stderr,"%s %08x expected=%04x got=%04x\n",argv[i],a[l],v,b[l]);
            }
            errors+=v!=b[l];
        }
        printf("%d,%s,%.5f,%u,%08x\n",t,argv[i],(cb.GPUEndTime-cb.GPUStartTime)*1e6/16,errors,b[1]);
        if(errors && !rounding)return 2;
    }
}}
