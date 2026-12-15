// The loader and sequence configuration come from the existing study.
// Restore identical C for each observation and check deterministic readback.
static FILE *answers;
static NSData *cache[32][33];
static NSData *savedB[33], *measured[33];
static void capture(int h,int v,int t,int policy,int fl,int count) {
    int errors=0;
    for(int j=0;j<count;j++){
        const size_t begin=2*32000, span=2*m[j]*n[j], after=begin+span;
        const char *actual=a[j].contents;
        if(t==-2) {
            check(!memcmp(actual,initC[j].bytes,begin) &&
                !memcmp(actual+after,(const char*)initC[j].bytes+after,2*W-after),@"guard");
            check(!memcmp(b[j].contents,savedB[j].bytes,2*W),@"right changed");
            measured[j]=[NSData dataWithBytes:actual+begin length:span];
            check(fwrite(actual+begin,1,span,answers)==span,@"output failed");
            if(v==0)res[j]=measured[j];
            const uint16_t *r=res[j].bytes, *got=measured[j].bytes;
            for(int k=0;k<m[j]*n[j];k++)errors+=r[k]!=got[k];
        }else {
            check(!memcmp(actual+begin,cache[v][j].bytes,span),@"unstable output");
        }
    }
    if(t==-2) {
        fprintf(stderr,"checked,%d,%d,%d,%d,%d,%d\n",h,fl,policy,v,count,errors);
        for(int j=0;j<count;j++)cache[v][j]=measured[j];
    }
}
