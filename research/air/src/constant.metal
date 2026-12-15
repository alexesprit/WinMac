#include <metal_stdlib>
using namespace metal;
constant uint layoutBits [[function_constant(42)]];
kernel void specialized(device uint *dst [[buffer(0)]], uint id [[thread_position_in_grid]]) {
    bool useHigh = is_function_constant_defined(layoutBits) ? bool(layoutBits & 1) : bool(id & 1);
    dst[id] = useHigh ? id*7+3 : id^0x53;
}
