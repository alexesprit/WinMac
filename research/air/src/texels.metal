#include <metal_stdlib>
using namespace metal;

// Give all four components all 65536 encodings, in distinct permutations.
kernel void texels(texture_buffer<float, access::read_write> a [[texture(0)]],
                   texture_buffer<half, access::read_write> h [[texture(1)]],
                   texture_buffer<float, access::read_write> z [[texture(2)]],
                   device const half4 *raw [[buffer(0)]],
                   device uint4 *r [[buffer(1)]], uint i [[thread_position_in_grid]]) {
    const uint n = 65536;
    float4 f = a.read(i);
    half4 t = h.read(i), b = raw[i];
    uint4 mask = uint4(0x7f800000);
    uint4 w = as_type<uint4>(f);
    float4 clip = clamp(f, float4(-65504.0f), float4(65504.0f));
    float4 g = as_type<float4>(select(as_type<uint4>(clip) & 0xffffe000u, w, (w & mask) == mask));
    r[i] = w;
    r[n+i] = as_type<uint4>(float4(t));
    r[2*n+i] = as_type<uint4>(float4(b));
    r[3*n+i] = uint4(as_type<ushort4>(half4(g)));
    r[4*n+i] = uint4(as_type<ushort4>(half4(f)));
    r[5*n+i] = uint4(as_type<ushort4>(t));
    r[6*n+i] = uint4(as_type<ushort4>(b));
    z.write(f, i);
}
