        // One immutable heap and view table per process. Check the actual
        // bytes and bound texture formats as close as possible to dispatch.
        assert(count==10 && repeat==1);
        assert(viewWords && viewWords.gpuAddress==root[4] && viewWords.contents);
        assert(viewWords.length==8192*4 && heaps[0].length==sizeof(h));
        Entry entries[320];
        memcpy(entries,heaps[0].contents,sizeof(entries));
        assert(entries[21].resource==auxView.gpuResourceID._impl);
        assert(entries[273].resource==classify.gpuResourceID._impl);
        uint32_t words[8192], roots[8];
        memcpy(words,viewWords.contents,sizeof(words));
        memcpy(roots,root,sizeof(roots));
        assert(roots[4]==16*32 && roots[5]==272*32);
        assert(classify.pixelFormat==((words[273]>>31)?MTLPixelFormatR32Uint:MTLPixelFormatR32Float));
        assert(auxView.pixelFormat==((words[21]>>31)?MTLPixelFormatRGBA32Uint:MTLPixelFormatRGBA32Float));
        U fallback=(i/5)*5, chosen=fallback;
        if(i!=fallback){
            const auto &key=keys.at(i);
            assert(!study_view_admit(key.data(),6,roots,4,words,8192));
            assert(!study_view_admit(key.data(),6,roots,8,words,273));
            if(study_view_admit(key.data(),6,roots,8,words,8192))chosen=i;
        }
        fprintf(stderr,"view selected %u %u %u %u %u\n",trial,i,chosen,words[273]>>31,words[21]>>31);
        [e setComputePipelineState:states[chosen]];
