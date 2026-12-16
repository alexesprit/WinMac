// Ordered Gram arithmetic witness only. No claim of a complete compression replay.
#include <MetalPerformancePrimitives/MetalPerformancePrimitives.h>
#include <metal_stdlib>
#include <metal_simdgroup_matrix>
#include <metal_tensor>
using namespace metal;
using namespace mpp::tensor_ops;
inline float firstProduct(float a,float b){
    return ((as_type<uint>(a)&0x7f800000u)==0||(as_type<uint>(b)&0x7f800000u)==0)?0.0f:a*b;
}
kernel void ownership(device float *buf [[buffer(0)]],uint lane [[thread_index_in_simdgroup]],
                      uint group [[threadgroup_position_in_grid]]){
    // Each 16x16 input contains four independent four-row panels.
    device float *x=buf+group*5*256;
    for(uint z=lane;z<256;z+=32){
        uint i=z/16,j=z%16;
        float a=firstProduct(x[16*i],x[16*j]),b=a;
        for(uint k=1;k<16;k++){
            a=fma(x[16*i+k],x[16*j+k],a);
            volatile float product=x[16*i+k]*x[16*j+k];b=product+b;
        }
        x[256+z]=a;x[512+z]=b;
    }
    for(uint i=0;i<16;i+=8){
        auto d=make_filled_simdgroup_matrix<float,8,8>(0.0f);
        for(uint k=0;k<16;k+=8){
            simdgroup_float8x8 a,b;
            simdgroup_load(a,x+i*16+k,16);
            simdgroup_load(b,x+i*16+k,16,ulong2(0),true);
            simdgroup_multiply_accumulate(d,a,b,d);
        }
        simdgroup_store(d,x+768+i*16+i,16);
    }
    using V=tensor<device float,dextents<int,2>,tensor_inline>;
    V l(x,dextents<int,2>(16,16)),r(x,dextents<int,2>(16,16));
    V out(x+1024,dextents<int,2>(16,16));
    constexpr auto desc=matmul2d_descriptor(16,16,16,false,true,false,
        matmul2d_descriptor::mode::multiply);
    matmul2d<desc,execution_simdgroup> op;
    op.run(l,r,out);
}
