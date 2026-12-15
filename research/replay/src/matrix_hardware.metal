// Offline experiment. Preconditions are checked by the private host.
// Dense half bits, zero slice, one writer per C, input ranges disjoint from C.
#include <MetalPerformancePrimitives/MetalPerformancePrimitives.h>
#include <metal_stdlib>
#include <metal_simdgroup_matrix>
#include <metal_tensor>
using namespace metal;

struct Params { uint c,a,b,pad,M,K,N,s; };
struct Slot { device half *base; ulong id,meta; };
struct Root { uint w[8]; device uint *flags; };
static_assert(sizeof(Slot)==24 && sizeof(Root)==40 && sizeof(Params)==32);
struct Matrix {
    device half *a,*b,*c;
    uint m,k,n;
};
inline Matrix bound(constant Slot *h,constant Root &r){
    constant Slot *e=h+(r.w[4]>>5);
    Params p=*(device const Params *)e[3].base;
    // The host admits just two concrete layouts. No claim of runtime inference.
    bool scalar=p.N==3;
    return {e[scalar?0:2].base+p.a*8,e[scalar?1:0].base+p.b*8,
            e[scalar?2:1].base+p.c*8,p.M,p.K,p.N};
}
#define ABI constant Slot *h [[buffer(0)]],constant Root &r [[buffer(2)]], \
    uint2 group [[threadgroup_position_in_grid]],uint sg [[simdgroup_index_in_threadgroup]], \
    uint count [[simdgroups_per_threadgroup]],uint lane [[thread_index_in_simdgroup]]
inline void finish(Matrix q,uint i,uint j,half x){
    if(i<q.m && j<q.n){
        uint idx=i*q.n+j;
        q.c[idx]=half(float(q.c[idx])+float(x));
    }
}
// A branch-free tile grid inside each original threadgroup. Trim at the grid tail.
struct Region {
    uint i,j,across,tiles;
    Region(Matrix q,uint2 g,uint size,uint width){
        i=g.x*size;j=g.y*size;
        across=(min(q.n-j,size)+width-1)/width;
        tiles=((min(q.m-i,size)+width-1)/width)*across;
    }
};
inline half2 pair(simdgroup_float8x8 d){
    return half2(d.thread_elements()[0],d.thread_elements()[1]);
}
// K=1 outer product encoded as a zero-filled inner tile.
// Exactly one nonzero term per dot. Never put masked infinities on the other side.
inline void outer(Matrix q,uint i,uint j,uint y,uint x,uint k,
                  thread simdgroup_half8x8 &a,thread simdgroup_half8x8 &b){
    a.thread_elements()[0]=x==0 && i<q.m ? q.a[i*q.k+k]:half(0);
    a.thread_elements()[1]=0;
    for(uint t=0;t<2;t++)
        b.thread_elements()[t]=y==0 && j+t<q.n ? q.b[k*q.n+j+t]:half(0);
}
inline half2 two(Matrix q,uint i,uint j,uint y,uint x,uint k){
    simdgroup_half8x8 a,b;
    simdgroup_float8x8 d;
    outer(q,i,j,y,x,k+1,a,b);
    simdgroup_multiply(d,a,b);
    for(uint t=0;t<2;t++)d.thread_elements()[t]=float(half(d.thread_elements()[t]));
    outer(q,i,j,y,x,k,a,b);
    simdgroup_multiply_accumulate(d,a,b,d);
    return pair(d);
}
template<bool faithful,typename T>
inline void matrix8(Matrix q,uint2 g,uint sg,uint count,uint lane){
    // The calibration tests this field mapping in both types and both source roles.
    uint x=2*(lane&1)+((lane>>1)&4), y=((lane>>1)&3)+((lane>>2)&4);
    Region z(q,g,count==8?64:32,8);
    for(uint tile=sg;tile<z.tiles;tile+=count){
        uint row=z.i+8*(tile/z.across),col=z.j+8*(tile%z.across);
        uint i=row+y,j=col+x;
        half2 acc=0;
        if constexpr(faithful){
            for(uint k=0;k<q.k;k+=4){
                half2 u=two(q,i,j,y,x,k),v=two(q,i,j,y,x,k+2);
                acc=half2(float2(acc)+float2(half2(float2(u)+float2(v))));
            }
        }else{
            auto d=make_filled_simdgroup_matrix<T,8,8>(T(0));
            for(uint k=0;k<q.k;k+=8){
                simdgroup_half8x8 a,b;
                if(row+8<=q.m)simdgroup_load(a,q.a+row*q.k+k,q.k);
                else for(uint t=0;t<2;t++)a.thread_elements()[t]=i<q.m?q.a[i*q.k+k+x+t]:half(0);
                if(col+8<=q.n)simdgroup_load(b,q.b+k*q.n+col,q.n);
                else for(uint t=0;t<2;t++)b.thread_elements()[t]=j+t<q.n?q.b[(k+y)*q.n+j+t]:half(0);
                simdgroup_multiply_accumulate(d,a,b,d);
            }
            for(uint t=0;t<2;t++)acc[t]=half(d.thread_elements()[t]);
        }
        for(uint t=0;t<2;t++)finish(q,i,j+t,acc[t]);
    }
}
kernel void sg16(ABI){matrix8<false,half>(bound(h,r),group,sg,count,lane);}
kernel void sg32(ABI){matrix8<false,float>(bound(h,r),group,sg,count,lane);}
kernel void sgstep(ABI){matrix8<true,float>(bound(h,r),group,sg,count,lane);}

// The K=1 control pays for the rounding points. Ordinary products use the full K.
// C is added only after the last native multiply, including on tail tiles.
using namespace mpp::tensor_ops;
template<int Tile,bool faithful,typename T>
inline void tensorTile(Matrix q,uint2 g,uint sg,uint count){
    using A=tensor<device half,dextents<int,2>,tensor_inline>;
    A a(q.a,dextents<int,2>(int(q.k),int(q.m)));
    A b(q.b,dextents<int,2>(int(q.n),int(q.k)));
    constexpr int inner=int(dynamic_extent);
    constexpr auto desc=matmul2d_descriptor(Tile,Tile,inner,false,false,false,
        faithful ? matmul2d_descriptor::mode::multiply_accumulate : matmul2d_descriptor::mode::multiply);
    matmul2d<desc,execution_simdgroup> op;
    Region z(q,g,count==8?64:32,Tile);
    for(uint tile=sg;tile<z.tiles;tile+=count){
        int row=z.i+Tile*(tile/z.across),col=z.j+Tile*(tile%z.across);
        auto left=a.slice(0,row),right=b.slice(col,0);
        auto d=op.template get_destination_cooperative_tensor<decltype(left),decltype(right),T>();
        if constexpr(faithful){
            auto acc=op.template get_destination_cooperative_tensor<decltype(left),decltype(right),T>();
            auto u=op.template get_destination_cooperative_tensor<decltype(left),decltype(right),T>();
            #pragma clang loop unroll(full)
            for(uint t=0;t<acc.get_capacity();t++)if(acc.is_valid_element(t))acc[t]=0;
            for(int k=0;k<int(q.k);k+=4){
                #pragma clang loop unroll(full)
                for(int pos=0;pos<4;pos+=2){
                    #pragma clang loop unroll(full)
                    for(uint t=0;t<d.get_capacity();t++)if(d.is_valid_element(t))d[t]=0;
                    A lhs1(q.a+k+pos+1,dextents<int,2>(1,int(q.m)),array<int,2>{1,int(q.k)});
                    A rhs1(q.b+(k+pos+1)*q.n,dextents<int,2>(int(q.n),1));
                    auto a1=lhs1.slice(0,row),b1=rhs1.slice(col,0);
                    op.run(a1,b1,d);
                    #pragma clang loop unroll(full)
                    for(uint t=0;t<d.get_capacity();t++)if(d.is_valid_element(t))d[t]=float(half(d[t]));
                    A lhs0(q.a+k+pos,dextents<int,2>(1,int(q.m)),array<int,2>{1,int(q.k)});
                    A rhs0(q.b+(k+pos)*q.n,dextents<int,2>(int(q.n),1));
                    auto a0=lhs0.slice(0,row),b0=rhs0.slice(col,0);
                    op.run(a0,b0,d);
                    #pragma clang loop unroll(full)
                    for(uint t=0;t<d.get_capacity();t++)if(d.is_valid_element(t)){
                        float v=float(half(d[t]));
                        if(pos==0)u[t]=v;
                        else acc[t]=float(half(acc[t]+float(half(u[t]+v))));
                    }
                }
            }
            #pragma clang loop unroll(full)
            for(uint t=0;t<d.get_capacity();t++)if(d.is_valid_element(t))d[t]=acc[t];
        }else op.run(left,right,d);
        #pragma clang loop unroll(full)
        for(uint t=0;t<d.get_capacity();t++)if(d.is_valid_element(t)){
            auto loc=d.get_multidimensional_index(t);
            finish(q,row+loc[1],col+loc[0],half(d[t]));
        }
    }
}
kernel void mp16(ABI){tensorTile<16,false,half>(bound(h,r),group,sg,count);}
kernel void mp32(ABI){tensorTile<16,false,float>(bound(h,r),group,sg,count);}
kernel void mpstep(ABI){tensorTile<16,true,float>(bound(h,r),group,sg,count);}
