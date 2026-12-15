// Synthetic only. Common descriptors for host model and both GPU paths.
#pragma once
#include "whole_data.hpp"
#include <algorithm>
using namespace Fixture;
struct ClassInputs {
    std::map<U,Image> tex;
    std::map<U,std::vector<U>> buf;
    U root[8]={0,0,0,0,32*16,32*272,32*528,32*784};
    std::vector<U> classes;
    U width,height,pattern,enabled;
    // A tuple of even bits is common to a pair of rows. The low bit is a
    // different surface addressed at 8x4 finer resolution.
    U groupClass(U x,U y) const {
        U n=0;
        switch(pattern){
          case 0:n=enabled;break;
          case 1:n=((x+3*(y/2))%16)*2+(y&1);break;
          case 2:n=((x/8)+(y/8)*4)*2+((x%8)/4);break;
          case 3:{
            U r=(x*13+y/2*23)%16;
            n=(r<10?18:r<13?2:r<15?16:0)+(U((x*5+y*7)%8==0));
            break;
          }
          case 4:n=(x<16?18:2)+(y>=16);break;
          case 5:n=(x==0&&y/2==0)?18:0;break;
          default:assert(false);
        }
        return n&enabled;
    }
    ClassInputs(U w,U h,U pattern,U enabled,U secondary):width(w),height(h),pattern(pattern),enabled(enabled) {
        assert(w&&h&&w<=32&&h<=32&&pattern<=5&&enabled<32&&secondary<2);
        for(auto i:{24,25,115,116,117,273,282,999})buf[i].resize(8192);
        for(auto i:{272,279,280})buf[999][i]=0x80000000U;
        classes.resize(2048);classes[0]=secondary;
        buf[117][432/4]=word(1.f/512);buf[117][436/4]=word(1.f/256);
        buf[117][2056/4]=word(4.f);
        buf[117][2416/4]=w;buf[117][2420/4]=h;
        buf[117][2796/4]=enabled;
        buf[116][8/4]=word(256.f);buf[116][12/4]=word(128.f);
        buf[273][24/4]=word(1.f);
        for(auto i:{62,101,107,111,274,275,276,277}){
            Image &im=tex[i];im.kind=2;im.d=1;
            im.w=i<200?32:256;im.h=i<200?16:128;
            im.data.resize(im.w*im.h);
            for(U y=0;y<im.h;y++)for(U x=0;x<im.w;x++){
                V &v=im.data[im.address(x,y,0)];
                if(i<200){
                    U bit=i==111?2:i==107?4:i==62?8:16;
                    v[0]=(groupClass(x,2*y)&bit)?word(0.25f):0x7f7fffffu;
                }
                if(i==274)v[0]=(x%8==7 && y%4==3 && (groupClass(x/8,y/4)&1))?word(1.f):0;
                if(i==276){
                    v[0]=word(float((x+y)%4));
                    v[1]=word(2.f+float((x%8)+8*(y%4))/32.f+float((x/8+y/4)%4));
                }
                if(i==277)v[0]=word(0.5f);
            }
        }
    }
};
struct ClassOutput {
    std::map<U,std::vector<U>> buf;
    explicit ClassOutput(U count){
        for(auto i:{278,281})buf[i].resize(32*8,0);
        for(auto i:{279,280})buf[i].resize(32*count,0xfeedfad5U);
    }
    void write(const std::string &name)const {
        for(auto &[slot,data]:buf){
            FILE *f=fopen((name+"-"+std::to_string(slot)+".bin").c_str(),"wb");assert(f);
            assert(fwrite(data.data(),4,data.size(),f)==data.size());assert(fclose(f)==0);
        }
    }
};
