#include <metal_stdlib>
using namespace metal;
struct Entry { device uint *base; ulong view; ulong length; };
[[max_total_threads_per_threadgroup(64)]] kernel void convert(uint i [[thread_position_in_grid]], constant Entry *heap [[buffer(0)]]) {
    for(uint k=0;k<4;k++) heap[1].base[i*4+k]=as_type<uint>(float(heap[0].base[i*4+k]));
}
