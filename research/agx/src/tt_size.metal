#include <metal_stdlib>
using namespace metal;

kernel void test(device const float *x [[buffer(0)]], device uint *result [[buffer(1)]],
                 uint i [[thread_position_in_grid]], uint local [[thread_position_in_threadgroup]],
                 uint group [[threadgroup_position_in_grid]], uint width [[threads_per_threadgroup]]) {
    uint a=uint(x[3*i]);
    result[8*i] = width;
    result[8*i+1] = width==64 ? (a * 19) : a ^ (width * 231);
    result[8*i+2] = group*width + local;
    result[8*i+3] = local;
}
