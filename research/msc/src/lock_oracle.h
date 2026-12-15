#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>

static uint32_t hash_step(uint32_t value,unsigned k,unsigned j) {
    return 33u*value+k+j+1;
}
static void inputs_and_model(const char *shape,unsigned sites,unsigned n,uint32_t *a,uint32_t *expected){
    uint32_t seed=0x10048;
    assert(n%64==0);
    for(unsigned b=0;b<n;b+=64){
        unsigned char member[64]={0};
        for(unsigned lane=0;lane<64;lane++){
            seed=1664525u*seed+1013904223u;
            uint32_t x=seed>>26;
            switch((b/64)%8){
              case 0:x=255;break;
              case 1:x=(seed&7u)?255:x;break;
              case 2:x=lane;break;
              case 3:if(lane<32)x=255;break;
              case 4:if(lane>=32)x=255;break;
              case 5:x&=7;break;
              case 6:x=(b/64)&63;break;
              default:break;
            }
            a[b+lane]=x;
            if(x<64)member[x]=1;
        }
        if(!strcmp(shape,"exec")){
            for(unsigned lane=0;lane<64;lane++){
                uint32_t h=0;
                for(unsigned k=0;k<64;k++){
                    for(unsigned j=0;j<sites;j++){
                        if((a[b+lane]^((j*13+9)&63))==k)h=hash_step(h,k,j);
                    }
                }
                expected[b+lane]=h^lane;
            }
            continue;
        }
        uint32_t h=0;
        for(unsigned k=0;k<64;k++){
            for(unsigned j=0;j<sites;j++){
                int hit=member[k^((j*13+9)&63)];
                if(!strcmp(shape,"diamond")){
                    if(!hit)continue;
                    h=hash_step(h,k,j);
                    if(!member[k^(((j+7)*13+9)&63)])h=hash_step(h,k,j+7);
                }else if(hit!=(j&1))h=hash_step(h,k,j);
            }
            if(!strcmp(shape,"force")&&member[k])h+=32;
        }
        for(uint32_t lane=0;lane<64;lane++)expected[b+lane]=h^lane;
    }
}
