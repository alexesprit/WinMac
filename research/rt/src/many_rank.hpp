#pragma once
// The caller owns the input heaps. This stage has its own guarded output.
struct ManyRank {
    using U=uint32_t;
    static constexpr U guard=4096;
    id<MTLBuffer> result,status;
    id<MTLTexture> view;
    id<MTLComputePipelineState> pipeline;
    const U w,h;
    ManyRank(id<MTLDevice> dev,NSString *path,U width,U height,bool archive):w(width),h(height){
        assert(w && w<=32 && h && h<=32);
        NSError *err=nil;
        auto lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&err];check(lib!=nil,err);
        auto d=[MTLComputePipelineDescriptor new];
        d.computeFunction=[lib newFunctionWithName:@"many_rank"];
        d.requiredThreadsPerThreadgroup=MTLSizeMake(256,1,1);d.maxTotalThreadsPerThreadgroup=256;
        if(archive)studyArchive(dev,d,path);
        else{
            auto ad=[MTLBinaryArchiveDescriptor new];
            ad.url=[NSURL fileURLWithPath:[path stringByAppendingString:@".archive"]];
            auto saved=[dev newBinaryArchiveWithDescriptor:ad error:&err];check(saved!=nil,err);
            d.binaryArchives=@[saved];
        }
        pipeline=[dev newComputePipelineStateWithDescriptor:d options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        check(pipeline && pipeline.threadExecutionWidth==32,err);
        U bytes=w*h*32*4;
        status=[dev newBufferWithLength:32*4+2*guard options:0];
        result=[dev newBufferWithLength:bytes+2*guard options:0];
        auto td=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:MTLPixelFormatR32Uint width:bytes/4 resourceOptions:0 usage:MTLTextureUsageShaderRead];
        view=[result newTextureWithDescriptor:td offset:guard bytesPerRow:bytes];
        check(view && result && status,@"rank allocations");
    }
    void reset(){
        memset(result.contents,0xab,result.length);
        memset(status.contents,0x7b,status.length);
    }
    void encode(id<MTLComputeCommandEncoder> e,id<MTLBuffer> keys,id<MTLBuffer> counts,
                const U *ids,U num,U method,U threshold){
        assert(method<=2 && num && num<=32);
        assert(keys.length==result.length && counts.length==2*guard+1024);
        bool seen[32]={};
        for(U i=0;i<num;i++){assert(ids[i]<32&&!seen[ids[i]]);seen[ids[i]]=true;}
        U cfg[4]={w,h,threshold,method};
        [e setComputePipelineState:pipeline];
        [e setBuffer:keys offset:guard atIndex:0];
        [e setBuffer:result offset:guard atIndex:1];
        [e setBuffer:counts offset:guard atIndex:2];
        [e setBytes:cfg length:16 atIndex:3];
        [e setBytes:ids length:num*4 atIndex:4];
        [e setBuffer:status offset:guard atIndex:5];
        [e dispatchThreadgroups:MTLSizeMake(num,1,1) threadsPerThreadgroup:MTLSizeMake(256,1,1)];
    }
};
