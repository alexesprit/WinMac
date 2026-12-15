// Bounded CPU address interpreter for the retained FP16 matrix graphs.
// Uses symbolic half tags instead of arithmetic. This is NOT a numerical oracle.
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t U;
static U M,K,N,sl,fl,slot,params[8],gx,gy;
static U extra_a,extra_b,far_a,far_b;
static U writes[32768],readC[32768],next_phase,groups,staged,loads,stores,terms,commit;
static U lds[WORDS],last_store[WORDS],last_read[WORDS];
static U cur_thread,reason_tag,cur_phase;
static void fail(const char *why){
    fprintf(stderr,"check=%s group=%u,%u thread=%u phase=%u at=%u\n",
        why,gx,gy,cur_thread,cur_phase,reason_tag);
    exit(2);
}
#define test(ok,why) do{if(!(ok))fail(why);}while(0)
static inline U lread(U i){
    test(i<WORDS,"lds read extent");
    test(last_store[i]!=0,"uninitialized LDS");
    test(last_store[i]<cur_phase,"LDS RAW within phase");
    last_read[i]=cur_phase;loads++;
    return lds[i];
}
static inline void lwrite(U i,U v){
    test(i<WORDS,"lds write extent");
    test(last_store[i]<cur_phase&&last_read[i]<cur_phase,"LDS WAW or WAR within phase");
    last_store[i]=cur_phase;lds[i]=v;stores++;
}
static inline U field(U h,U off,U c,U mask){
    test(!(off&3)&&(mask&(1u<<c)),"raw field");
    U i=off/4+c;
    if(h==3){
        test(i<8,"constant extent");
        return params[i];
    }
    test(h==5&&i>=slot&&i<slot+3,"view flags");
    return (fl?0u:0x80000000u)|2*WIDTH;
}
static inline U load_tag(U h,U index,U c){
    test(h<3,"typed slot");
    if(c>=WIDTH)return 0;
    U word=index*WIDTH+c;
    test(index<262144/WIDTH,"backing extent");
    if(h==ASLOT){
        test(word>=64&&word<32000,"A read outside physical slice");
        if(word-64>=M*K){extra_a++;U dist=word-64-M*K+1;if(dist>far_a)far_a=dist;return 0x8000;}
        return word-64+1;
    }
    if(h==BSLOT){
        test(word>=96,"B read before base");
        if(word-96>=K*N){extra_b++;U dist=word-96-K*N+1;if(dist>far_b)far_b=dist;return 0x8000;}
        return (word-96+1)|0x8000;
    }
    test(h==CSLOT&&word>=32000&&word-32000<M*N,"C read");
    test(!readC[word-32000]++,"multiple C reads");
    return word-32000+1;
}
static inline void write_tag(U h,U index,U c,U v){
    if(c>=WIDTH)return;
    U word=index*WIDTH+c;
    test(h==CSLOT&&index<262144/WIDTH&&word>=32000&&word-32000<M*N,"C write");
    test((v&65535)==word-32000+1,"store source");
    test(!writes[word-32000]++,"output collision");
}
typedef struct { U count,idx,err; } Track;
typedef struct { U pc,from,steps; U value[VALUES]; unsigned char tainted[VALUES]; Track dst[16]; } Lane;
static Lane lanes[TX*TY];
static inline void note(Track *s,U a,U b){
    U k=s->count++;
    if(!a||a>32767||b<=32768||b>65535){s->err|=1;return;}
    a--;b-=32769;
    if(a%K!=k||b/N!=k)s->err|=2;
    U addr=(a/K)*N+b%N;
    if(!k)s->idx=addr;
    if(s->idx!=addr)s->err|=4;
    if(addr>=M*N)s->err|=8;
    terms++;
}
static inline U tail(Track *s,U c,U token,U which){
    if(s->err)fprintf(stderr,"error_bits=%u output=%u want=%u K_seen=%u\n",s->err,c,s->idx+1,s->count);
    test(!s->err,"K order or operand");
    test(s->count==K,"incomplete dot");
    test(s->idx+1==c,"C source");
    test(token==which+1,"feedback tag");
    commit+=K;
    return c;
}
static inline U shl(U x,U y){test(y<32,"shift");return x<<y;}
static inline U shr(U x,U y){test(y<32,"shift");return x>>y;}
static inline U sar(U x,U y){test(y<32,"shift");return (U)(((int32_t)x)>>y);}
static U advance(Lane *s,U px,U py);
int main(void){
    puts("m,k,n,flags,slot,groups,phases,loads,stores,all_active_terms,checked_mac,words,extra_a,extra_b,far_a,far_b");
    while(scanf("%u %u %u %u %u %u",&M,&K,&N,&sl,&fl,&slot)==6){
        U p[]={4000,8,12,0,M,K,N,sl};memcpy(params,p,32);
        test(M&&K&&N&&sl==0&&K<=256&&K%8==0&&M*K<32768&&N*K<32768&&M*N<32768,"domain");
        memset(writes,0,sizeof(writes));memset(readC,0,sizeof(readC));
        extra_a=extra_b=far_a=far_b=0;
        groups=staged=loads=stores=terms=commit=0;
        for(gx=0;gx*TX*4<M;gx++)for(gy=0;gy*TY*4<N;gy++){
            groups++;
            memset(lanes,0,sizeof(lanes));memset(last_store,0,sizeof(last_store));memset(last_read,0,sizeof(last_read));
            for(cur_phase=1;;cur_phase++){
                test(cur_phase<128,"phase limit");
                for(cur_thread=0;cur_thread<TX*TY;cur_thread++){
                    U result=advance(&lanes[cur_thread],cur_thread%TX,cur_thread/TX);
                    if(!cur_thread)next_phase=result;
                    test(next_phase==result,"nonuniform barrier");
                }
                if(!next_phase)break;
                staged++;
            }
        }
        for(U i=0;i<M*N;i++)test(writes[i]==1&&readC[i]==1,"incomplete output");
        test(commit==M*N*K,"total product count");
        printf("%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",
            M,K,N,fl,slot,groups,staged,loads,stores,terms,commit,M*N,extra_a,extra_b,far_a,far_b);
        fflush(stdout);
    }
    return ferror(stdin)||!feof(stdin);
}
