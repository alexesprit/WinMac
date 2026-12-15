// Deterministic test bindings, independent of any captured game data.
// One classification entry per group, group width 8, height 4. 32 groups per row.
#pragma once
#include <array>
#include <map>
#include <vector>
#include <cmath>
#include <cstring>
#include <cstdint>
#include <string>
#include <cstdio>
#include <cassert>
namespace Fixture {
using U=uint32_t;
using V=std::array<U,4>;
inline U word(float f){ U u; memcpy(&u,&f,4);return u; }
inline float number(U u){float f;memcpy(&f,&u,4);return f;}
struct Image {
    U kind=0,w=0,h=0,d=0;
    std::vector<V> data;
    U address(U x,U y,U z) const {
        assert(x<w && y<h && z<d);return x+w*(y+z*h);
    }
};
struct Inputs {
    std::map<U,Image> tex;
    std::map<U,std::vector<U>> buf;
    U root[8]={0,0,0,0,32*16,32*272,32*528,32*784};
    std::vector<U> classes;
    unsigned variant;
    Inputs(const std::string& layout,U mode):variant(mode) {
        FILE *f=fopen(layout.c_str(),"r");assert(f);
        U slot,kind;
        while(fscanf(f,"%u%u",&slot,&kind)==2) {
            if(kind==11) {buf[slot].resize(8192);continue;}
            if(slot==273){
                assert(kind==10);
                for(U i=0;i<1024;i++)classes.push_back((i%32)|((i/32)<<8));
                continue;
            }
            Image &im=tex[slot];im.kind=kind;
            bool out=kind>=4096;
            im.w=im.h=16;im.d=1;
            if(kind==1)im.h=1;
            if(kind==4)im.d=16;
            if(kind==7)im.d=4;
            if(slot==277){im.w=258;im.h=129;}
            if(slot==87 || slot==91 || slot==69 || slot==278)im.w=im.h=64;
            if(slot==280 || kind==4098){im.w=256;im.h=128;}
            if(kind==4100){im.w=86;im.h=43;im.d=72;}
            im.data.resize(im.w*im.h*im.d);
            for(U z=0;z<im.d;z++)for(U y=0;y<im.h;y++)for(U x=0;x<im.w;x++){
                V &p=im.data[im.address(x,y,z)];
                for(U c=0;c<4;c++)p[c]=word(out ? 0.25f+(c+slot%7)/32.f : (1+((slot+c)%7))/16.f);
                // The 3 by 3 max must have exactly one owner per volume column.
                if(slot==277){p[0]=word(float((x+y)%4));p[1]=word(0.25f+(x%3+3*(y%3))/32.f);}
            }
        }
        fclose(f);
        assert(buf.size()==11 && tex.size()==40 && classes.size()==1024);
        if(mode>=2 && mode<=5){
            U seed=mode==2?1:mode==3?7:mode==4?13:9;
            for(auto &[i,vals]:buf)for(U j=0;j<vals.size()*4;j+=4){
                if((i==117 && ((j>=2412 && j<=2424) || j==1200)) ||
                   (i==24 && (j==592 || j==596))) continue;
                U x=(seed*769+i*991+j*29)*0x7feb352du;
                x=(x^(x>>16))*0x846ca68bu;
                vals[j/4]=word(seed==1?0.25f:float(1+((x>>16)&15))/32.f);
            }
            for(U j=0;j<3;j++){
                buf.at(117)[2480/4+j]=8;
                buf.at(117)[2448/4+j]=word(8);
            }
            buf.at(292)[200/4]=word(mode==2?-1:mode==3?-16:mode==4?-32:-8);
            if(mode==3 || mode==5) {
                buf.at(291)[60/4]=1;
                buf.at(117)[2568/4]=word(4);
                buf.at(117)[992/4]=word(-0.25f);
                buf.at(117)[1000/4]=word(1);
                buf.at(117)[2848/4]=word(1.5f);
            }
        }
        buf[999].resize(8192);buf[999][273]=0x80000000u;
        // Legal synthetic dimensions, zero tile list start, finite normalization.
        buf.at(25)[900/4]=64;buf.at(25)[904/4]=64;
        buf.at(24)[576/4]=word(1);
        buf.at(117)[1048/4]=word(mode?0.5f:1.25f);
        buf.at(116)[8/4]=buf.at(116)[12/4]=word(mode>=2 && mode<=5?0.03125f:8.f);
    }
};
}
