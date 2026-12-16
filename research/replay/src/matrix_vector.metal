// Offline vector-only experiments. Dense, disjoint half buffers, M=1 and
// full 16-column groups. N is independent of the physical stride for b22a.
#include <metal_stdlib>
#include <metal_simdgroup_matrix>
#include <metal_tensor>
#include <MetalPerformancePrimitives/MetalPerformancePrimitives.h>
using namespace metal;
using namespace mpp::tensor_ops;
namespace vecStudy {
struct Params { uint c,a,b,pad,M,K,N,s; };
struct Slot { device half *base; ulong id,meta; };
struct Root { uint w[8]; device uint *flags; };
static_assert(sizeof(Slot)==24 && sizeof(Root)==40 && sizeof(Params)==32);
struct View{
    device half *a,*b,*c;
    uint n,stride,k,segment;
};
template<int h>
inline View inputs(constant Slot *heap,constant Root &r,uint group){
    constant Slot *e=heap+(r.w[4]>>5);
    Params p=*(device const Params *)e[3].base;
    uint col=group*16, base=p.s*256;
    return {e[h==0?2:1].base+p.a*8+base,
            e[h==2?2:0].base+p.b*8+(h==1?col*p.K+base:base*p.N+col),
            e[h==0?1:h==1?2:0].base+p.c*8+col,p.N,p.K,min(p.K-base,256u),p.s};
}
inline half2 hpair(float2 u,float2 v){return half2(u+float2(half2(v)));}
inline half2 hfold(half2 u,half2 v){return half2(float2(u)+float2(v));}
inline half2 dot4(float2 x0,float2 x1,float2 x2,float2 x3){
    return hfold(hpair(x0,x1),hpair(x2,x3));
}
template<int h>
inline half2 rhs(View v,uint k,uint j){
    if(k>=v.k)return 0;
    if constexpr(h==1)return half2(v.b[j*v.stride+k],v.b[(j+1)*v.stride+k]);
    else return *((device const half2*)(v.b+k*v.n+j));
}
template<int h>
inline half2 part(View v,uint y,uint col){
    uint k=y*4;if(k>=v.k)return 0;
    float4 a=float4(*((device const half4*)(v.a+k)));
    if constexpr(h==1){
        float4 x=float4(*((device const half4*)(v.b+col*v.stride+k)));
        float4 z=float4(*((device const half4*)(v.b+(col+1)*v.stride+k)));
        return dot4(a.x*float2(x.x,z.x),a.y*float2(x.y,z.y),a.z*float2(x.z,z.z),a.w*float2(x.w,z.w));
    }else{
        return dot4(a.x*float2(rhs<h>(v,k,col)),a.y*float2(rhs<h>(v,k+1,col)),
                    a.z*float2(rhs<h>(v,k+2,col)),a.w*float2(rhs<h>(v,k+3,col)));
    }
}
inline half legacy(float f){
    if(!isfinite(f))return half(f);
    return half(as_type<float>(as_type<uint>(clamp(f,-65504.0f,65504.0f))&0xffffe000u));
}
inline void store(View v,uint col,half2 d){
    auto p=(device half2*)(v.c+col);
    *p=hfold(d,v.segment?*p:half2(0));
}
// The b22a source and the converted host path have different arithmetic.
template<int h,bool source>
inline half2 combine(half2 u,half2 v){
    if constexpr(h==1 && !source){
        float2 w=simd_sum(float2(u));
        return half2(legacy(w.x),legacy(w.y));
    }else{
        half2 s=hfold(u,v);
        #pragma clang loop unroll(full)
        for(uint x=0;x<5;x++)s=hfold(s,simd_shuffle_xor(s,ushort(h==1?(1u<<x):(16u>>x))));
        return s;
    }
}
template<int h,bool source>
inline void direct(View v,uint sg,uint lane){
    uint j=2*sg;
    uint y=(h==1&&source)?lane*2:lane;
    half2 d=part<h>(v,y,j),e=0;
    if constexpr(h!=1 || source)e=part<h>(v,h==1?y+1:y+32,j);
    half2 s=combine<h,source>(d,e);
    if(lane==0)store(v,j,s);
}
// A single row of an ordinary GEMM. Partition K into eight pieces to use all
// eight subgroups, or let one subgroup run the whole reduction without staging.
template<int h,bool split>
inline void sgfull(View v,uint sg,uint lane,threadgroup float *tmp){
    if(!split&&sg)return;
    uint x=2*(lane&1)+((lane>>1)&4),y=((lane>>1)&3)+((lane>>2)&4);
    uint begin=split?32*sg:0, end=min(v.k,split?begin+32:256u);
    for(uint j=0;j<16;j+=8){
        auto sum=make_filled_simdgroup_matrix<float,8,8>(0.0f);
        for(uint k=begin;k<end;k+=8){
            simdgroup_half8x8 a,b;
            for(uint t=0;t<2;t++){
                a.thread_elements()[t]=!y&&k+x+t<v.k?v.a[k+x+t]:half(0);
                b.thread_elements()[t]=k+y<v.k?v.b[h==1?(j+x+t)*v.stride+k+y:(k+y)*v.n+j+x+t]:half(0);
            }
            simdgroup_multiply_accumulate(sum,a,b,sum);
        }
        if(y==0){
            float2 d=float2(sum.thread_elements()[0],sum.thread_elements()[1]);
            if constexpr(split)*((threadgroup float2*)(tmp+sg*16+j+x))=d;
            else store(v,j+x,half2(d));
        }
    }
}
template<int h,bool split>
inline void mpfull(View v,uint sg,uint lane,threadgroup float *tmp){
    if(!split&&sg)return;
    uint begin=split?32*sg:0;
    uint n=begin<v.k?min(v.k-begin,split?32u:256u):0;
    if(n==0){if(lane<16)tmp[sg*16+lane]=0;return;}
    using T=tensor<device half,dextents<int,2>,tensor_inline>;
    constexpr auto desc=matmul2d_descriptor(8,16,int(dynamic_extent),false,h==1,false,
                                            matmul2d_descriptor::mode::multiply);
    T a(v.a+begin,dextents<int,2>(int(n),1));
    T b(v.b+begin*(h==1?1:v.n),dextents<int,2>(h==1?int(n):16,h==1?16:int(n)),
        array<int,2>{1,int(h==1?v.stride:v.n)});
    matmul2d<desc,execution_simdgroup> op;
    auto d=op.template get_destination_cooperative_tensor<T,T,float>();
    op.run(a,b,d);
    #pragma clang loop unroll(full)
    for(uint u=0;u<d.get_capacity();u++)if(d.is_valid_element(u)){
        auto loc=d.get_multidimensional_index(u);
        if(loc[1]!=0||loc[0]>=16)continue;
        uint j=loc[0];
        if constexpr(split)tmp[sg*16+j]=d[u];
        else v.c[j]=half(float(half(d[u]))+(v.segment?float(v.c[j]):0));
    }
}
inline void sumtiles(View v,uint sg,uint lane,threadgroup float *tmp){
    threadgroup_barrier(mem_flags::mem_threadgroup);
    if(sg==0&&lane<8){
        float2 d=0;
        for(uint i=0;i<8;i++)d+=*((threadgroup float2*)(tmp+i*16+lane*2));
        store(v,lane*2,half2(d));
    }
}
}
using namespace vecStudy;
#define VARGS constant Slot *heap [[buffer(0)]],constant Root &r [[buffer(2)]], \
  uint g [[threadgroup_position_in_grid]],uint sg [[simdgroup_index_in_threadgroup]],uint lane [[thread_index_in_simdgroup]]
#define DEFINE_VECTOR(H) \
kernel void mxwave##H(VARGS){direct<H,false>(inputs<H>(heap,r,g),sg,lane);} \
kernel void mxsource##H(VARGS){direct<H,true>(inputs<H>(heap,r,g),sg,lane);} \
kernel void sgone##H(VARGS){threadgroup float tmp[1];sgfull<H,false>(inputs<H>(heap,r,g),sg,lane,tmp);} \
kernel void mpone##H(VARGS){threadgroup float tmp[1];mpfull<H,false>(inputs<H>(heap,r,g),sg,lane,tmp);} \
kernel void sgfull##H(VARGS){threadgroup float tmp[128];View v=inputs<H>(heap,r,g);sgfull<H,true>(v,sg,lane,tmp);sumtiles(v,sg,lane,tmp);} \
kernel void mpfull##H(VARGS){threadgroup float tmp[128];View v=inputs<H>(heap,r,g);mpfull<H,true>(v,sg,lane,tmp);sumtiles(v,sg,lane,tmp);}
DEFINE_VECTOR(0)
DEFINE_VECTOR(1)
DEFINE_VECTOR(2)
