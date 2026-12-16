// Requires the independently recorded 16x16x32 coordinate probe for Metal 26.2.
// Cooperative inputs in registers, no matrix packing dispatch or extra buffers.
template<bool typed,bool helper,bool steps>
inline void typedTensor(constant Slot *heap,constant Root &root,uint2 g,uint lane){
    Matrix m=bound(heap,root);
    uint i=g.x*16,j=g.y*16;
    if(i>=m.m||j>=m.n)return;
    MatrixView q((constant Entry*)heap,root);
    bool scalar=m.n==3;
    uint x=4*(lane&1)+((lane&8)),y=((lane>>1)&3)+((lane>>2)&4);
    constexpr auto desc=matmul2d_descriptor(16,16,32,false,false,false,
        matmul2d_descriptor::mode::multiply_accumulate);
    matmul2d<desc,execution_simdgroup> op;
    auto a=op.template get_left_input_cooperative_tensor<half,half,float>();
    auto b=op.template get_right_input_cooperative_tensor<half,half,float>();
    auto d=op.template get_destination_cooperative_tensor<decltype(a),decltype(b),float>();
    half acc[8]={};
    for(uint t=0;t<8;t++)d[t]=0;
    for(uint k=0;k<m.k;k+=32){
        #pragma clang loop unroll(full)
        for(uint t=0;t<16;t+=4){
            uint ax=k+x+16*(t>>3),ay=i+y+2*(t&4),bx=j+x,by=k+y+2*t;
            if constexpr(helper){
                auto loc=a.get_multidimensional_index(t);
                auto pos=b.get_multidimensional_index(t);
                ax=k+loc[0];ay=i+loc[1];bx=j+pos[0];by=k+pos[1];
            }
            half4 u=0,v=0;
            if constexpr(typed){
                if(ay<m.m)u=scalar?load4<true>(q.a,q.fa,q.a0+ay*q.k,ax,q.k):load4<false>(q.a,q.fa,q.a0+ay*q.k,ax,q.k);
                if(bx<m.n)v=scalar?load4<true>(q.b,q.fb,q.b0+by*q.n,bx,q.n):load4<false>(q.b,q.fb,q.b0+by*q.n,bx,q.n);
            }else{
                if(ay<m.m)u=*((device const half4*)(m.a+ay*m.k+ax));
                if(bx<m.n)v=read4(m,by,bx);
            }
            for(uint s=0;s<4;s++){a[t+s]=u[s];b[t+s]=v[s];}
        }
        if constexpr(!steps)op.run(a,b,d);
        else{
            auto aa=op.template get_left_input_cooperative_tensor<half,half,float>();
            auto bb=op.template get_right_input_cooperative_tensor<half,half,float>();
            #pragma clang loop unroll(disable)
            for(uint p=0;p<32;p+=4){
                half u[8];
                #pragma clang loop unroll(full)
                for(uint side=0;side<4;side+=2){
                    for(uint t=0;t<8;t++)d[t]=0;
                    #pragma clang loop unroll(full)
                    for(uint pass=0;pass<2;pass++){
                        uint z=p+side+1-pass;
                        #pragma clang loop unroll(full)
                        for(uint t=0;t<16;t++){
                            aa[t]=(x+16*(t>>3)+(t&3)==z)?a[t]:half(0);
                            bb[t]=(y+8*(t>>2)==z)?b[t]:half(0);
                        }
                        op.run(aa,bb,d);
                        if(pass==0)for(uint t=0;t<8;t++)d[t]=float(half(d[t]));
                    }
                    for(uint t=0;t<8;t++){
                        if(side==0)u[t]=half(d[t]);
                        else acc[t]+=u[t]+half(d[t]);
                    }
                }
            }
        }
    }
    #pragma clang loop unroll(full)
    for(uint t=0;t<8;t+=4){
        uint r=i+y+2*t,c=j+x;
        if constexpr(helper){
            auto loc=d.get_multidimensional_index(t);
            r=i+loc[1];c=j+loc[0];
        }
        if(r>=m.m||c>=m.n)continue;
        half4 val;
        for(uint s=0;s<4;s++)val[s]=steps?acc[t+s]:half(d[t+s]);
        if constexpr(typed){
            uint start=q.c0+r*q.n;
            half4 old=scalar?load4<true>(q.c,q.fc,start,c,q.n):load4<false>(q.c,q.fc,start,c,q.n);
            float4 out=encode(old+val,q.fc);
            if(scalar){for(uint s=0;s<4&&c+s<q.n;s++)q.c.write(float4(out[s]),start+c+s);}
            else q.c.write(out,(start+c)>>2);
        }else for(uint s=0;s<4;s++)finish(m,r,c+s,val[s]);
    }
}
kernel void mpd16(ABI){typedTensor<false,false,false>(h,r,group,lane);}
kernel void mpt16(ABI){typedTensor<true,false,false>(h,r,group,lane);}
kernel void mpc16(ABI){typedTensor<true,true,false>(h,r,group,lane);}
kernel void mpe16(ABI){typedTensor<true,false,true>(h,r,group,lane);}
