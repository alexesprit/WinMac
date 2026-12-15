#include <metal_stdlib>
using namespace metal;
kernel void test(device const float *x [[buffer(0)]], device uint *result [[buffer(1)]],
                 uint i [[thread_index_in_threadgroup]], uint2 local [[thread_position_in_threadgroup]],
                 uint2 width [[threads_per_threadgroup]]) {
    uint a=uint(x[3*i]);
    result[8*i]=width.x;
    result[8*i+1]=width.y==1 ? (a*19) : a ^ (width.x*231);
    result[8*i+2]=local.y*width.x+local.x;
    result[8*i+3]=local.x;
}
