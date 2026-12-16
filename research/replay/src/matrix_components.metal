// Same output order, no separate transpose. Each lane takes all four
// components of its A texel (one quartet), keeping them together across K.
template<bool wide>
inline half4 rows4(MatrixView q,uint k,uint j,uint lane) {
    if(q.n==3){
        if constexpr(wide)return load4<true>(q.b,q.fb,q.b0+k*3,j,3);
        return half4(source2(q.b,q.fb,q.b0+k*3,3,j,true),0,0);
    }
    if constexpr(wide)return load4<false>(q.b,q.fb,q.b0+k*q.n,j,q.n);
    half4 t=0;
    if(!(lane&1))t=load4<false>(q.b,q.fb,q.b0+k*q.n,j,q.n);
    half2 peer=simd_shuffle_xor(t.zw,1u);
    return half4((lane&1)?peer:t.xy,0,0);
}
template<bool fused>
inline half2 computePairs(half2 a,half2 b,uint x,uint y,uint p) {
    if constexpr(fused)return sgTwo(a.yx,b,x,y,p);
    simdgroup_half8x8 l,r;
    for(uint s=0;s<2;s++){l.thread_elements()[s]=a[s];r.thread_elements()[s]=b[s];}
    return two_mask<float>(l,r,y,x,p);
}
template<bool wide,bool matrix,bool fused>
inline void components(constant Slot *h,constant Root &root,uint2 g,uint lane) {
    MatrixView q((constant Entry*)h,root);
    constexpr uint columns=wide?16:8;
    if(g.x*8>=q.m||g.y*columns>=q.n)return;
    const uint x=2*(lane&1)+((lane>>1)&4),y=((lane>>1)&3)+((lane>>2)&4);
    uint i=g.x*8+y,j=g.y*columns+(wide?2*x:x);
    half4 acc=0;
    for(uint k=0;k<q.k;k+=16){
        half4 a=0;
        if(i<q.m)a=q.n==3?load4<true>(q.a,q.fa,q.a0+i*q.k,k+2*x,q.k):load4<false>(q.a,q.fa,q.a0+i*q.k,k+2*x,q.k);
        uint y0=k+4*(y>>1)+((y&1)^uint(matrix&&fused));
        half4 b=rows4<wide>(q,y0,j,lane),d=rows4<wide>(q,y0+2,j,lane);
        #pragma clang loop unroll(full)
        for(uint p=0;p<8;p+=2){
            if constexpr(matrix){
                half2 l=computePairs<fused>(a.xy,b.xy,x,y,p);
                half2 r=computePairs<fused>(a.zw,d.xy,x,y,p);
                acc.xy+=l+r;
                if constexpr(wide){
                    half2 u=computePairs<fused>(a.xy,b.zw,x,y,p);
                    half2 v=computePairs<fused>(a.zw,d.zw,x,y,p);
                    acc.zw+=u+v;
                }
            }else{
                uint left=(lane&~9u)+((p&2)>>1)+((p&4)<<1);
                uint right=(lane&9u)+((p&2)<<1)+((p&4)<<2);
                half4 v=simd_shuffle(a,left);
                half4 b0=simd_shuffle(b,right),b1=simd_shuffle(b,right+2);
                half4 b2=simd_shuffle(d,right),b3=simd_shuffle(d,right+2);
                if constexpr(fused){
                    half4 u=fma(half4(v.x),b0,v.y*b1),z=fma(half4(v.z),b2,v.w*b3);
                    acc+=u+z;
                }else acc=quartet<half4,float4>(v,b0,b1,b2,b3,acc);
            }
        }
    }
    if constexpr(wide){
        if(i>=q.m||j>=q.n)return;
        uint pos=q.c0+i*q.n;
        half4 prev=q.n==3?load4<true>(q.c,q.fc,pos,j,q.n):load4<false>(q.c,q.fc,pos,j,q.n);
        float4 out=encode(prev+acc,q.fc);
        if(q.n==3){for(uint z=0;z<3;z++)q.c.write(float4(out[z]),pos+z);}
        else q.c.write(out,(pos+j)>>2);
    }else store2(q,i,j,acc.xy);
}
#define COMPONENTS(K,W,M,F) kernel void K(ABI){components<W,M,F>(h,r,group,lane);}
COMPONENTS(mxo08,false,false,false)
COMPONENTS(mxn08,false,false,true)
COMPONENTS(sgo08,false,true,false)
COMPONENTS(sgn08,false,true,true)
COMPONENTS(mxwide,true,false,false)
COMPONENTS(mxpack,true,false,true)
COMPONENTS(sgwide,true,true,false)
COMPONENTS(sgpack,true,true,true)
