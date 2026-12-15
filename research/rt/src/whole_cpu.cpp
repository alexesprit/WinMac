// A checked host interpreter for whole_code.py. Evaluate the original late
// WinMac SSA, without reading either Metal implementation. No renderer.
#include "whole_data.hpp"
#include "ops.h"
#include <fenv.h>
#include <algorithm>
#include <set>
#include <tuple>
using namespace Fixture;
using W=uint64_t;
using S=int32_t;
static W regs[20000][32];
static V vecs[20000][32];
static U blocks[1024],hits[1024],table[70],blockCount,opCount,ip,grp,lane;
struct Ins { U op,k,d[10]; };
static std::vector<Ins> ops;
static U bad=0,nondistinct=0,invocations=0;
static std::map<U,U> maxhits,accesses,perSlot;
static std::map<std::pair<U,std::string>,U> issues;
static std::map<U,std::vector<U>> owner;
static void issue(const char *kind,U x=0,U y=0,U z=0){
    if(!issues[{ops[ip].k,kind}]++)
        fprintf(stderr,"group%u lane%u v%u %s (%d %d %d)\n",grp,lane,ops[ip].k,kind,x,y,z);
    bad++;
}
static void readprogram(const char *file){
    FILE *f=fopen(file,"rb");assert(f);
    auto read=[&](auto *addr,U n){assert(fread(addr,sizeof(*addr),n,f)==n);};
    U init;read(&blockCount,1);read(&opCount,1);read(&init,1);
    assert(blockCount==232 && opCount<20000 && init%2==0);
    read(blocks,blockCount);blocks[blockCount]=opCount;
    while(init){U k,x;read(&k,1);read(&x,1);assert(k<20000);
        for(auto &v:regs[k])v=x;
        init-=2;
    }
    read(table,70);ops.resize(opCount);read(ops.data(),opCount);
    assert(fgetc(f)==EOF);fclose(f);
}
static W cmp(U x,U y,U m){
    float a=number(x),b=number(y);
    switch(m) {
        case 1:return a==b;case 2:return a>b;case 3:return a>=b;
        case 4:return a<b;case 5:return a<=b;
        case 8:return std::isnan(a)||std::isnan(b);
        case 12:return !(a>=b);
        case 32:return x==y;case 33:return x!=y;case 34:return x>y;
        case 36:return x<y;case 38:return S(x)>S(y);case 39:return S(x)>=S(y);
        case 40:return S(x)<S(y);
        default:assert(false);
    }
}
static float unary(float a,U m){
    switch(m) {
        case 6:return std::fabs(a);
        case 7:return std::fmin(1.f,std::fmax(0.f,a));
        case 21:return std::exp2(a);case 22:return a-std::floor(a);
        case 23:return std::log2(a);case 24:return std::sqrt(a);
        case 25:return 1.f/std::sqrt(a);case 26:return std::nearbyint(a);
        case 27:return std::floor(a);default:assert(false);
    }
}
static U loc(const Image &im,U x,U y,U z){
    if(x>=im.w || y>=im.h || z>=im.d){issue("texture-bounds",x,y,z);return 0;}
    return im.address(x,y,z);
}
static U point(float x,U d){
    if(!std::isfinite(x)){issue("nonfinite-sample",word(x));return 0;}
    return U(std::clamp(x*float(d),0.f,float(d-1)));
}
static void sample(V &v,const Image &im,U type,float x,float y,float z,float t){
    U i=point(x,im.w),j=point(y,im.h),k=0;
    if(im.kind==4)k=point(z,im.d);
    if(im.kind==7){
        if(!(z>=-0.5f && z<float(im.d)-0.5f)){issue("bad-layer",word(z));z=0;}
        k=U(std::nearbyint(z));
    }
    v=im.data.at(im.address(i,j,k));
    // One-level, constant sample surfaces. Gather red is also constant.
    if(type==OP_gather)v.fill(v[0]);
    if(type==OP_compare)v.fill(word(t<=number(v[0])?1.f:0.f));
    if(type==OP_sample && !std::isfinite(t))issue("nonfinite-level",word(t));
}
static void step(Inputs &in,U first){
    const auto &ins=ops[ip];U k=ins.k;const U *d=ins.d;
    W &out=regs[k][lane];
    V &v=vecs[k][lane];
    auto wordAt=[&](U j){return U(regs[d[j]][lane]);};
    auto val=[&](U j){return number(wordAt(j));};
    // Some operands are immediate codes. Read them as registers only if in range.
    W x=d[0]<20000?regs[d[0]][lane]:0,y=d[1]<20000?regs[d[1]][lane]:0;
    U a=x,b=y;
    float f=number(a),g=number(b);
    switch(ins.op) {
        case OP_literal:v={d[0],d[1],d[2],d[3]};break;
        case OP_group:out=grp;break;
        case OP_tid:out=d[0]?lane/8:lane%8;break;
        case OP_buffer:
            if(a>=in.classes.size())issue("class-range",a);
            if(!d[1])issue("wrong-type");
            v={in.classes.at(a),0,0,0};break;
        case OP_raw:{
            auto &r=in.buf.at(d[0]);assert(b%4==0 && W(b)/4+d[2]<=r.size());
            for(U i=0;i<d[2];i++)v[i]=r.at(b/4+i);
            break;
        }
        case OP_store:case OP_tex:{
            U idx=d[0];auto &image=in.tex.at(idx);
            U pos=loc(image,b,wordAt(2),d[3]?wordAt(3):0);
            ++accesses[idx];
            if(image.kind>=4096) {
                U thread=1+32*grp+lane;
                U &own=owner.at(idx).at(pos);
                if(own && thread!=own)issue("cross-lane-alias",idx,pos,own);
                own=thread;
            }
            if(ins.op==OP_tex)v=image.data[pos];
            else {
                ++perSlot[idx];
                image.data[pos]={wordAt(4),wordAt(5),wordAt(6),wordAt(7)};
            }
            break;
        }
        case OP_sample:case OP_gather:case OP_compare:
            ++accesses[d[0]];sample(v,in.tex.at(d[0]),ins.op,g,val(2),d[3]?val(3):0.f,val(4));break;
        case OP_first:out=regs[d[0]][first];if(out!=a)nondistinct++;break;
        case OP_fma:out=word(std::fma(f,g,val(2)));break;
        case OP_max:out=word(std::fmax(f,g));break;
        case OP_min:out=word(std::fmin(f,g));break;
        case OP_unary:out=word(unary(f,d[1]));break;
        case OP_bits:assert(d[1]==32||d[1]==33);
            out=a?U(d[1]==32?__builtin_ctz(a):__builtin_clz(a)):~0u;break;
        case OP_extract:out=vecs[d[0]][lane].at(d[1]);break;
        case OP_trunc:case OP_zext:case OP_bitcast:out=a;break;
        case OP_tofp:out=word(float(S(a)));break;
        case OP_tosi:if(!(f>=-0x1p31f&&f<0x1p31f)){issue("float-to-sint",a);out=0;}else out=U(S(f));break;
        case OP_toui:if(!(f>-1.f&&f<0x1p32f)){issue("float-to-uint",a);out=0;}else out=U(f);break;
        case OP_select:assert(a<=1);out=regs[d[a?1:2]][lane];break;
        case OP_cmp:out=cmp(a,b,d[2]);break;
        case OP_gep:if(wordAt(0)>=70)issue("constant-table",a);out=a;break;
        case OP_load:assert(a<70);out=table[a];break;
        case OP_add:out=a+b;break;
        case OP_sub:out=a-b;break;
        case OP_mul:out=d[2]==64?x*y:W(a*b);break;
        case OP_lshr:case OP_ashr:case OP_shl:
            if(b>=d[2]){issue("shift-count",b);b%=d[2];}
            if(ins.op==OP_lshr)out=d[2]==64?x>>b:a>>b;
            else if(ins.op==OP_ashr)out=U(S(a)>>b);
            else out=d[2]==64?x<<b:a<<b;
            break;
        case OP_and:out=x&y;break;
        case OP_or:out=x|y;break;
        case OP_xor:out=x^y;break;
        case OP_fa:out=word(f+g);break;
        case OP_fs:out=word(f-g);break;
        case OP_fm:out=word(f*g);break;
        case OP_fd:out=word(f/g);break;
        default:assert(false);
    }
}
// Structured paths are numbered before each join. Run the lowest pending
// block first, taking backedges before exits. Check first-lane uniformity.
static int run(Inputs &in,U watch){
    U pc[32]={},prior[32]={};U visits[1024]={},total=0;
    for(;;) {
        U block=*std::min_element(pc,pc+32);if(block==blockCount)return 0;
        assert(block<blockCount);
        if(++visits[block]>256 || ++total>4096 || block==223) {
            fprintf(stderr,"group %u unsafe itinerary b%u x%u total=%u\n",grp,block,visits[block],total);return 1;
        }
        maxhits[block]=std::max(maxhits[block],visits[block]);
        U first=32,mask=0;
        for(lane=0;lane<32;lane++)if(pc[lane]==block){
            mask|=1u<<lane;first=std::min(first,lane);++hits[block];
            W incoming[128];U n=0;
            for(ip=blocks[block];ops[ip].op==OP_phi;ip++){
                U *d=ops[ip].d;U j=0;
                for(;j<d[0];j++)if(d[2+j*2]==prior[lane])break;
                assert(j<d[0] && n<128);
                incoming[n++]=regs[d[1+j*2]][lane];
            }
            for(U j=0;j<n;j++)regs[ops[blocks[block]+j].k][lane]=incoming[j];
        }
        for(ip=blocks[block];ip+1<blocks[block+1];ip++){
            if(ops[ip].op==OP_phi)continue;
            for(U m=mask;m;m&=m-1) {
                lane=__builtin_ctz(m);step(in,first);
                if(!grp && !lane && watch && ops[ip].k==watch)
                    fprintf(stderr,"v%u %08x %g\n",watch,U(regs[watch][lane]),number(regs[watch][lane]));
                ++invocations;
            }
        }
        auto &end=ops[ip];
        for(U m=mask;m;m&=m-1) {
            lane=__builtin_ctz(m);prior[lane]=block;
            if(end.op==OP_jump)pc[lane]=end.d[0];
            else if(end.op==OP_cond){assert(regs[end.k][lane]<2);pc[lane]=end.d[regs[end.k][lane]?0:1];}
            else {assert(end.op==OP_ret);pc[lane]=blockCount;}
        }
    }
}
int main(int argc,char **argv){
    assert(argc>=6);readprogram(argv[1]);
    Inputs in(argv[2],atoi(argv[3]));
    // Host-only adverse fixtures to exercise the guard conditions.
    if(in.variant==90)for(V &v:in.tex.at(277).data)v[1]=word(0.375f);
    if(in.variant==91)in.tex.at(277).w=1;
    if(in.variant==92)in.tex.at(277).data[0][0]=0x7fc00000u;
    if(in.variant==93)in.classes.at(1)=in.classes.at(0);
    for(auto &[i,t]:in.tex)if(t.kind>=4096)owner[i].resize(t.data.size());
    U n=atoi(argv[4]);assert(n && n<=in.classes.size());
    assert(fesetenv(FE_DFL_DISABLE_DENORMS_ENV)==0);
    for(grp=0;grp<n;grp++){
        if(run(in,argc>6?atoi(argv[6]):0))return 3;
        if(bad && grp>4)break;
    }
    assert(fesetenv(FE_DFL_ENV)==0);
    unsigned visited=0,most=0;
    printf("block,hits,visits_max\n");
    for(U i=0;i<blockCount;i++){
        if(hits[i])++visited;
        most=std::max(most,maxhits[i]);printf("%u,%u,%u\n",i,hits[i],maxhits[i]);
    }
    fprintf(stderr,"groups=%u steps=%u blocks=%u/232 maxvisits=%u bad=%u nonuniform=%u\n",
        grp,invocations,visited,most,bad,nondistinct);
    for(auto [idx,t]:accesses)fprintf(stderr," %u/%u/%u",idx,t,perSlot[idx]);
    fprintf(stderr,"\n");
    if(bad)return 2;
    if(strcmp(argv[5],"-")){
        for(auto &[i,t]:in.tex)if(t.kind>=4096){
            std::string name=std::string(argv[5])+"/ref-"+std::to_string(i)+".bin";
            FILE *out=fopen(name.c_str(),"wb");assert(out);
            assert(fwrite(t.data.data(),sizeof(V),t.data.size(),out)==t.data.size());fclose(out);
        }
    }
}
