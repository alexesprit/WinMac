// Measure the cost of avoiding off-diagonal zero * infinity.
// Keep ordinary and matrix products in the same layout and ABI.
#include "matrix_vector_diag.metal"
namespace vecStudy {
template<int h>
inline bool unsafePanel(View v,uint begin,uint lane){
    bool special=lane<16&&begin+lane<v.k&&!isfinite(v.a[begin+lane]);
    for(uint ix=lane*4;ix<256;ix+=128){
        uint row=h==1?ix%16:ix/16;
        uint col=h==1?ix/16:ix%16;
        if(begin+row<v.k){
            uint off=h==1?col*v.stride+begin+row:(begin+row)*v.n+col;
            special|=any(!isfinite(*((device const half4*)(v.b+off))));
        }
    }
    return simd_any(special);
}
template<int h,bool mppPath,bool source>
inline void fenced(View v,uint sg,uint lane,threadgroup float *out){
    constexpr uint limit=h==1&&!source?128:256;
    for(uint k=sg*16;k<limit;k+=128){
        if(unsafePanel<h>(v,k,lane)){
            uint col=(lane&7)*2;
            for(uint i=lane>>3;i<16;i+=4){
                uint pos=k+i;
                float x=pos<v.k?float(v.a[pos]):0;
                *((threadgroup float2*)(out+pos*16+col))=x*float2(rhs<h>(v,pos,col));
            }
        }else if constexpr(!mppPath)sgdiag<h>(v,lane,k,out);
        else mpdiag<h>(v,lane,k,out);
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    uint col=sg*2;
    uint y=h==1&&source?lane*2:lane;
    half2 a=gather(out,y,col),b=0;
    if constexpr(h!=1||source)b=gather(out,h==1?y+1:y+32,col);
    half2 s=combine<h,source>(a,b);
    if(lane==0)store(v,col,s);
}

// Four columns per subgroup. For the typed control, one store writes a
// complete RGBA view element. No view-renaming or read-modify-write.
using Tex=texture_buffer<float,access::read_write>;
struct TypedSlot {device half *base; Tex view; ulong meta;};
static_assert(sizeof(TypedSlot)==24);
inline half4 decode(float4 v,uint flags){
    return flags&0x80000000u?as_type<half4>(ushort4(as_type<uint4>(v))):half4(v);
}
inline float4 encode(half4 v,uint flags){
    if(!(flags&0x80000000u))return float4(v);
    return flags&0x40000000u?as_type<float4>(int4(as_type<short4>(v))):as_type<float4>(uint4(as_type<ushort4>(v)));
}
template<bool typed,bool scalar,typename T>
inline half4 read4(constant T &t,uint flag,uint start){
    if constexpr(!typed)return *((device const half4*)(t.base+start));
    else if constexpr(!scalar)return decode(t.view.read(start>>2),flag);
    else{
        half4 d;
        for(uint i=0;i<4;i++)d[i]=decode(t.view.read(start+i),flag).x;
        return d;
    }
}
template<bool typed,bool scalar,typename T>
inline void write4(constant T &t,uint flag,uint start,half4 d){
    if constexpr(!typed)*((device half4*)(t.base+start))=d;
    else if constexpr(!scalar)t.view.write(encode(d,flag),start>>2);
    else for(uint i=0;i<4;i++)t.view.write(encode(half4(d[i],0,0,0),flag),start+i);
}
template<int h,bool typed,typename T>
inline half4 quarter(constant T *heap,constant Root &r,Params p,uint y,uint j){
    uint k=p.s*256+y*4;
    if(k>=p.K)return 0;
    uint a=(r.w[4]>>5)+(h==0?2:1),b=(r.w[4]>>5)+(h==2?2:0);
    float4 l=float4(read4<typed,false>(heap[a],typed?r.flags[a]:0,p.a*8+k));
    float4 acc[4];
    for(uint i=0;i<4;i++){
        uint stride=h==1?p.K:p.N;
        uint off=p.b*8+(h==1?(j+i)*stride+k:(k+i)*stride+j);
        float4 z=float4(read4<typed,h==2>(heap[b],typed?r.flags[b]:0,off));
        if constexpr(h==1)for(uint t=0;t<4;t++)acc[t][i]=l[t]*z[t];
        else acc[i]=l[i]*z;
    }
    half4 u=half4(acc[0]+float4(half4(acc[1]))),v=half4(acc[2]+float4(half4(acc[3])));
    return half4(float4(u)+float4(v));
}
template<int h,bool typed,typename T>
inline void quad(constant T *heap,constant Root &r,uint group,uint sg,uint lane){
    if(sg>=4)return;
    uint base=r.w[4]>>5,c=base+(h==0?1:h==1?2:0);
    Params p=*((device const Params*)heap[base+3].base);
    uint j=group*16+sg*4;
    half4 a=quarter<h,typed>(heap,r,p,lane,j);
    half4 b=0;
    if constexpr(h!=1)b=quarter<h,typed>(heap,r,p,lane+32,j);
    half4 total=half4(combine<h,false>(a.xy,b.xy),combine<h,false>(a.zw,b.zw));
    if(!lane){
        uint f=typed?r.flags[c]:0,off=p.c*8+j;
        half4 prior=p.s?read4<typed,h==1>(heap[c],f,off):half4(0);
        write4<typed,h==1>(heap[c],f,off,half4(float4(total)+float4(prior)));
    }
}
}
#define VGUARD(NAME,H,MP,REF) kernel void NAME##H(VARGS){ \
    threadgroup float scratch[(H==1&&!REF?128:256)*16]; \
    fenced<H,MP,REF>(inputs<H>(heap,r,g),sg,lane,scratch); }
#define ALL_GUARD(H) \
    VGUARD(sgsafe,H,false,false) VGUARD(mpsafe,H,true,false) \
    VGUARD(sgoriginal,H,false,true) VGUARD(mporiginal,H,true,true) \
    kernel void mxquad##H(VARGS){vecStudy::quad<H,false>(heap,r,g,sg,lane);} \
    kernel void mxtex##H(constant TypedSlot *heap [[buffer(0)]],constant Root &r [[buffer(2)]], \
        uint g [[threadgroup_position_in_grid]],uint sg [[simdgroup_index_in_threadgroup]],uint lane [[thread_index_in_simdgroup]]){ \
        vecStudy::quad<H,true>(heap,r,g,sg,lane); }
ALL_GUARD(0)
ALL_GUARD(1)
ALL_GUARD(2)
