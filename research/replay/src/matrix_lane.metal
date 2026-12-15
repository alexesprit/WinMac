#include <metal_stdlib>
#include <metal_simdgroup_matrix>
using namespace metal;
// Each element stores its thread and component, with no assumed lane mapping.
kernel void ownership(device float *out [[buffer(0)]], uint lane [[thread_index_in_simdgroup]]) {
    simdgroup_float8x8 a;
    simdgroup_half8x8 b;
    for(uint i=0;i<2;i++){
        a.thread_elements()[i]=float(2*lane+i);
        b.thread_elements()[i]=half(2*lane+i);
    }
    simdgroup_store(a,out,8);
    simdgroup_store(b,(device half *)(out+64),8);
    // The identity tests both source and destination ownership and mixed element types.
    simdgroup_float8x8 l,r;
    simdgroup_half8x8 eye(half(1));
    simdgroup_multiply(l,b,eye);
    simdgroup_multiply(r,eye,b);
    simdgroup_store(l,out+96,8);
    simdgroup_store(r,out+160,8);
}
