// This fragment follows the retained Metal shape view helpers in a private file.
// One SIMD group, 8x8 results, identical 2-output lane mapping for all methods.
struct MatrixView {
    View a,b,c;
    uint fa,fb,fc,a0,b0,c0,m,k,n;
    MatrixView(constant Entry *heap,constant Root &root){
        uint table=root.w[4];
        device const uint *p=heap[slot(table,3)].address;
        m=p[4];k=p[5];n=p[6];a0=8*p[1];b0=8*p[2];c0=8*p[0];
        uint ai=slot(table,n==3?0:2),bi=slot(table,n==3?1:0),ci=slot(table,n==3?2:1);
        a=heap[ai].view;b=heap[bi].view;c=heap[ci].view;
        fa=root.flags[ai];fb=root.flags[bi];fc=root.flags[ci];
    }
};
inline half2 source2(View v,uint flag,uint start,uint n,uint j,bool scalar){
    if(j>=n)return 0;
    if(scalar){
        half a=decode(v.read(start+j),flag).x;
        half b=j+1<n?decode(v.read(start+j+1),flag).x:half(0);
        return half2(a,b);
    }
    half4 values=decode(v.read((start+j)>>2),flag);
    return j&2u?values.zw:values.xy;
}
inline void store2(MatrixView q,uint i,uint j,half2 acc){
    if(q.n==3){
        for(uint t=0;t<2;t++)if(i<q.m&&j+t<q.n){
            uint pos=q.c0+i*q.n+j+t;
            half c=decode(q.c.read(pos),q.fc).x;
            q.c.write(encode(half4(c+acc[t]),q.fc),pos);
        }
    }else{
        half2 other=simd_shuffle_xor(acc,1u);
        if(i<q.m&&j<q.n&&!(j&2)){
            uint pos=(q.c0+i*q.n+j)>>2;
            half4 c=decode(q.c.read(pos),q.fc);
            q.c.write(encode(c+half4(acc,other),q.fc),pos);
        }
    }
}
template<bool fused>
inline half2 four(half4 a,half2 b0,half2 b1,half2 b2,half2 b3,half2 acc){
    if constexpr(fused){
        half2 p=fma(half2(a.x),b0,half2(a.y)*b1),r=fma(half2(a.z),b2,half2(a.w)*b3);
        return acc+(p+r);
    }
    return quartet<half2,float2>(a,b0,b1,b2,b3,acc);
}
inline half2 sgTwo(half2 l,half2 r,uint x,uint y,uint p) {
    simdgroup_half8x8 a,b,d;
    for(uint t=0;t<2;t++){
        a.thread_elements()[t]=x==p?l[t]:half(0);
        b.thread_elements()[t]=(y&6)==p?r[t]:half(0);
    }
    simdgroup_multiply(d,a,b);
    return half2(d.thread_elements()[0],d.thread_elements()[1]);
}
template<bool typed,int op,bool fused>
inline void tileSame(constant Slot *h,constant Root &root,uint2 g,uint lane){
    Matrix m=bound(h,root);
    if(8*g.x>=m.m||8*g.y>=m.n)return;
    MatrixView q((constant Entry*)h,root);
    uint x=2*(lane&1)+((lane>>1)&4),y=((lane>>1)&3)+((lane>>2)&4);
    uint i=g.x*8+y,j=g.y*8+x;
    bool scalar=m.n==3;
    half2 acc=0;
    if constexpr(op==0){
        for(uint k=0;k<m.k;k+=4){
            half4 a=0;
            half2 b[4];
            if constexpr(typed){
                if(i<m.m)a=scalar?load4<true>(q.a,q.fa,q.a0+i*q.k,k,q.k):load4<false>(q.a,q.fa,q.a0+i*q.k,k,q.k);
                for(uint z=0;z<4;z++)b[z]=source2(q.b,q.fb,q.b0+(k+z)*q.n,q.n,j,scalar);
            }else{
                if(i<m.m)a=*((device const half4*)(m.a+i*m.k+k));
                for(uint z=0;z<4;z++)b[z]=read2(m,k+z,j);
            }
            acc=four<fused>(a,b[0],b[1],b[2],b[3],acc);
        }
    }else{
        for(uint k=0;k<m.k;k+=8){
            half2 a=0,b;
            uint row=k+(y^uint(op==2&&fused));
            if constexpr(typed){
                if(i<m.m)a=source2(q.a,q.fa,q.a0+i*q.k,q.k,k+x,scalar);
                b=source2(q.b,q.fb,q.b0+row*q.n,q.n,j,scalar);
            }else{
                if(i<m.m)a=*((device const half2*)(m.a+i*m.k+k+x));
                b=read2(m,row,j);
            }
            if constexpr(op==2&&fused)a=a.yx;
            if constexpr(op==1){
                #pragma clang loop unroll(full)
                for(uint p=0;p<8;p+=4){
                    half4 aa=half4(simd_shuffle(a,(lane&~9u)+2*p),simd_shuffle(a,(lane&~9u)+2*p+1));
                    uint by=(lane&9u)+4*p;
                    acc=four<fused>(aa,simd_shuffle(b,by),simd_shuffle(b,by+2),simd_shuffle(b,by+4),simd_shuffle(b,by+6),acc);
                }
            }else if constexpr(fused){
                for(uint p=0;p<8;p+=4)acc+=sgTwo(a,b,x,y,p)+sgTwo(a,b,x,y,p+2);
            }else{
                simdgroup_half8x8 l,r;
                for(uint z=0;z<2;z++){l.thread_elements()[z]=a[z];r.thread_elements()[z]=b[z];}
                #pragma clang loop unroll(full)
                for(uint p=0;p<8;p+=4)acc+=two_mask<float>(l,r,y,x,p)+two_mask<float>(l,r,y,x,p+2);
            }
        }
    }
    if constexpr(typed)store2(q,i,j,acc);
    else for(uint z=0;z<2;z++)finish(m,i,j+z,acc[z]);
}
#define SAME(NAME,TYPED,OP,FUSED) kernel void NAME(ABI){tileSame<TYPED,OP,FUSED>(h,r,group,lane);}
SAME(mxd08,false,0,false)
SAME(mxf08,false,0,true)
SAME(mxs08,false,1,false)
SAME(mxu08,false,1,true)
SAME(mxt08,true,0,false)
SAME(mxb08,true,0,true)
SAME(mxv08,true,1,false)
SAME(mxj08,true,1,true)
SAME(sgt08,true,2,false)
SAME(sgb08,true,2,true)
