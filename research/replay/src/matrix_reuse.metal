// Reuse one inner tile's device reads for eight or thirty-two exact products.
// Mask both inputs. Leaving either dense would make 0*inf observable.
#include "matrix_controls.metal"

template<typename T>
inline half2 two_mask(simdgroup_half8x8 left,simdgroup_half8x8 right,
                      uint y,uint x,uint p){
    simdgroup_half8x8 a,b;
    simdgroup_matrix<T,8,8> d;
    a.thread_elements()[0]=0;
    a.thread_elements()[1]=x==p?left.thread_elements()[1]:half(0);
    for(uint t=0;t<2;t++)
        b.thread_elements()[t]=y==p+1?right.thread_elements()[t]:half(0);
    simdgroup_multiply(d,a,b);
    if constexpr(is_same_v<T,float>)
        for(uint t=0;t<2;t++)d.thread_elements()[t]=float(half(d.thread_elements()[t]));
    a.thread_elements()[0]=x==p?left.thread_elements()[0]:half(0);
    a.thread_elements()[1]=0;
    for(uint t=0;t<2;t++)
        b.thread_elements()[t]=y==p?right.thread_elements()[t]:half(0);
    simdgroup_multiply_accumulate(d,a,b,d);
    return half2(half(d.thread_elements()[0]),half(d.thread_elements()[1]));
}

template<typename T,bool shuffle>
inline void block8(Matrix q,uint2 g,uint sg,uint count,uint lane){
    uint x=2*(lane&1)+((lane>>1)&4), y=((lane>>1)&3)+((lane>>2)&4);
    Region z(q,g,count==8?64:32,8);
    for(uint tile=sg;tile<z.tiles;tile+=count){
        uint row=z.i+8*(tile/z.across),col=z.j+8*(tile%z.across);
        uint i=row+y,j=col+x;
        half2 acc=0;
        for(uint k=0;k<q.k;k+=8){
            simdgroup_half8x8 left,right;
            for(uint t=0;t<2;t++){
                left.thread_elements()[t]=i<q.m?q.a[i*q.k+k+x+t]:half(0);
                right.thread_elements()[t]=j+t<q.n?q.b[(k+y)*q.n+j+t]:half(0);
            }
            #pragma clang loop unroll(full)
            for(uint p=0;p<8;p+=4){
                if constexpr(shuffle){
                    half2 a=half2(left.thread_elements()[0],left.thread_elements()[1]);
                    half2 b=half2(right.thread_elements()[0],right.thread_elements()[1]);
                    half4 aa=half4(simd_shuffle(a,(lane&~9u)+2*p),simd_shuffle(a,(lane&~9u)+2*p+1));
                    uint by=(lane&9u)+4*p;
                    acc=quartet<half2,float2>(aa,simd_shuffle(b,by),simd_shuffle(b,by+2),
                        simd_shuffle(b,by+4),simd_shuffle(b,by+6),acc);
                }else{
                    half2 u=two_mask<T>(left,right,y,x,p),v=two_mask<T>(left,right,y,x,p+2);
                    acc=half2(float2(acc)+float2(half2(float2(u)+float2(v))));
                }
            }
        }
        for(uint t=0;t<2;t++)finish(q,i,j+t,acc[t]);
    }
}
kernel void sgblock(ABI){block8<float,false>(bound(h,r),group,sg,count,lane);}
kernel void sghalf(ABI){block8<half,false>(bound(h,r),group,sg,count,lane);}
kernel void mxblock(ABI){block8<float,true>(bound(h,r),group,sg,count,lane);}

// Each K=32 pair of cooperative inputs is loaded once. Use the documented
// coordinates of each component, then mask out the other thirty-one positions.
template<typename T>
inline void block16(Matrix q,uint2 g,uint sg,uint count){
    constexpr auto desc=matmul2d_descriptor(16,16,32,false,false,false,
        matmul2d_descriptor::mode::multiply_accumulate);
    matmul2d<desc,execution_simdgroup> op;
    Region z(q,g,count==8?64:32,16);
    for(uint tile=sg;tile<z.tiles;tile+=count){
        uint row=z.i+16*(tile/z.across),col=z.j+16*(tile%z.across);
        auto a=op.template get_left_input_cooperative_tensor<half,half,T>();
        auto b=op.template get_right_input_cooperative_tensor<half,half,T>();
        auto aa=op.template get_left_input_cooperative_tensor<half,half,T>();
        auto bb=op.template get_right_input_cooperative_tensor<half,half,T>();
        auto d=op.template get_destination_cooperative_tensor<decltype(a),decltype(b),T>();
        auto u=op.template get_destination_cooperative_tensor<decltype(a),decltype(b),T>();
        auto acc=op.template get_destination_cooperative_tensor<decltype(a),decltype(b),T>();
        #pragma clang loop unroll(full)
        for(uint t=0;t<acc.get_capacity();t++)if(acc.is_valid_element(t))acc[t]=0;
        for(uint k=0;k<q.k;k+=32){
            #pragma clang loop unroll(full)
            for(uint t=0;t<a.get_capacity();t++)if(a.is_valid_element(t)){
                auto loc=a.get_multidimensional_index(t);
                uint i=row+loc[1];
                a[t]=i<q.m?q.a[i*q.k+k+loc[0]]:half(0);
            }
            #pragma clang loop unroll(full)
            for(uint t=0;t<b.get_capacity();t++)if(b.is_valid_element(t)){
                auto loc=b.get_multidimensional_index(t);
                uint j=col+loc[0];
                b[t]=j<q.n?q.b[(k+loc[1])*q.n+j]:half(0);
            }
            #pragma clang loop unroll(disable)
            for(int p=0;p<32;p+=4){
                #pragma clang loop unroll(full)
                for(int pair0=0;pair0<4;pair0+=2){
                    #pragma clang loop unroll(full)
                    for(uint t=0;t<d.get_capacity();t++)if(d.is_valid_element(t))d[t]=0;
                    #pragma clang loop unroll(full)
                    for(int single=1;single>=0;single--){
                        int keep=p+pair0+single;
                        #pragma clang loop unroll(full)
                        for(uint t=0;t<aa.get_capacity();t++)if(aa.is_valid_element(t))
                            aa[t]=a.get_multidimensional_index(t)[0]==keep?a[t]:half(0);
                        #pragma clang loop unroll(full)
                        for(uint t=0;t<bb.get_capacity();t++)if(bb.is_valid_element(t))
                            bb[t]=b.get_multidimensional_index(t)[1]==keep?b[t]:half(0);
                        op.run(aa,bb,d);
                        if constexpr(is_same_v<T,float>){
                            #pragma clang loop unroll(full)
                            for(uint t=0;t<d.get_capacity();t++)if(d.is_valid_element(t))d[t]=float(half(d[t]));
                        }
                    }
                    #pragma clang loop unroll(full)
                    for(uint t=0;t<d.get_capacity();t++)if(d.is_valid_element(t)){
                        if(pair0==0)u[t]=d[t];
                        else acc[t]=T(half(float(acc[t])+float(half(float(u[t])+float(d[t])))));
                    }
                }
            }
        }
        #pragma clang loop unroll(full)
        for(uint t=0;t<acc.get_capacity();t++)if(acc.is_valid_element(t)){
            auto loc=acc.get_multidimensional_index(t);
            finish(q,row+loc[1],col+loc[0],half(acc[t]));
        }
    }
}
kernel void mpblock(ABI){block16<float>(bound(h,r),group,sg,count);}
kernel void mphalf(ABI){block16<half>(bound(h,r),group,sg,count);}
