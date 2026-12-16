// Search finite 32-lane models. bit i means half rounding at that depth.
// The input generator above comes verbatim from matrix_vector_host.inc.
static int bad[120][32],highest[120][32],orders[120][5],num;
static int total,serial,seen[5],order[5];
static void gen(int depth){
    if(depth==5){memcpy(orders[num++],order,sizeof(order));return;}
    for(int i=0;i<5;i++)if(!seen[i]){
        order[depth]=i;seen[i]=1;gen(depth+1);seen[i]=0;
    }
}
static inline H dot4(H *a,H *b){
    H p=(H)((float)a[1]*b[1]),q=(H)((float)a[3]*b[3]);
    H l=(H)((float)a[0]*b[0]+p),r=(H)((float)a[2]*b[2]+q);
    return (H)((float)l+r);
}
static void evaluate(H *a,H *b,H c,H actual,H control){
    float x[32],lin=0;
    for(unsigned i=0;i<32;i++){x[i]=dot4(a+4*i,b+4*i);lin+=x[i];}
    assert(bits((H)((float)(H)lin+c))==bits(control));
    serial+=bits(control)!=bits(actual);total++;
    for(int r=0;r<120;r++){
        float u[32];int v[32];
        for(int k=0;k<32;k++){
            int z=0;
            for(int j=0;j<5;j++)if(k&(1<<j))z|=1<<orders[r][j];
            v[k]=z;
        }
        for(unsigned mask=0;mask<16;mask++){
            for(int i=0;i<32;i++)u[i]=x[v[i]];
            for(int j=0;j<5;j++)for(int i=0;i<(16>>j);i++){
                float t=u[i*2]+u[i*2+1];
                u[i]=((mask>>j)&1)?(float)(H)t:t;
            }
            H out=(H)((float)(H)u[0]+c);
            bad[r][mask]+=bits(out)!=bits(actual);
        }
    }
}
int main(int argc,char **argv){
    assert(argc>=3&&(argc%2));gen(0);assert(num==120);
    for(int it=1;it<argc;it+=2){
        FILE *p=fopen(argv[it],"r"),*f=fopen(argv[it+1],"rb");assert(f&&p);
        int h,k,n,s,m,slot,integer,trials,reps,ix=0;
        while(fscanf(p,"%d %d %d %d %d %d %d %d %d",&h,&k,&n,&s,&m,&slot,&integer,&trials,&reps)==9){
            H rec[5*2048];assert(n<=2048&&k<=512&&k>=256&&trials==0);
            assert(fread(rec,2,5*n,f)==5*n);seed=365+ix++;
            if(h!=1||(m!=0&&m!=10))continue;
            H a[512],*b=malloc(k*n*2);assert(b);
            for(int i=0;i<k;i++)a[i]=nextWord(m,0,i);
            for(int i=0;i<k*n;i++)b[i]=nextWord(m,1,i);
            for(int j=0;j<n;j++){
                H c=nextWord(m,2,j);
                evaluate(a+s*256,b+k*j+s*256,s?c:0,rec[3*n+j],rec[n+j]);
            }
            free(b);
        }
        assert(feof(p)&&fgetc(f)==EOF);fclose(f);fclose(p);
    }
    puts("id,order,half_mask,words,errors,serial");
    for(int r=0;r<num;r++)for(int m=0;m<16;m++){
        printf("%d,",r);
        for(int i=0;i<5;i++)printf("%d",1<<orders[r][i]),putchar(i==4?',':' ');
        printf("%d,%d,%d,%d\n",m,total,bad[r][m],serial);
    }
}
