#include <metal_stdlib>
using namespace metal;
// One group. Keys encode distinct (x,y) tiles as x + (y << 8), both <32.
// Only the first n words are active. Don't modify the original list.
kernel void order_tiles(device const uint *src [[buffer(0)]],
                        device uint *dst [[buffer(1)]],
                        constant uint& n [[buffer(2)]],
                        uint i [[thread_index_in_threadgroup]]) {
#if METHOD == 0
    threadgroup atomic_uint rows[32];
    threadgroup uint offsets[32];
    if(i<32)atomic_store_explicit(&rows[i],0u,memory_order_relaxed);
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for(uint j=i;j<n;j+=256){
        uint key=src[j],bit=1u<<(key&31),y=(key>>8)&31;
        atomic_fetch_or_explicit(&rows[y],bit,memory_order_relaxed);
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    if(i<32){
        uint bits=atomic_load_explicit(&rows[i],memory_order_relaxed);
        offsets[i]=simd_prefix_exclusive_sum(popcount(bits));
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for(uint j=i;j<n;j+=256){
        uint key=src[j],bit=1u<<(key&31),y=(key>>8)&31;
        uint bits=atomic_load_explicit(&rows[y],memory_order_relaxed);
        dst[offsets[y]+popcount(bits&(bit-1))]=key;
    }
#elif METHOD == 1
    threadgroup uint data[1024];
    for(uint j=i;j<1024;j+=256)data[j]=j<n?src[j]:~0u;
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for(uint k=2;k<=1024;k*=2){
        for(uint d=k/2;d;d/=2){
            for(uint j=i;j<512;j+=256){
                uint a=j+(j&~(d-1)),b=a+d;
                uint x=data[a],y=data[b];
                data[a]=(a&k)?max(x,y):min(x,y);
                data[b]=(a&k)?min(x,y):max(x,y);
            }
            threadgroup_barrier(mem_flags::mem_threadgroup);
        }
    }
    for(uint j=i;j<n;j+=256)dst[j]=data[j];
#elif METHOD == 2
    for(uint j=i;j<n;j+=256)dst[j]=src[j];
#else
#error unknown method
#endif
}
