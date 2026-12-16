// Interpret the AIR generated at the transpose reduction boundary only.
// Test RNE, AIR normal-bit trimming, and true round-toward-zero independently.
#include <math.h>
static inline H trim(float f){
    uint32_t u;memcpy(&u,&f,4);
    if(isfinite(f)){
        if(fabsf(f)>65504)f=copysignf(65504,f);
        memcpy(&u,&f,4);u&=~8191u;memcpy(&f,&u,4);
    }
    return (H)f;
}
static inline H rtz(float f){
    H a=(H)f;
    uint16_t u=bits(a);
    if(fabsf((float)a)>fabsf(f))--u;
    memcpy(&a,&u,2);
    return a;
}
int main(int argc,char **argv){
    assert(argc>=3&&(argc%2));
    puts("dataset,case,mode,k,n,segment,integer,rne,trim,rtz,fulltrim,subnormal,order");
    for(int it=1;it<argc;it+=2){
        FILE *p=fopen(argv[it],"r"),*f=fopen(argv[it+1],"rb");assert(f&&p);
        int h,k,n,s,m,slot,integer,trials,reps,ix=0;
        while(fscanf(p,"%d %d %d %d %d %d %d %d %d",&h,&k,&n,&s,&m,&slot,&integer,&trials,&reps)==9){
            H rec[5*2048];assert(n<=2048&&k<=512&&trials==0);
            assert(fread(rec,2,5*n,f)==5*n);seed=365+ix++;
            if(h!=1||m==11)continue;
            H a[512],*b=malloc(k*n*2);assert(b);
            for(int i=0;i<k;i++)a[i]=nextWord(m,0,i);
            for(int i=0;i<k*n;i++)b[i]=nextWord(m,1,i);
            int errors[4]={},sub=0,order=0;
            for(int j=0;j<n;j++){
                H c=nextWord(m,2,j);if(!s)c=0;
                float lin=0,full=0,rev=0;
                for(int t=0;t<256 && t+s*256<k;t+=4){
                    int start=s*256+t;
                    H d=dot4(a+start,b+k*j+start);
                    full+=d;if(t<128)lin+=d;
                }
                for(int t=124;t>=0;t-=4)if(t+s*256<k)
                    rev+=dot4(a+t+s*256,b+k*j+t+s*256);
                H expected[]={(H)lin,trim(lin),rtz(lin),trim(full)};
                sub+=fabsf(lin)<0x1p-14f&&lin!=0;
                order+=bits(trim(rev))!=bits(trim(lin));
                for(int i=0;i<4;i++){
                    H result=(H)((float)expected[i]+c);
                    if(!i)assert(bits(result)==bits(rec[n+j]));
                    errors[i]+=bits(result)!=bits(rec[3*n+j]);
                }
            }
            printf("%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n",it/2,ix-1,m,k,n,s,integer,
            errors[0],errors[1],errors[2],errors[3],sub,order);
            free(b);
        }
        assert(feof(p)&&fgetc(f)==EOF);fclose(f);fclose(p);
    }
}
