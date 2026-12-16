// Retained procedures run against actual MTLBuffer objects in the fixture.
struct admission {
    struct shared_entry entries[4];
    uint32_t flags[4],kind,gx,gy,test;
};
_Static_assert(sizeof(struct admission)==128,"checked Metal layout");
static struct admission proof[33];
static id<MTLBuffer> routes;
static void prepare_proof(int h,int j,struct admission *value){
    struct shared_args root={{0},types[j].gpuAddress};
    NSMutableArray *resources=[NSMutableArray array];
    BOOL shared=NO;
    const char *reject=shared_snapshot(heap[j],&root,value->entries,value->flags,resources,&shared,h);
    if(reject)fprintf(stderr,"resource refusal %s\n",reject);
    // This study's shared buffers remain live and are independent except
    // for the known same starting address of two slots. Fail the experiment
    // if the fixture does not meet that stated prerequisite.
    check(!reject&&shared,@"host fixture rejected");
    value->kind=h;
    value->gx=1;
    value->gy=h?1:(n[j]+63)/64;
    value->test=0;
}
static int probe_code(const char *variant,int j){
    if(!strcmp(variant,"sgx08"))return j%5+1;
    if(!strcmp(variant,"sgm08")&&j%3==0)return j/3%5+1;
    return 0;
}
static void evidence(int h,int v,int t,int length) {
    uint32_t *p=routes.contents;
    int tally[6]={};
    for(int j=0;j<length;j++){
        int code=probe_code(names[v],j);
        check(p[4*j+0]==(code?proof[j].gx:0)&&p[4*j+1]==proof[j].gy&&
              p[4*j+2]==1&&p[4*j+3]==code,@"indirect dimensions or reason");
        tally[code]++;
    }
    if(t==-2)fprintf(stderr,"decisions,%d,%s,%d,%d,%d,%d,%d,%d\n",h,names[v],
        tally[0],tally[1],tally[2],tally[3],tally[4],tally[5]);
}
