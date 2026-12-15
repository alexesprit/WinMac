        auto t0=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
        MTLTimestamp c0,c1,g0,g1;
        [dev sampleTimestamps:&c0 gpuTimestamp:&g0];
        [cmd commit];[cmd waitUntilCompleted];[dev sampleTimestamps:&c1 gpuTimestamp:&g1];
        auto t1=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
        check(cmd.status==MTLCommandBufferStatusCompleted,cmd.error);
        double a=cmd.GPUStartTime,b=cmd.GPUEndTime;
        assert(a>0&&b>a&&(b-a)*1e9<1.02*(t1-t0));
        auto data=[samples resolveCounterRange:NSMakeRange(0,8)];
        assert(data.length==8*sizeof(MTLCounterResultTimestamp));
        auto ts=(const MTLCounterResultTimestamp *)data.bytes;
        printf("%u,%u,%s,%.8f,%.12f,%.12f,%llu,%llu,%llu,%llu,%llu",trial,j,build.UTF8String,
            1e6*(b-a),a,b,t1-t0,c0,c1,g0,g1);
        for(U k=0;k<8;k++){
            auto value=(k/2==1&&!order)||(k/2==3&&!split)?0:ts[k].timestamp;
            assert(!value||(value>=g0&&value<=g1));
            printf(",%llu",value);
        }
        printf("\n");fflush(stdout);
        assert(samplers.count==16);
        ClassOutput actual(1024);cls.read(clsInput,actual);
        for(U id:ids){
            U n=actual.buf.at(281).at(8*id);assert(n<=1024);
            [stream appendBytes:actual.buf.at(280).data()+1024*id length:n*4];
        }
        checkRank(actual,rank,ids,order,threshold);
        compareBuckets(actual,canonical);
        auto bytes=(const unsigned char *)ranges.contents;
        for(U k=0;k<guard;k++)assert(bytes[k]==0x76&&bytes[k+guard+nbytes]==0x76);
        if(split){
            NSString *p=[build stringByAppendingString:@".records"];
            if(trial==0)save(dest,p,bytes+guard,nbytes);
            else {
                NSData *x=[NSData dataWithContentsOfFile:[dest stringByAppendingPathComponent:p] options:NSDataReadingMappedIfSafe error:nil];
                check(x.length==nbytes&&!memcmp(bytes+guard,x.bytes,nbytes),p);
            }
        }
        if(trial==0||trial==reps){
            auto readback=[q commandBuffer];auto blit=[readback blitCommandEncoder];
            for(NSNumber *idx in back)[blit copyFromTexture:outputs[idx] toTexture:back[idx]];
            [blit endEncoding];[readback commit];[readback waitUntilCompleted];
            check(readback.status==MTLCommandBufferStatusCompleted,readback.error);
            for(auto &[idx,im]:in.tex)if(im.kind>=4096){
                transfer(im.kind==4100?back[@(idx)]:outputs[@(idx)],im,false);
                auto name=[NSString stringWithFormat:@"%@-%u-%u.bin",build,trial,idx];
                save(dest,name,im.data.data(),im.data.size()*16);
            }
        }
    }
    assert(stream.length==(1+reps)*count*4096);
    save(dest,@"stream.bin",stream.bytes,stream.length);
}}
