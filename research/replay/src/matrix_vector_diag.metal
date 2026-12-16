// Recover every product by diagonal scaling. No external repacking.
// Each 16x16 output tile holds 256 FP32 scalar products. The four-way
// rounding and wave combine then use the original tree on 16,384 B scratch.
#include "matrix_vector.metal"
namespace vecStudy {
template<int h>
inline half bv(View v,uint k,uint j){
    return k<v.k?v.b[h==1?j*v.stride+k:k*v.n+j]:half(0);
}
template<int h>
inline void sgdiag(View v,uint lane,uint k,threadgroup float *out){
    uint x=2*(lane&1)+((lane>>1)&4),y=((lane>>1)&3)+((lane>>2)&4);
    for(uint u=0;u<16;u+=8){
        uint pos=k+u+y;
        simdgroup_half8x8 a,b;
        for(uint t=0;t<2;t++)a.thread_elements()[t]=x+t==y&&pos<v.k?v.a[pos]:half(0);
        for(uint col=0;col<16;col+=8){
            uint j=col+x;
            for(uint t=0;t<2;t++)b.thread_elements()[t]=bv<h>(v,pos,j+t);
            simdgroup_float8x8 d;
            simdgroup_multiply(d,a,b);
            for(uint t=0;t<2;t++)out[16*pos+j+t]=d.thread_elements()[t];
        }
    }
}
template<int h>
inline void mpdiag(View v,uint lane,uint k,threadgroup float *out){
    if(k>=v.k){
        for(uint i=lane;i<256;i+=32)out[16*k+i]=0;
        return;
    }
    constexpr auto desc=matmul2d_descriptor(16,16,16,false,h==1,false,matmul2d_descriptor::mode::multiply);
    matmul2d<desc,execution_simdgroup> op;
    auto a=op.template get_left_input_cooperative_tensor<half,half,float>();
    using T=tensor<device half,dextents<int,2>,tensor_inline>;
    int n=int(min(16u,v.k-k));
    T b(v.b+k*(h==1?1:v.n),dextents<int,2>(h==1?n:16,h==1?16:n),array<int,2>{1,int(h==1?v.stride:v.n)});
    auto d=op.template get_destination_cooperative_tensor<decltype(a),decltype(b),float>();
    #pragma clang loop unroll(full)
    for(uint t=0;t<a.get_capacity();t++)if(a.is_valid_element(t)){
        auto xy=a.get_multidimensional_index(t);
        uint row=k+xy[1];
        a[t]=xy[0]==xy[1]&&row<v.k?v.a[row]:half(0);
    }
    op.run(a,b,d);
    #pragma clang loop unroll(full)
    for(uint t=0;t<d.get_capacity();t++)if(d.is_valid_element(t)){
        auto xy=d.get_multidimensional_index(t);
        out[16*(k+xy[1])+xy[0]]=d[t];
    }
}
inline half2 gather(threadgroup float *out,uint y,uint col){
    threadgroup float2 *v=(threadgroup float2*)(out+y*64+col);
    return dot4(v[0],v[8],v[16],v[24]);
}
template<int h,int mode,bool source>
inline void diagonal(View v,uint sg,uint lane,threadgroup float *out){
    constexpr uint limit=h==1&&!source?128:256;
    for(uint k=sg*16;k<limit;k+=128){
        if constexpr(mode==0){
            uint col=(lane&7)*2;
            for(uint i=lane>>3;i<16;i+=4){
                uint pos=k+i;
                float x=pos<v.k?float(v.a[pos]):0;
                *((threadgroup float2*)(out+pos*16+col))=x*float2(rhs<h>(v,pos,col));
            }
        }else if constexpr(mode==1)sgdiag<h>(v,lane,k,out);
        else mpdiag<h>(v,lane,k,out);
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    uint col=2*sg;
    uint y=h==1&&source?lane*2:lane;
    half2 a=gather(out,y,col),b=0;
    if constexpr(h!=1||source)b=gather(out,h==1?y+1:y+32,col);
    half2 s=combine<h,source>(a,b);
    if(!lane)store(v,col,s);
}
}
#define DIAG(NAME,H,MODE,REF) kernel void NAME##H(VARGS){ \
    threadgroup float scratch[(H==1&&!REF?128:256)*16]; \
    diagonal<H,MODE,REF>(inputs<H>(heap,r,g),sg,lane,scratch); }
#define ALL_DIAG(H) \
    DIAG(mxpaid,H,0,false) DIAG(sgdiag,H,1,false) DIAG(mpdiag,H,2,false) \
    DIAG(sgtree,H,1,true) DIAG(mptree,H,2,true)
ALL_DIAG(0)
ALL_DIAG(1)
ALL_DIAG(2)
