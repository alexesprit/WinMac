// One measured command buffer for the retained 89-vector ordering.
// All views are independent. The retained schedule has no resource identities.
typedef struct {
    id<MTLBuffer> cfg,heap,flags,res[3];
    id<MTLTexture> tex[3];
    NSData *keep[3],*result[32];
    int h,n,slot,start;
} Sample;
static Sample cases[89];
@CONFIGURE@
    Sample *q=&cases[index];
    for(int i=0;i<3;i++){
        q->res[i]=res[i];q->tex[i]=tex[i];q->keep[i]=keep[i];
    }
    q->cfg=cfg;q->heap=heap;q->flags=flags;
    q->h=h;q->n=n;q->slot=slot;q->start=off[2]*2+768;
}
static void sample(int t,int v,int count,int policy){
    for(int j=0;j<count;j++){
        Sample *q=&cases[j];
        memcpy(q->res[2].contents,q->keep[2].bytes,q->res[2].length);
    }
    id<MTLCommandBuffer> cb=[queue commandBuffer];
    id<MTLComputeCommandEncoder> enc=[cb computeCommandEncoder];
    int last=-1;
    for(int j=0;j<count;j++){
        Sample *q=&cases[j];int h=q->h,n=q->n,slot=q->slot;
        id<MTLBuffer> heap=q->heap,flags=q->flags,cfg=q->cfg;
        if(policy&&j)[enc memoryBarrierWithScope:(MTLBarrierScopeTextures|MTLBarrierScopeBuffers)];
        if(h!=last)[enc setComputePipelineState:ps[h][v]];
        last=h;
@ENCODE@
        [enc dispatchThreadgroups:MTLSizeMake(n/16,1,1) threadsPerThreadgroup:dims(h)];
    }
    [enc endEncoding];[cb commit];[cb waitUntilCompleted];
    check(cb.status==MTLCommandBufferStatusCompleted,cb.error);
    for(int j=0;j<count;j++){
        Sample *q=&cases[j];int n=q->n,start=q->start,end=start+2*n;
        if(t==-2||t==0){
            for(int i=0;i<2;i++)assert(!memcmp(q->res[i].contents,q->keep[i].bytes,q->res[i].length));
        }
        const char *c=q->res[2].contents,*old=q->keep[2].bytes;
        assert(!memcmp(c,old,start)&&!memcmp(c+end,old+end,q->res[2].length-end));
        if(t==-2){
            q->result[v]=[NSData dataWithBytes:c+start length:2*n];
            assert(fwrite(c+start,2,n,record)==n);
        }else assert(!memcmp(c+start,q->result[v].bytes,2*n));
    }
    printf("%d,%d,%s,%.5f\n",t,v,names[v],(cb.GPUEndTime-cb.GPUStartTime)*1e6);
}
int main(int argc,char**argv){@autoreleasepool{
    int trials=atoi(argv[1]),policy=atoi(argv[2]),reverse=atoi(argv[3]),count=0;
    nv=argc-4;assert(nv>=2&&nv<=32&&nv%2==0&&trials%nv==0);
    dev=MTLCreateSystemDefaultDevice();queue=[dev newCommandQueue];check(queue&&dev,@"M5 Pro");
    fprintf(stderr,"%s\n",dev.name.UTF8String);
    record=fopen("actual.bin","wx");assert(record);
    int h,k,n,s,m,slot,flag;
    while(scanf("%d %d %d %d %d %d %d",&h,&k,&n,&s,&m,&slot,&flag)==7){
        assert(count<89&&s==0&&n%16==0&&k%32==0);
        experiment(count++,h,k,n,s,m,slot,flag,0,1);
    }
    assert(feof(stdin)&&count>0);
    setlinebuf(stdout);puts("t,id,name,us");
    for(int v=0;v<nv;v++){
        names[v]=argv[v+4];
        for(int h0=0;h0<3;h0++)load(h0,v);
        sample(-2,v,count,policy);
    }
    for(int i=0;i<nv;i++)sample(-1,i,count,policy);
    for(int t=0;t<trials;t++)for(int i=0;i<nv;i++){@autoreleasepool{
        int offset=(i%2)?(i+1)/2:nv-i/2;
        int v=(offset+t)%nv;
        sample(t,reverse?nv-1-v:v,count,policy);
    }}
    assert(!fclose(record));
}}
