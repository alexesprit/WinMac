// Reuse the study's archive loader, require a 32-lane pipeline.
    id<MTLComputePipelineState> ps[4];
    NSString *names[]={@"mxprivate",@"mxexchange",@"sggram",@"mpgram"};
    for(int v=0;v<4;v++){
        MTLComputePipelineDescriptor *d=[MTLComputePipelineDescriptor new];
        d.computeFunction=[lib newFunctionWithName:names[v]];
        d.maxTotalThreadsPerThreadgroup=64;
        d.requiredThreadsPerThreadgroup=MTLSizeMake(8,8,1);
        NSString *stem=[file stringByAppendingFormat:@".%@",names[v]];
        studyArchive(gpu,d,stem);
        ps[v]=[gpu newComputePipelineStateWithDescriptor:d options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&error];
        check(ps[v] && ps[v].threadExecutionWidth==32,error);
        fprintf(stderr,"%s %lu %lu\n",names[v].UTF8String,ps[v].threadExecutionWidth,ps[v].staticThreadgroupMemoryLength);
    }
    const unsigned groups=256,panels=groups*64,n=panels*64,words=panels*10;
    id<MTLBuffer> a=[gpu newBufferWithLength:4*n options:MTLResourceStorageModeShared];
    id<MTLBuffer> c=[gpu newBufferWithLength:4*words+128 options:MTLResourceStorageModeShared];
    id<MTLCommandQueue> queue=[gpu newCommandQueue];
    FILE *raw=fopen("outputs.bin","wbx");assert(raw);
    puts("mode,v,t,reps,us,bad");
    for(int mode=0;mode<2;mode++){
        unsigned seed=213;float *x=a.contents;
        for(int z=0;z<n;z++){
            seed=1664525*seed+1013904223;
            x[z]=(int)((seed>>8)-8388608u)/8388608.f;
            if(!x[z])x[z]=0.5f;
        }
        if(mode){
            for(int j=0;j<groups;j+=2){
                x[j*4096]=0.f;x[j*4096+1]=INFINITY;
                x[j*4096+2]=-0.f;x[j*4096+3]=0x1p-141f;
            }
        }
        NSData *keep=[NSData dataWithBytes:x length:4*n];
        NSData *ref=nil;
        for(int t=-3;t<(mode?0:24);t++)for(int z=0;z<4;z++){@autoreleasepool{
            int v=(t<0)?z:((int[]){0,1,3,2}[z]+t)%4;
            int reps=(t<0)?1:8;
            memset(c.contents,0xfe,4*words+128);
            id<MTLCommandBuffer> cb=[queue commandBuffer];
            id<MTLComputeCommandEncoder> enc=[cb computeCommandEncoder];
            [enc setComputePipelineState:ps[v]];
            [enc setBuffer:a offset:0 atIndex:0];[enc setBuffer:c offset:0 atIndex:1];
            for(int rep=0;rep<reps;rep++){
                if(rep)[enc memoryBarrierWithScope:MTLBarrierScopeBuffers];
                [enc dispatchThreadgroups:MTLSizeMake(groups,1,1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];
            }
            [enc endEncoding];[cb commit];[cb waitUntilCompleted];check(cb.status==MTLCommandBufferStatusCompleted,cb.error);
            assert(!memcmp(x,keep.bytes,n*4));
            if(t==-3){
                assert(fwrite(c.contents,4,words,raw)==words);
                if(!v)ref=[NSData dataWithBytes:c.contents length:4*words];
            }
            const uint32_t *u=c.contents,*want=ref.bytes;
            for(unsigned j=words;j<words+32;j++)assert(u[j]==0xfefefefe);
            unsigned bad=0;
            for(unsigned j=0;j<words;j++)bad+=u[j]!=want[j];
            printf("%d,%d,%d,%d,%.4f,%u\n",mode,v,t,reps,(cb.GPUEndTime-cb.GPUStartTime)*1000000./reps,bad);
        }}
    }
    assert(!fclose(raw));
}}
