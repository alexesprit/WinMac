        case OP_trace:{
            if(slot>=320){issue("handle",slot,b,d[2]);exit(8);}
            auto &range=descriptors.try_emplace(k,slot,slot).first->second;
            range={std::min(slot,range.first),std::max(slot,range.second)};
            break;
        }
        case OP_bor:{
            U r=0;
            for(U h=mask;h;h&=h-1)r|=U(regs[d[0]][__builtin_ctz(h)]);
            if(lane==first){auto &q=reductions[k];q.first++;q.second|=r;}
            out=r;break;
        }
        case OP_uitofp:out=word(float(a));break;
        case OP_udiv:
            if(!b){issue("division-by-zero",a,b);out=0;}
            else out=a/b;
            break;
        case OP_blocked:issue("out-of-scope buffer store",slot);exit(8);
        case OP_buffer:{
            if(!in.views.count(slot)){issue("missing-view",slot,b,d[2]);exit(8);}
            auto &z=in.views.at(slot);
            if(b>=z.size() || !d[2]){issue("typed-view",slot,b,d[2]);exit(8);}
            v={z[b],0,0,1};logread(slot,4*b,4);break;
        }
        case OP_struct:case OP_raw:{
            if(!in.buf.count(slot)){issue("missing-raw",slot,b,d[2]);exit(8);}
            auto &r=in.buf.at(slot);
            U field=ins.op==OP_raw?0:wordAt(4);
            W off=ins.op==OP_raw?b:W(b)*d[3]+field;
            if(ins.op==OP_struct && W(field)+4*d[2]>d[3]){issue("stride",d[3],field,d[2]);exit(8);}
            if(off%4 || off/4+d[2]>r.size()){issue("raw-bounds",slot,b,U(off));exit(8);}
            v={};for(U i=0;i<d[2];i++)v[i]=r.at(off/4+i);
            logread(slot,U(off),4*d[2]);break;
        }
        case OP_dim:case OP_store:case OP_tex:case OP_sample:case OP_gather:case OP_compare:{
            if(!in.tex.count(slot)){issue("missing-image",slot,ins.op,d[4]);exit(8);}
            auto &im=in.tex.at(slot);++accesses[slot];
            U kind=im.kind;
            if(ins.op==OP_dim){
                if(kind!=1){issue("wrong-dim",slot,kind);exit(8);}
                v={im.w,im.h,im.d,1};break;
            }
            if(ins.op==OP_store || ins.op==OP_tex){
                if(kind!=(ins.op==OP_store?4098:d[4])){issue("wrong-texture",slot,kind,d[4]);exit(8);}
                U y=kind==1?0:wordAt(2),z=(kind==4||kind==7)?wordAt(3):0;
                if(b>=im.w || y>=im.h || z>=im.d){issue("texture-bounds",b,y,z);exit(8);}
                U pos=im.address(b,y,z);
                if(ins.op==OP_tex)v=im.data[pos];
                else {
                    U t=1+grp*32+lane;U &last=owner.at(slot).at(pos);
                    if(last && last!=t)issue("cross-lane-alias",slot,pos,last);
                    last=t;++perSlot[slot];
                    im.data[pos]={wordAt(4),wordAt(5),wordAt(6),wordAt(7)};
                }
                break;
            }
            if(kind!=d[5]){issue("wrong-sampling-kind",slot,kind,d[5]);exit(8);}
            float u=g,y=kind==1?0.f:val(2),z=val(3),level=val(4);
            if(!std::isfinite(u)||!std::isfinite(y)||!std::isfinite(level))issue("nonfinite-sample",slot);
            if(kind==5 && (!std::isfinite(z)||!(u||y||z)))issue("cube-direction",slot);
            if(kind==7 && !(z>=-.5f && z<float(im.d)-.5f))issue("layer",slot,word(z));
            if(d[6]>=(d[7]?128:6))issue("sampler",d[6],d[7]);
            // All sampled surfaces must be constant, single mip, including faces.
            v=im.data[0];
            if(ins.op==OP_gather)v.fill(v[0]);
            if(ins.op==OP_compare)v.fill(word(level<=number(v[0])?1.f:0.f));
            break;
        }
