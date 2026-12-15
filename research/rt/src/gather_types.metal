#include <metal_stdlib>
using namespace metal;
kernel void gather_types(texture3d<half> h [[texture(0)]],
                         texture3d<float,access::read> f [[texture(1)]],
                         sampler s [[sampler(0)]],
                         device const float4 *in [[buffer(0)]],
                         device float4 *out [[buffer(1)]],
                         uint tid [[thread_position_in_grid]]) {
    float3 coord=in[tid].xyz;
    out[2*tid]=float4(h.sample(s,coord,level(0.0f)));
    out[2*tid+1]=f.read(uint3(clamp(coord*32.f,0.f,31.f)));
}
