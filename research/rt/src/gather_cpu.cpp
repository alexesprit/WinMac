// Generate bounded inputs and evaluate the isolated AIR arithmetic on the host.
// CPU lookup uses a separate memory layout calculation and clamping.
#include <algorithm>
#include <cmath>
#include <fenv.h>
#include <cstdint>
#include <cstring>
#include <cassert>
#include <cstdio>
#include <vector>
#include <string>
#include <set>
using F4 = float __attribute__((ext_vector_type(4)));
constexpr unsigned X=32, Volume=X*X*X, fields=16;
static _Float16 tex[5][Volume][4];
static bool linear;
static std::set<unsigned> seen;
extern "C" void one(unsigned,float*,uint32_t*,void*,void*);
extern "C" float host_fma(float x,float y,float z){return std::fma(x,y,z);}
extern "C" float host_sqrt(float x){return std::sqrt(x);}
extern "C" float host_sat(float x){return std::fmin(1.f,std::fmax(x,0.f));}
extern "C" float host_max(float x,float y){return std::fmax(x,y);}
static F4 point(unsigned slot,int x,int y,int z) {
    auto clamp=[](int q){return std::clamp(q,0,int(X-1));};
    unsigned i=clamp(x)+X*(clamp(y)+X*clamp(z));
    if(!slot) seen.insert(i);
    F4 ans;
    for(int j=0;j<4;j++) ans[j]=(float)tex[slot][i][j];
    return ans;
}
extern "C" F4 lookup(unsigned slot,float x,float y,float z) {
    assert(slot<5 && std::isfinite(x+y+z));
    x*=X;y*=X;z*=X;
    if(!linear) return point(slot,floorf(x),floorf(y),floorf(z));
    // Positions for this distribution fall exactly between sample centers.
    assert(roundf(x)==x && roundf(y)==y && roundf(z)==z);
    F4 sum={};
    for(int dx=-1;dx<=0;dx++)for(int dy=-1;dy<=0;dy++)for(int dz=-1;dz<=0;dz++)
        sum+=point(slot,int(x)+dx,int(y)+dy,int(z)+dz);
    return sum*0.125f;
}
static uint32_t rnd(uint32_t x){
    x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;return x^(x>>16);
}
static float unit(unsigned x){return (rnd(x)&1023)*0x1p-10f;}
static float bits(uint32_t w){float f;memcpy(&f,&w,4);return f;}
static void save(const std::string &name,const void *mem,size_t bytes){
    FILE *f=fopen(name.c_str(),"wb");assert(f);
    size_t n=fwrite(mem,1,bytes,f);assert(n==bytes);fclose(f);
}
int main(int argc,char**argv){
    assert(argc==3 || (argc==4 && !strcmp(argv[3],"ftz")));const std::string dir=std::string(argv[1])+"/";
    unsigned N=std::stoul(argv[2]);
    assert(N && N%32==0 && N<=262144);
    std::vector<float> input(fields*N);
    std::vector<uint32_t> output(fields*N);
    for(unsigned s=0;s<5;s++)for(unsigned i=0;i<Volume;i++)for(unsigned ch=0;ch<4;ch++)
        tex[s][i][ch]=(_Float16)(unit(i+Volume*(ch+4*s))-.1875f);
    float table[2][1024];
    for(unsigned i=0;i<2048;i++)table[i/1024][i%1024]=.25f+.75f*unit(i*7+275);
    table[1][184/4]=.5f;table[1][188/4]=.625f;table[1][224/4]=1.f;
    save(dir+"tables.bin",table,sizeof table);
    save(dir+"textures.bin",tex,sizeof tex);
    printf("case,n,voxels,nonfinite,positive,split,exit\n");
    for(unsigned c=0;c<7;c++){
        linear=c==6;
        seen.clear();
        for(unsigned i=0;i<N;i++){
            float *p=&input[fields*i];
            for(unsigned j=0;j<16;j++)p[j]=.0625f+.875f*unit(37*i+j+8);
            unsigned ix=i%Volume;
            if(c==1 || c==3 || c==6)ix=rnd(i+225)%Volume;
            if(c==2)ix=12345;
            const float center=linear?0.f:.5f;
            p[12]=((ix%X)+center)/X;
            p[11]=((ix/X%X)+center)/X;
            float z=((ix/X/X)+center)/X;
            if(c==3){p[12]=p[12]*2.f-.5f;p[11]=p[11]*2.f-.5f;z+=1.f;}
            p[1]=1.f;p[8]=z*z;
            if(i&1)p[13]*=-1;
            if(i&2)p[14]*=-1;
            if(i&4)p[15]*=-1;
            if(c==4 || c==5){
                static const uint32_t edge[]={0,0x80000000,1,0x80000001,0x007fffff,0x807fffff,
                    0x00800000,0x80800000,0x3f800000,0xbf800000,0x3d800000,0x3f000000,
                    0x7f800000,0xff800000,0x7fc12345,0xffc32100,0x7f800001,0xff880010};
                for(int j:{2,3,4,6,7,13,14,15})p[j]=bits(edge[rnd(i*29+j)%(c==4?12:18)]);
            }
        }
        unsigned total[4]={};
        if(argc==4) assert(fesetenv(FE_DFL_DISABLE_DENORMS_ENV)==0);
        for(unsigned i=0;i<N;i++){
            one(fields*i,input.data(),output.data(),table[0],table[1]);
            for(int j=0;j<13;j++)total[0]+=!std::isfinite(bits(output[fields*i+j]));
            for(int j=0;j<3;j++)total[j+1]+=output[fields*i+13+j];
        }
        if(argc==4) assert(fesetenv(FE_DFL_ENV)==0);
        save(dir+std::to_string(c)+".bin",input.data(),input.size()*4);
        save(dir+"ref-"+std::to_string(c)+".bin",output.data(),output.size()*4);
        printf("%u,%u,%zu,%u,%u,%u,%u\n",c,N,seen.size(),total[0],total[1],total[2],total[3]);
    }
}
