// Oracle for nearest-even narrowing. The arithmetic oracle canonicalizes the
// half load NaNs and any invalid operation, preserving signed finite zeros.
static uint32_t rne(uint32_t w){
    uint32_t sign=(w>>16)&0x8000,a=w&0x7fffffff;
    if(a>0x7f800000)return sign|0x7e00|((a>>13)&511);
    if(a>=0x477ff000)return sign|0x7c00;
    if(a<=0x33000000)return sign;
    if(a>=0x38800000){
        uint32_t rounded=a+0xfff+((a>>13)&1);
        return sign|((rounded-0x38000000)>>13);
    }
    unsigned shift=126-(a>>23);
    uint32_t m=0x800000|(a&0x7fffff);
    return sign|((m+((1u<<(shift-1))-1)+((m>>shift)&1))>>shift);
}
static float decoded[65536];
static void prepare(void){
    for(uint32_t x=0;x<65536;x++){
        uint32_t sign=(x&32768)<<16;
        unsigned e=(x>>10)&31,m=x&1023;
        uint32_t w=e==31?(m?0x7fc00000:sign|0x7f800000):e?sign|((e+112)<<23)|(m<<13):sign;
        decoded[x]=(!e && m)?(sign?-(float)m:(float)m)*0x1p-24f:value(w);
        uint32_t back=rne(asword(decoded[x]));
        assert(back==((x&32767)>31744?32256:x));
    }
}
enum Kind { ADD, SUBTRACT, MUL, NEGADD, RAW };
static uint32_t producer(uint32_t w,enum Kind kind){
    if(kind==RAW)return w;
    float a=decoded[w&65535],b=decoded[w>>16];
    float r=kind==MUL?a*b:kind==SUBTRACT?a-b:a+b;
    uint32_t z=asword(r);
    if((z&0x7fffffff)>0x7f800000)z=0x7fc00000;
    return kind==NEGADD?z^0x80000000:z;
}
static void compare(uint32_t offset,const uint32_t *x,const uint32_t *fixed,
                    const uint32_t *bare,const uint32_t *observed,unsigned count,
                    enum Kind kind,uint64_t guard,double us){
    uint32_t mismatch=0,dif=0,orig=0,fast=0,fp=0,nan=0,noncanon=0;
    uint32_t first[4]={0};
    for(unsigned k=0;k<count;k++){
        uint32_t w=x[k],z=producer(w,kind),expected=rne(z);
        assert(w==offset+k);
        fp+=z!=observed[k];
        nan+=((observed[k]&0x7fffffff)>0x7f800000);
        noncanon+=((observed[k]&0x7fffffff)>0x7f800000 && observed[k]!=0x7fc00000);
        orig+=fixed[k]!=expected;
        fast+=bare[k]!=expected;
        dif+=fixed[k]!=bare[k];
        if(z!=observed[k] || fixed[k]!=expected || bare[k]!=expected){
            if(!mismatch){
                first[0]=w;first[1]=fixed[k];first[2]=bare[k];first[3]=observed[k];
            }
            mismatch++;
        }
    }
    printf("%08x,%08x,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%08x,%08x,%08x,%08x,%.4f\n",
        offset,offset+count-1,count,orig,fast,fp,dif,nan,noncanon,mismatch,
        (unsigned long long)guard,first[0],first[1],first[2],first[3],us);
}
