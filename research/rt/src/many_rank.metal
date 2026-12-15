#include <metal_stdlib>
using namespace metal;

// One 256-thread group per declared class. Inputs and outputs never alias.
// Counter triples are 32 bytes apart. Preserve the original payload word.
kernel void many_rank(device const uint *src [[buffer(0)]],
                      device uint *dst [[buffer(1)]],
                      device const uint *counts [[buffer(2)]],
                      constant uint4 &cfg [[buffer(3)]],
                      constant uint *ids [[buffer(4)]],
                      device uint *status [[buffer(5)]],
                      uint group [[threadgroup_position_in_grid]],
                      uint i [[thread_index_in_threadgroup]]) {
    const uint c=ids[group],width=cfg.x,height=cfg.y,capacity=width*height;
    const uint start=c*capacity,n=counts[8*c];
    // A bad count cannot be consumed safely by another dispatch.
    if(!n || n>capacity){
        if(!i)status[c]=n?4u:0u;
        return;
    }
    if(cfg.w==0 || n<cfg.z){
        if(!i)status[c]=1u;
        for(uint j=i;j<n;j+=256)dst[start+j]=src[start+j];
        return;
    }
    threadgroup atomic_uint rows[32];
    threadgroup atomic_uint invalid;
    threadgroup uint offsets[32];
    if(i<32)atomic_store_explicit(&rows[i],0u,memory_order_relaxed);
    if(!i)atomic_store_explicit(&invalid,0u,memory_order_relaxed);
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for(uint j=i;j<n;j+=256){
        uint key=src[start+j],x=key&255,y=(key>>8)&255;
        if(x>=width || y>=height)atomic_store_explicit(&invalid,1u,memory_order_relaxed);
        else{
            uint row=cfg.w==2?x:y;
            uint bit=1u<<(cfg.w==2?y:x);
            uint old=atomic_fetch_or_explicit(&rows[row],bit,memory_order_relaxed);
            if(old&bit)atomic_store_explicit(&invalid,1u,memory_order_relaxed);
        }
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    if(i<32)offsets[i]=simd_prefix_exclusive_sum(popcount(atomic_load_explicit(&rows[i],memory_order_relaxed)));
    threadgroup_barrier(mem_flags::mem_threadgroup);
    bool bad=atomic_load_explicit(&invalid,memory_order_relaxed)!=0;
    if(!i)status[c]=bad?3u:2u;
    for(uint j=i;j<n;j+=256){
        uint key=src[start+j];
        if(bad)dst[start+j]=key;
        else{
            uint x=key&255,y=(key>>8)&255;
            uint row=cfg.w==2?x:y,bit=1u<<(cfg.w==2?y:x);
            uint bits=atomic_load_explicit(&rows[row],memory_order_relaxed);
            dst[start+offsets[row]+popcount(bits&(bit-1))]=key;
        }
    }
}
