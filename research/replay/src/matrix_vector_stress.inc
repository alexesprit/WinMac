// Additional values that can be obscured in dense nonfinite input sets.
      case 18:case 19:case 20:case 21:case 22:case 23:case 24:case 25:case 26:case 27:
      case 28:case 29:case 30:case 31:{
        int k=(role==1?(testH==1?t%testK:t/testN):t)&255;
        int col=role==1?(testH==1?t/testK:t%testN):0;
        H value;
        if(mode==18)return role==1?1:-0.f;
        if(mode==19)return role==1?1:role==2?-0.f:-0x1p-24f;
        if(mode==20)return role==2?-0.f:role==0?-0x1p-24f:0x1p-24f;
        if(mode==21)return role==2?0:role==0?65504.f:2;
        if(mode==22)return role==2?0:role==0?65504.f:(k&1?-2:2);
        if(mode==23||mode==24||mode==25){
            if(role!=1)return role==0?1:0;
            int wave=mode==25?64:32;
            int lane=((k/4+col)%wave);
            if(k>=4*wave||k%4)return 0;
            if(lane==0)return 65504.f;
            if(lane==(mode==23?1:16))return -65504.f;
            return lane==2?0x1p-24f:0;
        }
        if(mode==26||mode==27){
            if(role!=1)return role==0?1:0;
            if(k==0)return mode==26?0x1p-14f:0x1p-13f;
            return k==4?-0x1p-24f:0;
        }
        if(mode==28||mode==29){
            uint16_t bits0=seed>>16;
            if(mode==28 && (bits0&0x7c00u)==0x7c00u)bits0^=0x0400;
            memcpy(&value,&bits0,2);return value;
        }
        if(mode==30)return role==0?(k==0?1.5f:k==1?0x1p-24f:0):role==1?(k==0?683/1024.f:1):0;
        if(role!=1)return role==0?1:0;
        // All 32 values of one wave: exact FP32 sum 65520 -> finite clamp in the host.
        return k==0?65504.f:k==4?16.f:0;
      }
