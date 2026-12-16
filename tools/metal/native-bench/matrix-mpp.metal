#include <MetalPerformancePrimitives/MetalPerformancePrimitives.h>
#include <metal_stdlib>
#include <metal_tensor>
using namespace metal;
using namespace mpp::tensor_ops;

kernel void matrix_mpp(device half *input [[buffer(0)]],
                       device float *output [[buffer(1)]],
                       uint group [[threadgroup_position_in_grid]]) {
    using Input = tensor<device half,dextents<int,2>,tensor_inline>;
    using Output = tensor<device float,dextents<int,2>,tensor_inline>;
    device half *base = input + group*512;
    Input a(base, dextents<int,2>(16,16));
    Input b(base + 256, dextents<int,2>(16,16));
    Output c(output + group*256, dextents<int,2>(16,16));
    constexpr auto desc = matmul2d_descriptor(16,16,16,false,false,false,
        matmul2d_descriptor::mode::multiply);
    matmul2d<desc,execution_simdgroup> op;
    op.run(a,b,c);
}
