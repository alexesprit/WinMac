// Independent finite-output check of complete disjoint schedules.
int main(int argc,char **argv){
    assert(argc==4);
    FILE *p=fopen(argv[1],"r"),*host=fopen(argv[2],"wb"),*source=fopen(argv[3],"wb");
    int h,k,n,segment,m,slot,integer,index=0;
    assert(p&&host&&source);
    while(fscanf(p,"%d %d %d %d %d %d %d",&h,&k,&n,&segment,&m,&slot,&integer)==7){
        assert(m==0&&segment==0&&integer==0&&n<=2048&&k%32==0&&k<=256);
        seed=365+index++;
        H a[256]={},*b=malloc(n*k*2);
        assert(b);
        for(int i=0;i<k;i++)a[i]=nextWord(m,0,i);
        for(int i=0;i<k*n;i++)b[i]=nextWord(m,1,i);
        for(int col=0;col<n;col++){
            H u[64]={};
            for(int off=0;off<k;off+=4){
                H w[4];
                for(int j=0;j<4;j++)w[j]=b[h==1?col*k+off+j:(off+j)*n+col];
                u[off/4]=dot4(a+off,w);
            }
            float sum=0;
            for(int j=0;j<32;j++)sum+=u[j];
            if(h==1){
                for(int step=1;step<64;step*=2)for(int i=0;i<64;i+=step*2)
                    u[i]=(H)((float)u[i+step]+u[i]);
            }else{
                for(int step=32;step;step/=2)for(int i=0;i<step;i++)
                    u[i]=(H)((float)u[i+step]+u[i]);
            }
            H lhs=(H)((float)(h==1?trim(sum):u[0])+0.0f);
            H rhs=(H)((float)u[0]+0.0f);
            assert(fwrite(&lhs,2,1,host)==1&&fwrite(&rhs,2,1,source)==1);
        }
        free(b);
    }
    assert(feof(p)&&index==89);fclose(p);
    assert(!fclose(host)&&!fclose(source));
}
