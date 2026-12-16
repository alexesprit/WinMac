// Inputs to the recovered Wave64 section. Compare a software lane model
// against the captured (host) words. Signed zeros counted as different.
int main(int argc,char**argv){
    assert(argc==6);
    FILE *p=fopen(argv[1],"r"),*f=fopen(argv[2],"rb"),*o=fopen(argv[3],"wb");
    int nv=atoi(argv[4]);assert(p&&f&&o&&nv>=2&&nv<=32);
    assert(atoi(argv[5])==256);
    int h,k,n,s,m,slot,integer,trials,reps,ix=0;
    puts("case,k,n,segment,effective,mode,integer,source,lowhalf,host,high,subnormal,ulp1,sign,peak");
    while(fscanf(p,"%d %d %d %d %d %d %d %d %d",&h,&k,&n,&s,&m,&slot,&integer,&trials,&reps)==9){
        H rec[35*2048];assert(n<=2048&&k<=512);
        assert(fread(rec,2,(3+nv)*n,f)==(3+nv)*n);seed=365+ix++;
        if(h!=1||m==11)continue;
        assert(k%4==0);
        H a[512],*b=malloc(k*n*2);assert(b);
        for(int i=0;i<k;i++)a[i]=nextWord(m,0,i);
        for(int i=0;i<k*n;i++)b[i]=nextWord(m,1,i);
        int errors[3]={},sub=0,high=0,sign=0,one=0;
        float peak=0;
        for(int j=0;j<n;j++){
            H c=nextWord(m,2,j);if(!s)c=0;
            float lin=0;H u[64]={};
            for(int t=0;t<256 && t+s*256<k;t+=4){
                int start=s*256+t;
                u[t/4]=dot4(a+start,b+k*j+start);
                if(t<128)lin+=u[t/4];
            }
            for(int d=1;d<32;d*=2)for(int y=0;y<64;y+=2*d)
                u[y]=(H)((float)u[y+d]+u[y]);
            H expected[]={(H)((float)u[32]+u[0]),u[0],trim(lin)};
            sub+=fabsf(lin)<0x1p-14f&&lin!=0;
            high+=u[32]!=0;
            H actual=rec[3*n+j];
            for(int i=0;i<3;i++){
                H result=(H)((float)expected[i]+c);
                errors[i]+=bits(result)!=bits(actual);
                if(i==0){
                    float diff=fabsf((float)result-actual);
                    assert(isfinite(actual)&&isfinite(result));
                    if(diff>peak)peak=diff;
                    sign+=((bits(result)^bits(actual))&32768)!=0;
                    one+=abs((int)bits(result)-bits(actual))==1;
                    assert(fwrite(&result,2,1,o)==1);
                }
            }
        }
        printf("%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%.9g\n",ix-1,k,n,s,k-256*s,m,integer,
               errors[0],errors[1],errors[2],high,sub,one,sign,peak);
        free(b);
    }
    assert(feof(p)&&fgetc(f)==EOF);fclose(f);fclose(p);assert(!fclose(o));
}
