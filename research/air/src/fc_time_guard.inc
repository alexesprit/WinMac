        for(U lane=0;lane<repeat;lane++){
            assert(heaps[lane].length==sizeof(h));
            const Entry *other=(const Entry *)heaps[lane].contents;
            assert(other[21].resource==entries[21].resource && other[273].resource==entries[273].resource);
        }
        if(needsKey(argv[6+i])){
            const auto &key=keys.at(i);
            assert(study_view_admit(key.data(),6,roots,8,words,8192));
        }
        fprintf(stderr,"timed %u %u %u %u %u\n",trial,i,needsKey(argv[6+i]),words[273]>>31,words[21]>>31);
        [e setComputePipelineState:states[i]];
