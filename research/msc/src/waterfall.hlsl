// Independent executable model. Single Wave32, active mask can include holes.
// Resource heap entries 0 and 1 are buffers, 2..33 are textures.
[RootSignature("RootFlags(CBV_SRV_UAV_HEAP_DIRECTLY_INDEXED | SAMPLER_HEAP_DIRECTLY_INDEXED)")]
[numthreads(32,1,1)]
void main(uint3 tid:SV_DispatchThreadID) {
    ByteAddressBuffer src=ResourceDescriptorHeap[0];
    RWByteAddressBuffer dst=ResourceDescriptorHeap[1];
    uint v=src.Load(4*tid.x),tex=v&31,samp=(v>>5)&3;
    float2 uv=float2((8.5f+((v>>8)&7))*0.125f, (0.5f+((v>>11)&7))*0.125f);
    bool live=(v&128)!=0;
    uint result=0xabad1dea;
#if MODE == 2
    Texture2D<float> t=ResourceDescriptorHeap[NonUniformResourceIndex(tex+2)];
    SamplerState s=SamplerDescriptorHeap[NonUniformResourceIndex(samp)];
    if(live) result=asuint(t.SampleLevel(s,uv,0));
#else
    uint bit=1u<<WaveGetLaneIndex();
    uint outer=WaveActiveBallot(live).x;
    [loop] for(uint o=0;outer!=0 && o<4;++o){
        uint si=WaveReadLaneAt(samp,firstbitlow(outer));
        uint subset=outer&WaveActiveBallot(si==samp).x;
        SamplerState s=SamplerDescriptorHeap[si];
#if MODE == 1
        Texture2D<float> t=ResourceDescriptorHeap[NonUniformResourceIndex(tex+2)];
        if(subset&bit) result=asuint(t.SampleLevel(s,uv,0));
#else
        uint inner=subset;
        [loop] for(uint i=0;inner!=0 && i<32;++i){
#if MODE == 3
            // Stress if-conversion, with a finite cap. Record any missing lane.
            uint ti=0;
            if(inner&bit) ti=WaveReadLaneFirst(tex);
            uint seen=WaveActiveBallot(ti==tex).x&inner;
#else
            uint ti=WaveReadLaneAt(tex,firstbitlow(inner));
            uint seen=WaveActiveBallot(ti==tex).x&inner;
#endif
#if MODE == 3
            Texture2D<float> t=ResourceDescriptorHeap[NonUniformResourceIndex(ti+2)];
#else
            Texture2D<float> t=ResourceDescriptorHeap[ti+2];
#endif
            if(seen&bit) result=asuint(t.SampleLevel(s,uv,0));
            inner&=~seen;
        }
#endif
        outer&=~subset;
    }
#endif
    dst.Store(4*tid.x,result);
}
