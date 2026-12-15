#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>

static void inputs_and_model(const char *shape,unsigned unused,unsigned n,uint32_t *a,uint32_t *out){
    int threshold = !strcmp(shape,"prefix"), two = strcmp(shape,"one") != 0;
    uint32_t seed=0x5ffca41u;
    assert(n%64==0);
    for(unsigned i=0;i<n;i++){
        unsigned lane=i%64, group=i/64;
        seed=seed*1664525u+1013904223u;
        unsigned val=seed>>26;
        switch(group%12){
            case 0:val=0;break;
            case 1:val=255;break;
            case 2:val=lane;break;
            case 3:val=lane%32;break;
            case 4:val=lane<32?255:31;break;
            case 5:val=lane>=32?255:32;break;
            case 6:val=(lane==31 || lane==32)?1:0;break;
            case 7:val=(lane==63)?63:255;break;
            case 8:val=(lane==group%64)?1:0;break;
            case 9:val&=3;break;
            case 10:val&=15;break;
        }
        a[i]=val;out[i]=0;
    }
    for(unsigned group=0;group<n;group+=64){
        for(unsigned iteration=0;iteration<64;iteration++){
            uint64_t exec=0;
            for(unsigned j=0;j<64;j++){
                unsigned v=a[group+j];
                if(threshold?iteration<v:iteration==v) exec|=UINT64_C(1)<<j;
            }
            if(!exec)continue;
            if(!strcmp(shape,"branch")){
                uint32_t lo=exec,hi=exec>>32;
                for(unsigned j=0;j<64;j++)
                    out[group+j]=((out[group+j]*33u+lo)*33u+hi)+a[group+40];
                continue;
            }
            unsigned first=__builtin_ctzll(exec);
            uint32_t word=__builtin_popcountll(exec)+(first<<8)+(two?((first^53u)<<16):0);
            for(unsigned j=0;j<64;j++)if((exec>>j)&1)out[group+j]=word;
        }
        for(unsigned j=0;j<64;j++)out[group+j]^=j;
    }
}
