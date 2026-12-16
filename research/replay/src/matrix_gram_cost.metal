// BC7 contraction cost control. Arithmetic boundary only, same 8x8 threads.
// Two subgroups. One set of four channel vectors arrives per thread.
#include "matrix_fp32.metal"
#define GARGS device const float4 *in [[buffer(0)]],device float *out [[buffer(1)]], \
    uint group [[threadgroup_position_in_grid]],uint sg [[simdgroup_index_in_threadgroup]], \
    uint lane [[thread_index_in_simdgroup]]
inline uint tri(uint i,uint j){return i*(i+1)/2+j;}
inline void directGram(thread float4 *x,device float *out,uint id){
    for(uint i=0;i<4;i++)for(uint j=0;j<=i;j++){
        float d=firstProduct(x[0][i],x[0][j]);
        for(uint k=1;k<16;k++)d=fma(x[k][i],x[k][j],d);
        out[tri(i,j)*64+id]=d;
    }
}
template<int mode>
inline void gram(device const float4 *in,device float *out,threadgroup float *shared,
                 threadgroup float *dst,uint group,uint sg,uint lane){
    uint id=sg*32+lane;
    in+=group*16*64;out+=group*10*64;
    float4 x[16];
    #pragma clang loop unroll(full)
    for(uint k=0;k<16;k++)x[k]=in[k*64+id];
    if constexpr(mode==0){directGram(x,out,id);return;}
    // First multiply has a separate rule for either zero exponent.
    bool skip=any((as_type<uint4>(x[0])&0x7f800000u)==0u);
    for(uint k=0;k<16;k++)skip|=any(!isfinite(x[k]));
    if(simd_any(skip)){directGram(x,out,id);return;}
    shared+=sg*32*64;dst+=sg*32*10;
    for(uint k=0;k<16;k++)for(uint i=0;i<4;i++)
        shared[64*lane+16*i+k]=x[k][i];
    simdgroup_barrier(mem_flags::mem_threadgroup);
    if constexpr(mode==1){
        // Pay for exchange without using matrix instructions. Avoid same-lane forwarding.
        for(uint i=0;i<4;i++)for(uint j=0;j<=i;j++){
            threadgroup float *p=shared+64*(lane^1);
            float d=p[i*16]*p[j*16];
            for(uint k=1;k<16;k++)d=fma(p[i*16+k],p[j*16+k],d);
            dst[tri(i,j)*32+(lane^1)]=d;
        }
    }else if constexpr(mode==2){
        for(uint p=0;p<32;p+=2){
            auto d=make_filled_simdgroup_matrix<float,8,8>(0.0f);
            for(uint k=0;k<16;k+=8){
                simdgroup_float8x8 a,b;
                simdgroup_load(a,shared+64*p+k,16);
                simdgroup_load(b,shared+64*p+k,16,ulong2(0),true);
                simdgroup_multiply_accumulate(d,a,b,d);
            }
            uint x0=2*(lane&1)+((lane>>1)&4),y=((lane>>1)&3)+((lane>>2)&4);
            for(uint t=0;t<2;t++)if((x0+t)/4==y/4 && x0+t<=y)
                dst[tri(y%4,(x0+t)%4)*32+p+y/4]=d.thread_elements()[t];
        }
    }else{
        using V=tensor<threadgroup float,dextents<int,2>,tensor_inline>;
        constexpr auto desc=matmul2d_descriptor(16,16,16,false,true,false,
            matmul2d_descriptor::mode::multiply);
        matmul2d<desc,execution_simdgroup> op;
        for(uint p=0;p<32;p+=4){
            V l(shared+64*p,dextents<int,2>(16,16)),r(shared+64*p,dextents<int,2>(16,16));
            auto d=op.get_destination_cooperative_tensor<V,V,float>();
            op.run(l,r,d);
            #pragma clang loop unroll(full)
            for(uint t=0;t<d.get_capacity();t++)if(d.is_valid_element(t)){
                auto coord=d.get_multidimensional_index(t);
                uint j=coord[0],i=coord[1];
                if(j/4==i/4 && j<=i)dst[tri(i%4,j%4)*32+p+i/4]=d[t];
            }
        }
    }
    simdgroup_barrier(mem_flags::mem_threadgroup);
    for(uint j=0;j<10;j++)out[j*64+id]=dst[j*32+lane];
}
#define K(NAME,MODE) kernel void NAME(GARGS){ \
    threadgroup float left[64*64],right[64*10]; \
    gram<MODE>(in,out,left,right,group,sg,lane); }
K(mxprivate,0)
K(mxexchange,1)
K(sggram,2)
K(mpgram,3)
