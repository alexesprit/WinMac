// Each dot represents one pair, preserving half rounding before the next pair.
// Float-mode WinMac and a once-rounded source model are separate controls.
#include "matrix_reuse.metal"
template<int order>
inline void reversed(Matrix q,uint2 g,uint sg,uint count,uint lane) {
    uint x=2*(lane&1)+((lane>>1)&4),y=((lane>>1)&3)+((lane>>2)&4);
    Region reg(q,g,count==8?64:32,8);
    for(uint tile=sg;tile<reg.tiles;tile+=count) {
        uint i=reg.i+8*(tile/reg.across)+y,j=reg.j+8*(tile%reg.across)+x;
        half2 acc=0;
        for(uint k=0;k<q.k;k+=8){
            half2 lhs=i<q.m ? *((device const half2*)(q.a+i*q.k+k+x)) : half2(0);
            uint bk=k+(y^uint(order==1||order==3));
            half2 rhs=read2(q,bk,j);
            if constexpr(order==2)rhs=simd_shuffle_xor(rhs,2u);
            if constexpr(order!=0)lhs=lhs.yx;
            // A-only masking is valid for finite B. Nonfinite rows must not leak through zero.
            bool special=true;
            if constexpr(order==3)special=simd_any(any((as_type<ushort2>(rhs)&ushort2(31744))==ushort2(31744)));
            #pragma clang loop unroll(full)
            for(uint p=0;p<8;p+=4){
                half2 u[2];
                #pragma clang loop unroll(full)
                for(uint a=0;a<2;a++){
                    uint take=p+2*a;
                    simdgroup_half8x8 l,r,d;
                    for(uint t=0;t<2;t++){
                        l.thread_elements()[t]=x==take?lhs[t]:half(0);
                        r.thread_elements()[t]=(!special||(y&6u)==take)?rhs[t]:half(0);
                    }
                    simdgroup_multiply(d,l,r);
                    u[a]=half2(d.thread_elements()[0],d.thread_elements()[1]);
                }
                acc+=u[0]+u[1];
            }
        }
        for(uint t=0;t<2;t++)finish(q,i,j+t,acc[t]);
    }
}
#define ORDER(n,v) kernel void n(ABI){reversed<v>(bound(h,r),group,sg,count,lane);}
ORDER(sgnormal,0)
ORDER(sgrev,1)
ORDER(sgxor,2)
ORDER(sgfinite,3)

// Host and fused arithmetic on the same raw 4 x 4 output tile.
// No exchange between lanes, no threadgroup allocation. Scalar N=3 has one
// useful four-column span, so consume all original invocations as individual rows there.
template<bool source>
inline void registerBlock(Matrix q,uint2 g,uint sg,uint count,uint lane){
    uint T=count==8?64:32;
    uint id=sg*32+lane,rows=q.n==3?1:4;
    uint i=g.x*T+(q.n==3?id:4*(id/(T/4))),j=g.y*T+(q.n==3?0:4*(id%(T/4)));
    if(i>=min(q.m,g.x*T+T)||j>=q.n)return;
    half4 values[4]={};
    for(uint k=0;k<q.k;k+=4){
        half4 u=read4(q,k,j),v=read4(q,k+1,j),w=read4(q,k+2,j),z=read4(q,k+3,j);
        #pragma clang loop unroll(full)
        for(uint r=0;r<4;r++){
            if(r>=rows||i+r>=q.m)continue;
            half4 a=*((device const half4*)(q.a+(i+r)*q.k+k));
            if constexpr(source){
                half4 ab=fma(half4(a.x),u,half4(a.y)*v),cd=fma(half4(a.z),w,half4(a.w)*z);
                values[r]+=ab+cd;
            }else values[r]=quartet<half4,float4>(a,u,v,w,z,values[r]);
        }
    }
    for(uint r=0;r<rows;r++)for(uint t=0;t<4;t++)finish(q,i+r,j+t,values[r][t]);
}
kernel void mxrdna(ABI){registerBlock<true>(bound(h,r),group,sg,count,lane);}
kernel void mxwin(ABI){registerBlock<false>(bound(h,r),group,sg,count,lane);}
