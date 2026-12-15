#include <metal_stdlib>
using namespace metal;
kernel void test(device const float *x [[buffer(0)]], device uint *out [[buffer(1)]],
                 uint i [[thread_position_in_grid]]) {
    if ((VARIANT & 2) && ((i & 3u)==0)) return;
    float key=x[3*i];
    bool a = key < 17;
    bool b = key > 32;
    bool c = key == 41;
#if VARIANT & 1
    bool p=simd_any(a), q=simd_all(b), r=simd_any(c);
#else
    bool p=uint(ulong(simd_ballot(a)))!=0, q=uint(ulong(simd_ballot(!b)))==0, r=uint(ulong(simd_ballot(c)))!=0;
#endif
    out[i]=p | (uint(q)<<1) | (uint(r)<<2);
}
