#include <metal_stdlib>
using namespace metal;
kernel void test(device const float *x [[buffer(0)]], device uint *out [[buffer(1)]],
                 uint i [[thread_position_in_grid]], ushort lane [[thread_index_in_simdgroup]]) {
    float a=x[3*i],b=x[3*i+1],c=x[3*i+2];
    uint u=uint(a),v=uint(b);
    half h=half(a),j=half(b),k=half(c);
    threadgroup uint tmp[64];
    // BODY
}
