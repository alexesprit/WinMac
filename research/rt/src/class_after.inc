        ClassOutput after(extent);buffers.read(classifier,after);
        for(U x:{278,281}){
            const auto &ref=predicted.buf.at(x);auto &r=after.buf.at(x);
            for(U n=0;n<r.size();n++)assert(r[n]==(n%8==1||n%8==2?1:ref[n]));
        }
        auto active=after.buf.at(slot).data()+start;
        if([method isEqualToString:@"copy"])expected.assign(active,active+groups);
        [history appendBytes:active length:groups*4];
        for(U x:{279,280}){
            auto &data=after.buf.at(x);
            for(U n=0;n<32;n++){
                U size=after.buf.at(x==280?281:278)[8*n];
                assert(size<=extent);
                std::sort(data.begin()+extent*n,data.begin()+extent*n+size);
            }
            check(data==byClass.buf.at(x),@"changed membership, payload or padding");
        }
        if(trial==reps&&j==count-1){
            check([history writeToFile:[dest stringByAppendingPathComponent:@"stream.bin"] atomically:YES],@"stream");
        }
        fprintf(stderr,"appended %u %u %llu %llu\n",trial,i,v[4].timestamp,v[5].timestamp);
