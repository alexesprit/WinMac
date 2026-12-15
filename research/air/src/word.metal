#include <metal_stdlib>
using namespace metal;

// Both reads use separate buffers initialized with the same words. The raw address is always valid.
kernel void word(texture_buffer<uint, access::read> view [[texture(0)]],
                 device const uint *words [[buffer(0)]],
                 device const uint *indices [[buffer(1)]],
                 device uint4 *results [[buffer(2)]],
                 constant uint &width [[buffer(3)]],
                 uint tid [[thread_position_in_grid]]) {
    uint idx = indices[tid];
    uint4 fetched = view.read(idx);
    bool ok = idx < width;
    uint word = words[ok ? idx : 0];
    results[2*tid] = fetched;
    results[2*tid+1] = uint4(idx, ok, ok ? word : 0u, width);
}
