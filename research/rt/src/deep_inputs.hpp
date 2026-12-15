// Resolve, synthetic deep-path exploration. Only the host simulator may access
// configurations that have not yet passed its address and control-flow checks.
#pragma once
#include "resolve_types.hpp"
namespace Fixture {
struct Inputs {
    std::map<U,Image> tex;
    std::map<U,std::vector<U>> buf,views;
    U root[8]={0,0,0,0,32*16,32*272,0,4};
    unsigned variant;
    Inputs(const std::string& layout,U mode):variant(mode){
        FILE *f=fopen(layout.c_str(),"r");assert(f);
        U slot,kind;
        while(fscanf(f,"%u%u",&slot,&kind)==2){
            if(kind==11){buf[slot].resize(32768);continue;}
            if(kind==4106)continue; // Unmodeled writes are always a CPU admission failure.
            if(kind==10){views[slot].resize(32768);continue;}
            Image &im=tex[slot];im.kind=kind;
            im.w=kind==1?4096:128;im.h=kind==1?1:64;im.d=1;
            if(kind==7)im.d=4;
            if(kind==4)im.w=im.h=im.d=16;
            if(kind==5){im.w=im.h=8;im.d=6;}
            V val={};
            if(slot==286)val={word(-2.f),0,0,0};
            if(slot==294)val={word(2.f),word(3.f),word(4.f),word(5.f)};
            im.data.assign(im.w*im.h*im.d,val);
        }
        fclose(f);
        for(auto &[i,data]:views)buf.at(999).at(i)=0x80000000;
        views.at(279).at(0)=8192;
        for(U i=0;i<8192;i++){
            views.at(284)[i]=(i%128)|((i/128)<<16);
            views.at(278).at(i*3+2)=0x80000000;
        }
        if(mode==0)buf.at(68).at(1808/4)=1;
        for(U i=300;i<304;i++){
            buf[i].resize(32768);
            buf.at(999).at(i)=1;
        }
        for(U i=0;i<3;i++)buf.at(52).at(3+i)=300+i;
        if(mode>=2){
            views[302].resize(32768);buf[999][302]=0x80000000;
        }
        if(const char *path=getenv("DEEP_CFG")){
            FILE *stream=fopen(path,"r");assert(stream);
            U op,j,off,value,n;
            while(fscanf(stream,"%u%u%u%u%u",&op,&j,&off,&value,&n)==5){
                assert(n>=1 && n<=32768);
                if(op==0 || op==1){
                    auto &v=op==0?buf.at(j):views.at(j);
                    for(U a=0;a<n;a++)v.at(off+a)=value;
                }else if(op==2){
                    auto &image=tex.at(j);assert(off<4 && image.kind<4096);
                    for(V &p:image.data)p[off]=value;
                }else if(op==3){
                    assert((j==0 || (j>=304 && j<315)) && !tex.count(j) && n==1);
                    Image im;im.kind=value;im.w=128;im.h=value==1?1:64;
                    im.d=value==7?4:value==5?6:1;
                    if(value==5)im.w=im.h=8;
                    im.data.resize(im.w*im.h*im.d);tex[j]=im;
                }else if(op==4){
                    assert(j>=304 && j<315 && !buf.count(j) && n==1);
                    buf[j].resize(32768);
                }else assert(false);
            }
            assert(feof(stream));fclose(stream);
        }
        // TUNING
    }
};
}
