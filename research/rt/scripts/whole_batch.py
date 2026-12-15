"""Resident timing alternative. All output surfaces have separate storage per dispatch and library."""
from whole_device import *
def make(serial=True):
    # Compile a private copy so the isolated-timing and per-dispatch controls stay reproducible.
    s=(root/'rt/src/whole_time.inc').read_text()
    lo=s.index('    NSMutableArray<NSDictionary*> *snapshots')
    hi=s.index('    MTLTimestamp c0',lo)
    s=s[:lo]+'''    constexpr unsigned repeat=8;
    assert(count*repeat<=40 && groups==1024);
    NSMutableArray<NSDictionary*> *outputs=[NSMutableArray array];
    NSMutableArray<id<MTLBuffer>> *heaps=[NSMutableArray array];
    for(auto &[idx,im]:in.tex)if(idx==285 || idx==290)initial[@(idx)]=makeImage(dev,q,idx,im);
    for(U j=0;j<count*repeat;j++){
        NSMutableDictionary *set=[NSMutableDictionary dictionary];
        for(auto &[idx,im]:in.tex)if(im.kind>=4096){
            auto t=makeImage(dev,q,idx,im);
            set[@(idx)]=t;h[idx].resource=t.gpuResourceID._impl;
        }
        [outputs addObject:set];
        [heaps addObject:[dev newBufferWithBytes:h length:sizeof(h) options:0]];
    }
    auto cmd=[q commandBuffer];
    const int pre=3*int(count);
    for(int phase=-pre;phase<int(runs);phase++){
        U step=phase>=0?phase:phase+pre;
        U trial=step/count,j=step%count,i=(trial+j)%count;
        auto setup=[cmd blitCommandEncoder];
        for(U l=0;l<repeat;l++)for(NSNumber *slot in initial)
            [setup copyFromTexture:initial[slot] toTexture:outputs[i*repeat+l][slot]];
        [setup endEncoding];
        auto desc=[MTLComputePassDescriptor computePassDescriptor];
        if(phase>=0){
            auto mark=desc.sampleBufferAttachments[0];mark.sampleBuffer=counters;
            mark.startOfEncoderSampleIndex=step*2;mark.endOfEncoderSampleIndex=step*2+1;
        }
        auto e=[cmd computeCommandEncoderWithDescriptor:desc];
        [e setComputePipelineState:states[i]];
        [e setBytes:s length:sizeof(s) atIndex:1];
        [e setBytes:root length:sizeof(root) atIndex:2];
        for(id<MTLResource> b in keep)[e useResource:b usage:MTLResourceUsageRead];
        for(auto &[idx,im]:in.tex)if(im.kind<4096)[e useResource:images[@(idx)] usage:MTLResourceUsageRead];
        for(U l=0;l<repeat;l++){
            [e setBuffer:heaps[i*repeat+l] offset:0 atIndex:0];
            for(id<MTLTexture> t in outputs[i*repeat+l].allValues)[e useResource:t usage:MTLResourceUsageRead|MTLResourceUsageWrite];
            [e dispatchThreadgroups:MTLSizeMake(groups,1,1) threadsPerThreadgroup:shape];
        }
        [e endEncoding];
    }
    '''+s[hi:]
    s=s.replace('(t1-t0)*factor,','(t1-t0)*factor/repeat,')
    lo=s.index('        for(auto &[idx,im]:out)')
    s=s[:lo]+'''    }
    for(U i=0;i<count;i++)for(U l=0;l<repeat;l++)@autoreleasepool{
        for(auto &[idx,im]:out)if(im.kind>=4096){
            transfer(outputs[i*repeat+l][@(idx)],im,false);
            NSString *path=[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"gpu-%u-%u.bin",i,idx]];
            auto values=[NSData dataWithBytesNoCopy:im.data.data() length:16*im.data.size() freeWhenDone:NO];
            if(!l)check([values writeToFile:path atomically:YES],path);
            else check([values isEqualToData:[NSData dataWithContentsOfFile:path options:NSDataReadingMappedIfSafe error:nil]],path);
        }
    }
    fprintf(stderr,"copies %u\\n",repeat);
'''
    name='serial' if serial else 'batch'
    if serial:
        # Each variant uses the same eight output sets. Resets of both
        # read/write images now depend on the preceding compute pass. Save
        # all final repeats after timing in a separate pass per library.
        s=s.replace('count*repeat;j++','(count+1)*repeat;j++')
        s=s.replace('for(int phase=-pre;phase<int(runs);phase++){',
                    'for(int phase=-pre;phase<int(runs+count);phase++){')
        s=s.replace('if(phase>=0){','if(phase>=0 && phase<int(runs)){')
        s=s.replace('outputs[i*repeat+l]','outputs[l]').replace('heaps[i*repeat+l]','heaps[l]')
        s=s.replace('transfer(outputs[l]', 'transfer(outputs[(i+1)*repeat+l]')
        s=s.replace('        [e endEncoding];','''        [e endEncoding];
        if(phase>=int(runs)){
            auto snap=[cmd blitCommandEncoder];
            for(U l=0;l<repeat;l++)for(NSNumber *idx in outputs[l])
                [snap copyFromTexture:outputs[l][idx] toTexture:outputs[(i+1)*repeat+l][idx]];
            [snap endEncoding];
        }''')
    code=(root/'rt/src/whole_device.mm').read_text().replace('#include "whole_time.inc"',s)
    (a/(name+'.mm')).write_text(code)
    sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17','-DWHOLE_COUNTERS','-I',root/'rt/src','-framework','Foundation','-framework','Metal',a/(name+'.mm'),'-o',a/name],check=True)
if __name__=='__main__':make('overlap' not in sys.argv)
