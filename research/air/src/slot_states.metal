#include <metal_stdlib>
using namespace metal;
// Match the private PR71 host indices exactly. Learn state bytes from the compiler.
kernel void descriptors(texture2d<float> color [[texture(0)]],
                        depth2d<float> depth [[texture(1)]],
                        device float *out [[buffer(0)]],
                        uint i [[thread_position_in_grid]]) {
    constexpr sampler s0(coord::normalized, address::repeat,
                         filter::linear, mip_filter::linear);
    constexpr sampler s1(coord::normalized, address::clamp_to_edge,
                         filter::linear, mip_filter::linear, compare_func::less_equal);
    constexpr sampler s2(coord::normalized, address::clamp_to_edge,
                         filter::nearest, mip_filter::nearest);
    constexpr sampler s3(coord::normalized, address::clamp_to_zero,
                         filter::nearest, mip_filter::nearest);
    float2 uv((float(i)-4.25f)/32.0f,0.5f);
    out[4*i+0]=color.sample(s0,uv,level(0.0f)).x;
    out[4*i+1]=depth.sample_compare(s1,uv,0.5f,level(0.0f));
    out[4*i+2]=color.sample(s2,uv,level(0.0f)).x;
    out[4*i+3]=color.sample(s3,uv,level(0.0f)).x;
}
