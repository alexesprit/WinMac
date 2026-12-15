    // Actual R32Uint output view is retained. No readback upload between stages.
    U w=atoi(getenv("CL_W")),hgt=atoi(getenv("CL_H"));
    U ordinal=atoi(getenv("CL_INDEX")),slot=atoi(getenv("CL_SLOT"));
    U which=slot==280?281:278;
    assert(ordinal<32 && (slot==280||slot==279));
    const U extent=w*hgt,length=32*extent*4,start=extent*ordinal;
    ClassInputs classifier(w,hgt,atoi(getenv("CL_PATTERN")),atoi(getenv("CL_ENABLE")),atoi(getenv("CL_SECOND")));
    ClassBuffers buffers(dev,classifier);
    ClassOutput cold(extent),predicted=cold;
    auto producer=classPSO(dev,@(getenv("CL_PSO")));
    auto cb=buffers.raw[@(slot)];
    auto classify=buffers.views[@(slot)];
    assert(cb.length==2*ClassBuffers::guard+length);
    auto fresh=[&](){
        buffers.init(cold);
        auto cmd=[q commandBuffer];auto e=[cmd computeCommandEncoder];
        buffers.encode(e,producer);[e endEncoding];
        [cmd commit];[cmd waitUntilCompleted];check(cmd.status==MTLCommandBufferStatusCompleted,cmd.error);
        buffers.read(classifier,predicted);
        predicted.write(std::string(dest.fileSystemRepresentation)+"/produced");
        assert(predicted.buf.at(which).at(ordinal*8)==groups);
        auto row=predicted.buf.at(slot).data()+start;
        bool seen[1024]={};
        for(U j=0;j<groups;j++){
            U x=row[j]&255,y=(row[j]>>8)&255;
            assert(x<w&&y<hgt&&!seen[x+32*y]);seen[x+32*y]=true;
            if(slot==280)assert(classifier.groupClass(x,y)==ordinal);
        }
        // Reuse the earlier membership checker. This diagnostic is never bound.
        std::vector<U> diagnostic(1024);
        for(U j=0;j<groups;j++)diagnostic[j]=row[j]&65535;
        auto bytes=[NSData dataWithBytes:diagnostic.data() length:4096];
        check([bytes writeToFile:[dest stringByAppendingPathComponent:@"input.list"] atomically:YES],@"diagnostic");
    };
    fresh();
    [keep addObject:cb];[keep addObject:classify];
    h[273]={cb.gpuAddress+ClassBuffers::guard,classify.gpuResourceID._impl,length};
    auto td=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:MTLPixelFormatR32Uint width:length/4 resourceOptions:0 usage:MTLTextureUsageShaderRead];
