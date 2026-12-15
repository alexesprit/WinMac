#include <metal_stdlib>
using namespace metal;
struct Descriptor { device float4 *p; ulong unused; ulong bytes; };
struct Root { constant uint *constants; ulong unused; ulong bytes; };
kernel void reference(constant Descriptor *table [[buffer(0)]],
                      constant Root &root [[buffer(2)]], uint i [[thread_position_in_grid]]) {
    uint base=root.constants[4]>>5;
    float4 x=table[base].p[i];
#if PRECISE
    table[base+1].p[i]=precise::exp2(x);
#else
    table[base+1].p[i]=fast::exp2(x);
#endif
}
