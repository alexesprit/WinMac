// Seven independent programs, one global list partition. Preserve the
// original atomic classifier. Only change its sampled input textures.
#pragma once
struct ManyInputs: ClassInputs {
    U scenario;
    U groupClass(U x,U y) const {
        assert(x<32 && y<32);
        constexpr U labels[]={0,1,2,16,17,18,19};
        U i=x+(y/2)*32;
        U mixed=(i*173+47)%512;
        switch(scenario){
        case 0:return labels[(i*7)/512];
        case 1:return labels[(mixed*7)/512];
        case 2:return mixed<320?18:labels[(mixed-320)/32+((mixed-320)/32==5)];
        case 3:return i<320?18:labels[(i-320)/32+((i-320)/32==5)];
        case 4:return 18;
        case 5:return (i%16<7)?18:((i%16<13)?2:((i%16<15)?19:16));
        default:assert(false);
        }
    }
    explicit ManyInputs(U scenario):ClassInputs(32,32,0,31,0),scenario(scenario) {
        for(auto &[slot,im]:tex){
            if(slot>200 && slot!=274)continue;
            for(U y=0;y<im.h;y++)for(U x=0;x<im.w;x++){
                auto &out=im.data.at(im.address(x,y,0));
                if(slot==274){
                    out[0]=(x%8==7 && y%4==3 && (groupClass(x/8,y/4)&1))?word(1.f):0;
                }else{
                    const U bit=slot==111?2:slot==107?4:slot==62?8:16;
                    out[0]=(groupClass(x,y*2)&bit)?word(0.25f):0x7f7fffff;
                }
            }
        }
    }
};
