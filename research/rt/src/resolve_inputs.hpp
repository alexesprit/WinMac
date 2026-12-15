// Standalone synthetic data for one 32x1x1 Resolve family. No captured resources.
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
            if(kind==11 || kind==12){buf[slot].resize(32768);continue;}
            if(kind==10){views[slot].resize(32768);continue;}
            assert(kind==2 || kind==4098);
            Image &im=tex[slot];im.kind=kind;
            im.w=128;im.h=64;im.d=1;
            V val={};
            if(slot==286)val={word(-2.f),0,0,0};
            if(slot==294)val={word(2.f),word(3.f),word(4.f),word(5.f)};
            im.data.assign(im.w*im.h,val);
        }
        fclose(f);
        for(auto &[i,data]:views)buf.at(999).at(i)=0x80000000;
        views.at(279).at(0)=8192;
        for(U i=0;i<8192;i++){
            views.at(284)[i]=(i%128)|((i/128)<<16);
            views.at(278).at(i*3+2)=0x80000000;
        }
        buf.at(68).at(1808/4)=1;
        if(mode>=1 && mode<=4){
            if(mode==1 || mode==4)views.at(279).at(0)=8179;
            for(U i=0;i<8192;i++){
                U j=(i*73+11)&8191;
                views.at(284)[i]=(j%128)|((j/128)<<16);
                if((mode==2 || mode==4) && i%5<2)tex.at(286).data[j][0]=word(0.f);
                if((mode==3 || mode==4) && i%3==0)views.at(278).at(i*3+2)=0;
            }
        }
        if(mode==90)views.at(284)[1]=views.at(284)[0];
        if(mode==91)views.at(283)[0]=~0u;
        if(mode==92)buf.at(68).at(1808/4)=0;
    }
};
}
