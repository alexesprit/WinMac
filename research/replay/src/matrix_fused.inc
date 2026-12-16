// Exact single-rounding comparator, independently checked with scalar Arm FP16.
// The fixture initializer and original reference are injected by matrix_fused.py.
#include <arm_fp16.h>
typedef unsigned __int128 U128;
typedef __int128 I128;
static uint64_t finite_pairs, special_pairs, rounding_changes;
static uint16_t bits16(H x){uint16_t v;memcpy(&v,&x,2);return v;}
static H from16(uint16_t v){H h;memcpy(&h,&v,2);return h;}
// Every finite half x is the following integer times 2^-24.
static int64_t num16(uint16_t x) {
    unsigned exponent=(x>>10)&31;
    int64_t value=(x&1023) | (exponent ? 1024 : 0);
    if(exponent)value<<=exponent-1;
    return x>>15 ? -value : value;
}
static H fused16(H a,H b,H c) {
    H arm=vfmah_f16(c,a,b);
    uint16_t x=bits16(a),y=bits16(b),z=bits16(c);
    if((x&31744)==31744||(y&31744)==31744||(z&31744)==31744){
        ++special_pairs;
        // Classify invalid operations via the CPU. NaN payloads are unproved.
        return arm;
    }
    ++finite_pairs;
    I128 value=(I128)num16(x)*num16(y)+(I128)num16(z)*16777216;
    uint16_t sign=value<0?32768:0;
    if(!value)sign=(x^y)&z&32768;
    U128 mag=value<0?(U128)-value:(U128)value;
    uint64_t top=mag>>64;
    unsigned log=top?127-__builtin_clzll(top):mag?63-__builtin_clzll((uint64_t)mag):0;
    unsigned shift=log>34?log-10:24;
    U128 q=mag>>shift,remain=mag-(q<<shift),mid=(U128)1<<(shift-1);
    q+=remain>mid||(remain==mid&&(q&1));
    unsigned code=((shift-24)<<10)+(unsigned)q;
    uint16_t result=sign|(code>31744?31744:code);
    assert(bits16(arm)==result);
    rounding_changes+=result!=bits16((H)((float)a*b+c));
    return from16(result);
}
static void model(Params p,H *A,H *B,H *C,int reps) {
    assert(!p.s && !(p.k&3));
    for(unsigned i=0;i<p.m;i++)for(unsigned j=0;j<p.n;j++){
        H acc=0;
        for(unsigned t=0;t<p.k;t+=4){
            H u[2];
            for(unsigned r=0;r<2;r++){
                unsigned e=t+2*r;
                H odd=(H)((float)A[i*p.k+e+1]*B[(e+1)*p.n+j]);
                u[r]=fused16(A[i*p.k+e],B[e*p.n+j],odd);
            }
            H r=(H)((float)u[0]+u[1]);
            acc=(H)((float)acc+r);
        }
        H *v=C+i*p.n+j;
        for(int q=0;q<reps;q++)*v=(H)((float)*v+acc);
    }
}
int main(void){
    int h,m,k,n,slice,mode,reps;
    static H A[W],B[W],old[W],fused[W];
    while(scanf("%d %d %d %d %d %d %d",&h,&m,&k,&n,&slice,&mode,&reps)==7){
        assert(m>0&&k>0&&n>0&&m*k+64<=32000&&k*n+96<=W&&32000+m*n<=S);
        assert((mode==0||mode==1||mode==5||mode==6||(mode>=10&&mode<50))&&slice==0);
        Params p={4000,8,12,0,m,k,n,slice,S};
        prepare(A,B,m,k,n,mode);
        memcpy(old,A,sizeof(A));memcpy(fused,A,sizeof(A));
        for(int q=0;q<reps;q++)reference(p,A,B,old,0);
        model(p,A+64,B+96,fused+32000,reps);
        assert(fwrite(old+32000,2,m*n,stdout)==(size_t)m*n);
        assert(fwrite(fused+32000,2,m*n,stdout)==(size_t)m*n);
    }
    fprintf(stderr,"finite=%llu special=%llu double_rounding=%llu\n",finite_pairs,special_pairs,rounding_changes);
    return 0;
}
