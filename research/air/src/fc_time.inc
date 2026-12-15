        NSString *name=path.lastPathComponent.stringByDeletingPathExtension;
        NSString *role=[name componentsSeparatedByString:@"-"].lastObject;
        NSString *archive=@(getenv([NSString stringWithFormat:@"FC_PATH_%u",i].UTF8String));
        auto lib=[dev newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];
        check(lib && lib.functionNames.count==1,error);
        id<MTLComputePipelineState> ps=nil;
        if([role isEqual:@"late"] || [role isEqual:@"empty"]){
            id<MTL4Archive> saved=[dev newArchiveWithURL:[NSURL fileURLWithPath:archive] error:&error];
            check(saved!=nil,error);
            int b=[role isEqual:@"late"]?atoi(getenv("MIX_BITS")):-1;
            ps=[saved newComputePipelineStateWithDescriptor:fourDescriptor(lib,b,shape) error:&error];
        }else{
            MTLBinaryArchiveDescriptor *ad=[MTLBinaryArchiveDescriptor new];
            ad.url=[NSURL fileURLWithPath:archive];
            auto saved=[dev newBinaryArchiveWithDescriptor:ad error:&error];
            check(saved!=nil,error);
            auto d=[MTLComputePipelineDescriptor new];
            d.computeFunction=[lib newFunctionWithName:lib.functionNames.firstObject];
            d.requiredThreadsPerThreadgroup=shape;d.maxTotalThreadsPerThreadgroup=32;
            d.binaryArchives=@[saved];
            ps=[dev newComputePipelineStateWithDescriptor:d options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&error];
        }
