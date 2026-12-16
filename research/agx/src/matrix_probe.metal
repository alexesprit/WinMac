// All test matrices generated locally. Placed in separate 4096-byte
// regions. Return raw half or float elements with independent guard bytes.
#include <metal_stdlib>
#include <metal_tensor>
#include <metal_simdgroup_matrix>
#include <MetalPerformancePrimitives/MetalPerformancePrimitives.h>
using namespace metal;
using namespace mpp::tensor_ops;
#define IO device uchar *p [[buffer(0)]],device uchar *o [[buffer(1)]],uint lane [[thread_index_in_simdgroup]]
template<typename T,typename V,int Count,bool Add,int Mode>
inline void simdTile(device uchar *p,device uchar *o,uint lane){
    auto a=(device T*)p,b=(device T*)(p+4096);
    auto c=(device V*)(p+8192);
    auto dest=(device V*)(o+256);
    simdgroup_matrix<T,8,8> l,r;
    simdgroup_matrix<V,8,8> d;
    if constexpr(Mode==5){
        uint x=2*(lane&1)+((lane>>1)&4), y=((lane>>1)&3)+((lane>>2)&4);
        for(uint i=0;i<2;i++){
            l.thread_elements()[i]=a[8*y+x+i];
            r.thread_elements()[i]=b[8*y+x+i];
        }
    }else{
        simdgroup_load(l,a,8,ulong2(0),Mode==3);
        simdgroup_load(r,b,8,ulong2(0),Mode==4);
    }
    if constexpr(Add)simdgroup_load(d,c,8);
    if constexpr(!Count){
        if constexpr(Add)simdgroup_store(d,dest,8);
        else simdgroup_store(l,(device T*)(o+256),8);
        return;
    }
    #pragma clang loop unroll(full)
    for(int i=0;i<Count;i++){
        if constexpr(Mode==1){
            if(!Add&&i==0)simdgroup_multiply(d,r,l);
            else simdgroup_multiply_accumulate(d,r,l,d);
        }else if constexpr(Mode==2){
            if(!Add&&i==0)simdgroup_multiply(d,l,l);
            else simdgroup_multiply_accumulate(d,l,l,d);
        }else{
            if(!Add&&i==0)simdgroup_multiply(d,l,r);
            else simdgroup_multiply_accumulate(d,l,r,d);
        }
    }
    simdgroup_store(d,dest,8);
}
template<typename L,typename R,int M,int N,int K,bool Add,bool Cooperative,bool Transpose>
inline void tensorTile(device uchar *p,device uchar *o){
    using T=tensor<device L,dextents<int,2>,tensor_inline>;
    using D=tensor<device R,dextents<int,2>,tensor_inline>;
    T a((device L*)p,dextents<int,2>(K,M));
    T b((device L*)(p+4096),dextents<int,2>(Transpose?K:N,Transpose?N:K));
    D dst((device R*)(o+256),dextents<int,2>(N,M));
    constexpr auto desc=matmul2d_descriptor(M,N,K,false,Transpose,false,
        Add?matmul2d_descriptor::mode::multiply_accumulate:matmul2d_descriptor::mode::multiply);
    matmul2d<desc,execution_simdgroup> op;
    if constexpr(Cooperative){
        auto d=op.template get_destination_cooperative_tensor<T,T,R>();
        if constexpr(Add)d.load(dst);
        op.run(a,b,d);
        d.store(dst);
    }else op.run(a,b,dst);
}
#define S(name,A,B,X,Y,Z) kernel void name(IO){simdTile<A,B,X,Y,Z>(p,o,lane);}
#define TENSOR(name,L,R,M,N,K,A,C,T) kernel void name(IO){tensorTile<L,R,M,N,K,A,C,T>(p,o);}
