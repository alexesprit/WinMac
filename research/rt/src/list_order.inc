// New MSL stage only. Main still uses the original three argument buffers.
    assert(repeat==1 && groups<=1024);
    auto keys=[dev newBufferWithLength:cb.length+guard*2 options:MTLResourceStorageModeShared];
    auto view=[keys newTextureWithDescriptor:td offset:guard bytesPerRow:cb.length];
    check(view!=nil,@"ordered R32Uint");
    Entry shifted[320];
    memcpy(shifted,heaps[0].contents,sizeof(shifted));
    shifted[273]={keys.gpuAddress+guard,view.gpuResourceID._impl,cb.length};
    auto ordered=[dev newBufferWithBytes:shifted length:sizeof(shifted) options:0];
    check(ordered!=nil,@"ordered heap");
    NSMutableDictionary<NSString*,id<MTLComputePipelineState>> *methods=[NSMutableDictionary dictionary];
    for(NSString *key in @[@"rank",@"network",@"copy"]){
        NSString *file=[dest stringByAppendingPathComponent:[key stringByAppendingString:@".metallib"]];
        NSError *error=nil;
        auto lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:file] error:&error];
        check(lib!=nil,error);
        auto desc=[MTLComputePipelineDescriptor new];
        desc.computeFunction=[lib newFunctionWithName:@"order_tiles"];
        desc.requiredThreadsPerThreadgroup=MTLSizeMake(256,1,1);
        desc.maxTotalThreadsPerThreadgroup=256;
        studyArchive(dev,desc,file);
        auto pipeline=[dev newComputePipelineStateWithDescriptor:desc options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&error];
        check(pipeline!=nil && pipeline.threadExecutionWidth==32,error);
        methods[key]=pipeline;
        fprintf(stderr,"%s width %lu local %lu\n",key.UTF8String,
            pipeline.threadExecutionWidth,pipeline.staticThreadgroupMemoryLength);
    }
