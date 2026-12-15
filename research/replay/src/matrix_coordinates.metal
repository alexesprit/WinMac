// Exercise coordinate helpers without any multiply or memory view conversion.
#include <MetalPerformancePrimitives/MetalPerformancePrimitives.h>
#include <metal_stdlib>
using namespace metal;
using namespace mpp::tensor_ops;
template<typename U>
inline void record(thread U &u,device int *buf,uint lane){
    device int *p=buf+lane*65;
    p[0]=int(u.get_capacity());
    for(uint t=0;t<min(uint(u.get_capacity()),32u);t++){
        int2 xy(-1);
        if(u.is_valid_element(t)){
            auto coord=u.get_multidimensional_index(t);
            xy=int2(coord[0],coord[1]);
        }
        p[1+2*t]=xy.x;p[2+2*t]=xy.y;
    }
}
template<typename T>
inline void inspect(device int *p,uint lane){
    constexpr auto desc=matmul2d_descriptor(16,16,32,false,false,false,
        matmul2d_descriptor::mode::multiply_accumulate);
    matmul2d<desc,execution_simdgroup> op;
    auto a=op.template get_left_input_cooperative_tensor<half,half,T>();
    auto b=op.template get_right_input_cooperative_tensor<half,half,T>();
    auto d=op.template get_destination_cooperative_tensor<decltype(a),decltype(b),T>();
    record(a,p,lane);
    record(b,p+32*65,lane);
    record(d,p+2*32*65,lane);
}
kernel void ownership(device int *out [[buffer(0)]],uint lane [[thread_index_in_simdgroup]]){
    inspect<float>(out,lane);
    inspect<half>(out+3*32*65,lane);
}
