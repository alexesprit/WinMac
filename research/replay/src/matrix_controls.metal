// Matched memory and arithmetic controls for the offline matrix experiment.
#include "matrix_hardware.metal"
template<typename H,typename F>
inline H quartet(half4 a,H b0,H b1,H b2,H b3,H acc){
    H u=H(fma(F(a.x),F(b0),F(H(F(a.y)*F(b1)))));
    H v=H(fma(F(a.z),F(b2),F(H(F(a.w)*F(b3)))));
    return H(F(acc)+F(H(F(u)+F(v))));
}
inline half2 read2(Matrix q,uint k,uint j){
    half2 b=0;
    for(uint t=0;t<2;t++)if(j+t<q.n)b[t]=q.b[k*q.n+j+t];
    return b;
}
template<bool share>
inline void ordinary(Matrix q,uint2 g,uint sg,uint count,uint lane){
    uint x=2*(lane&1)+((lane>>1)&4), y=((lane>>1)&3)+((lane>>2)&4);
    Region z(q,g,count==8?64:32,8);
    for(uint tile=sg;tile<z.tiles;tile+=count){
        uint i=z.i+8*(tile/z.across)+y,j=z.j+8*(tile%z.across)+x;
        if constexpr(!share){if(i>=q.m||j>=q.n)continue;}
        half2 acc=0;
        for(uint k=0;k<q.k;k+=4){
            half4 a=0;
            half2 b[4];
            if constexpr(share){
                // The same slots and zero fill as sgstep. Broadcast with
                // shuffles rather than using a matrix operation to combine them.
                for(uint p=0;p<4;p++){
                    half ai=x==0&&i<q.m?q.a[i*q.k+k+p]:half(0);
                    half2 bi=y==0?read2(q,k+p,j):half2(0);
                    a[p]=simd_shuffle(ai,lane&~9u);
                    b[p]=simd_shuffle(bi,lane&9u);
                }
            }else{
                a=*((device const half4*)(q.a+i*q.k+k));
                for(uint p=0;p<4;p++)b[p]=read2(q,k+p,j);
            }
            acc=quartet<half2,float2>(a,b[0],b[1],b[2],b[3],acc);
        }
        for(uint t=0;t<2;t++)finish(q,i,j+t,acc[t]);
    }
}
kernel void mxalu(ABI){ordinary<false>(bound(h,r),group,sg,count,lane);}
kernel void mxwave(ABI){ordinary<true>(bound(h,r),group,sg,count,lane);}

inline half4 read4(Matrix q,uint k,uint j){
    if(q.n==3){
        device const half *b=q.b+k*3;
        return half4(b[0],b[1],b[2],0);
    }
    return *((device const half4*)(q.b+k*q.n+j));
}
kernel void mxvec(ABI){
    Matrix q=bound(h,r);
    uint span=count==8?64:32,i0=group.x*span,j0=group.y*span;
    uint width=(min(q.n-j0,span)+3)/4,height=min(q.m-i0,span);
    for(uint p=sg*32+lane;p<width*height;p+=count*32){
        uint i=i0+p/width,j=j0+4*(p%width);
        half4 acc=0;
        for(uint k=0;k<q.k;k+=4){
            half4 a=*((device const half4*)(q.a+i*q.k+k));
            acc=quartet<half4,float4>(a,read4(q,k,j),read4(q,k+1,j),
                                      read4(q,k+2,j),read4(q,k+3,j),acc);
        }
        for(uint t=0;t<4;t++)finish(q,i,j+t,acc[t]);
    }
}

// E457 only. Fill columns 0..2 and 4..6 with independent pair sums.
// Each side zeros off-diagonal weights. An infinite input times that zero
// could poison its neighbor, so handle such quartets without packing.
inline half2 packedPair(Matrix q,uint i,uint y,uint x,uint k){
    half4 src=0;
    if(x==0&&i<q.m)src=*((device const half4*)(q.a+i*q.k+k));
    if(simd_any(any((as_type<ushort4>(src)&ushort4(0x7c00))==ushort4(0x7c00)))){
        half2 u=two(q,i,x,y,x,k),v=two(q,i,x,y,x,k+2);
        return half2(float2(u)+float2(v));
    }
    simdgroup_half8x8 a,b;
    simdgroup_float8x8 d;
    a.thread_elements()[0]=src.y;
    a.thread_elements()[1]=src.w;
    half2 b1=y==x/4?read2(q,k+1+2*y,x%4):half2(0);
    for(uint t=0;t<2;t++)b.thread_elements()[t]=b1[t];
    simdgroup_multiply(d,a,b);
    for(uint t=0;t<2;t++)d.thread_elements()[t]=float(half(d.thread_elements()[t]));
    a.thread_elements()[0]=src.x;
    a.thread_elements()[1]=src.z;
    half2 b0=y==x/4?read2(q,k+2*y,x%4):half2(0);
    for(uint t=0;t<2;t++)b.thread_elements()[t]=b0[t];
    simdgroup_multiply_accumulate(d,a,b,d);
    half2 u=pair(d),v=simd_shuffle_xor(u,8u);
    return half2(float2(u)+float2(v));
}
kernel void mxpair(ABI){
    Matrix q=bound(h,r);
    if(q.n!=3){matrix8<true,float>(q,group,sg,count,lane);return;}
    uint x=2*(lane&1)+((lane>>1)&4), y=((lane>>1)&3)+((lane>>2)&4);
    Region z(q,group,32,8);
    for(uint tile=sg;tile<z.tiles;tile+=count){
        uint i=z.i+8*tile+y;
        half2 acc=0;
        for(uint k=0;k<q.k;k+=4)
            acc=half2(float2(acc)+float2(packedPair(q,i,y,x,k)));
        for(uint t=0;t<2;t++)finish(q,i,x+t,acc[t]);
    }
}
