// Preserve the sign when old C is negative zero. Only a half sum of -0 and
// -0 can reach a negative zero here. The product path can lose a negative
// zero through the padded entries. Recompute just the affected SIMD pair.
#include "matrix_vector_guard.metal"
namespace vecStudy {
template<int h,bool useMPP>
inline void preserve(View v,uint sg,uint lane,threadgroup float *out){
    constexpr uint limit=h==1?128:256;
    for(uint k=sg*16;k<limit;k+=128){
        if(unsafePanel<h>(v,k,lane)){
            uint col=(lane&7)*2;
            for(uint i=lane>>3;i<16;i+=4){
                uint pos=k+i;
                float x=pos<v.k?float(v.a[pos]):0;
                *((threadgroup float2*)(out+pos*16+col))=x*float2(rhs<h>(v,pos,col));
            }
        }else if constexpr(useMPP)mpdiag<h>(v,lane,k,out);
        else sgdiag<h>(v,lane,k,out);
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    uint col=sg*2;
    half2 a=gather(out,lane,col),b=0;
    if constexpr(h!=1)b=gather(out,lane+32,col);
    half2 s=combine<h,false>(a,b);
    if(v.segment){
        bool check=false;
        if(!lane){
            ushort2 old=as_type<ushort2>(*((device const half2*)(v.c+col)));
            check=any((old==0x8000u)&(s==half2(0)));
        }
        if(simd_any(check)){direct<h,false>(v,sg,lane);return;}
    }
    if(!lane)store(v,col,s);
}
}
#define SIGNED_VECTOR(H) \
kernel void sgfix##H(VARGS){threadgroup float tmp[(H==1?128:256)*16];preserve<H,false>(inputs<H>(heap,r,g),sg,lane,tmp);} \
kernel void mpfix##H(VARGS){threadgroup float tmp[(H==1?128:256)*16];preserve<H,true>(inputs<H>(heap,r,g),sg,lane,tmp);}
SIGNED_VECTOR(0)
SIGNED_VECTOR(1)
SIGNED_VECTOR(2)
