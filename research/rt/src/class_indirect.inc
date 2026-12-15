        // GPU clears both counters and supplies the Y/Z dimensions as one.
        // Output guards and poison are independently initialized on the host.
        buffers.init(cold);
        auto reset=[cmd blitCommandEncoder];
        for(U b:{278,281}){
            [reset copyFromBuffer:initCounters sourceOffset:0 toBuffer:buffers.raw[@(b)]
                  destinationOffset:ClassBuffers::guard size:1024];
        }
        [reset endEncoding];
        auto classifyDesc=[MTLComputePassDescriptor computePassDescriptor];
        auto cm=classifyDesc.sampleBufferAttachments[0];cm.sampleBuffer=counters;
        cm.startOfEncoderSampleIndex=4;cm.endOfEncoderSampleIndex=5;
        auto classifierEncoder=[cmd computeCommandEncoderWithDescriptor:classifyDesc];
        buffers.encode(classifierEncoder,producer);
        [classifierEncoder endEncoding];
