#include "class_many.hpp"
#include "many_rank.hpp"
#include <fstream>
#include <set>
using Buffer=id<MTLBuffer>;
using State=id<MTLComputePipelineState>;
struct Choice{U id;std::string hash;U sampler;};
static auto preset(id<MTLDevice> dev){
    auto cd=[MTLCounterSampleBufferDescriptor new];
    for(id<MTLCounterSet> set in dev.counterSets)
        if([set.name isEqual:MTLCommonCounterSetTimestamp])cd.counterSet=set;
    cd.sampleCount=8;cd.storageMode=MTLStorageModeShared;
    NSError *error=nil;
    auto b=[dev newCounterSampleBufferWithDescriptor:cd error:&error];check(b!=nil,error);return b;
}
static auto encoder(id<MTLCommandBuffer> cmd,id<MTLCounterSampleBuffer> samples,U index){
    auto d=[MTLComputePassDescriptor computePassDescriptor];
    auto m=d.sampleBufferAttachments[0];m.sampleBuffer=samples;
    m.startOfEncoderSampleIndex=2*index;m.endOfEncoderSampleIndex=2*index+1;
    return [cmd computeCommandEncoderWithDescriptor:d];
}
static void save(NSString *dest,NSString *name,const void *data,NSUInteger n){
    check([[NSData dataWithBytes:data length:n] writeToFile:[dest stringByAppendingPathComponent:name] atomically:YES],name);
}
static void compareBuckets(ClassOutput &out,const ClassOutput &canonical){
    for(U c=0;c<32;c++){
        U n=canonical.buf.at(281).at(8*c);assert(n<=1024);
        for(U k=0;k<8;k++){
            for(U slot:{278,281})assert(out.buf.at(slot).at(8*c+k)==((k==1||k==2)?1:canonical.buf.at(slot).at(8*c+k)));
        }
        auto start=out.buf.at(280).begin()+1024*c;
        std::sort(start,start+n);
    }
    assert(out.buf.at(280)==canonical.buf.at(280) && out.buf.at(279)==canonical.buf.at(279));
}
static void checkRank(const ClassOutput &out,const ManyRank &rank,const U *ids,U mode,U threshold){
    using U=uint32_t;
    std::vector<U> expected(rank.result.length/4,0xababababU),flags(rank.status.length/4,0x7b7b7b7bU);
    if(mode)for(U i=0;i<7;i++){
        U c=ids[i],n=out.buf.at(281).at(8*c);assert(n<=1024);
        auto begin=expected.begin()+ManyRank::guard/4+1024*c;
        std::copy_n(out.buf.at(280).begin()+1024*c,n,begin);
        auto priority=[&](U key){
            U x=key&255,y=(key>>8)&255;
            return mode==1?x+32*y:y+32*x;
        };
        U op=n?(n>=threshold?2:1):0;
        if(op==2)std::sort(begin,begin+n,[&](U a,U b){return priority(a)<priority(b);});
        flags[ManyRank::guard/4+c]=op;
    }
    assert(!memcmp(expected.data(),rank.result.contents,rank.result.length));
    assert(!memcmp(flags.data(),rank.status.contents,rank.status.length));
}
int main(int argc,char **argv){@autoreleasepool{
    assert(argc>=11);
    NSString *dest=@(argv[1]);
    auto dev=MTLCreateSystemDefaultDevice();auto q=[dev newCommandQueue];check(q!=nil,@"queue");
    auto shape=MTLSizeMake(8,4,1);
    auto samples=preset(dev);
    Inputs in(argv[2],atoi(getenv("STUDY_MODE")));
    assert(in.mask==1&&in.compare==7&&!in.extra.empty());
    in.buf.at(24)[576/4]=word(strtof(getenv("STUDY_DISTANCE"),nullptr));
    in.buf.at(24)[592/4]=word(strtof(getenv("STUDY_SCALE"),nullptr));
    in.buf.at(24)[596/4]=word(strtof(getenv("STUDY_SLOPE"),nullptr));
    in.buf.at(117)[2416/4]=32;in.buf.at(117)[2420/4]=32;
    auto producer=classPSO(dev,@(argv[3]));
    ManyRank rank(dev,@(argv[4]),32,32,false);
    auto writer=classPSO(dev,@(argv[5]));
    ManyInputs clsInput(atoi(argv[6]));
    ClassBuffers cls(dev,clsInput);
    ClassOutput cold(1024),canonical=cold;
    U reps=atoi(argv[7]),count=argc-10;
    assert(reps&&reps<=32&&count>0);
    for(auto &[i,vals]:canonical.buf){
        std::ifstream f(std::string(argv[8])+"/model-"+std::to_string(i)+".bin",std::ios::binary);
        assert(f.read((char*)vals.data(),vals.size()*4).good());
    }
    {
        auto &vals=canonical.buf.at(280);
        for(U c=0;c<32;c++){
            auto start=vals.begin()+c*1024;
            std::sort(start,start+canonical.buf.at(281).at(c*8));
        }
    }
    std::vector<Choice> choices;U ids[7];
    {
        std::ifstream file(std::string(dest.fileSystemRepresentation)+"/classes.txt");
        U i,sampler;std::string hash;
        while(file>>i>>hash>>sampler){
            assert(i<32 && (sampler==6||sampler==7) && choices.size()<7);
            ids[choices.size()]=i;
            choices.push_back({i,hash,sampler});
        }
        assert(choices.size()==7 && std::set<U>(ids,ids+7).size()==7);
    }
    NSMutableDictionary<NSString *,NSMutableArray<State> *> *states=[NSMutableDictionary dictionary];
    for(NSString *route in @[@"msc",@"direct"])for(U slot:{0,1}){
        auto pair=[NSString stringWithFormat:@"%@-%u",route,slot];
        auto a=[NSMutableArray array];
        for(auto &choice:choices){
            NSString *p=[NSString stringWithFormat:@"%s/%s-%@.metallib",argv[9],choice.hash.c_str(),pair];
            [a addObject:classPSO(dev,p)];
        }
        states[pair]=a;
    }
    NSMutableArray *keep=[NSMutableArray array],*samplers=[NSMutableArray array];
    NSMutableDictionary<NSNumber*,Texture> *images=[NSMutableDictionary dictionary];
    Entry h[320]={};Entry allSamplers[2][8]={};uint64_t allRoots[2][6]={};
    // The common heap has every required non-sampler descriptor. Sampler and
    // indirect root tables remain distinct for comparison indices 6 and 7.
    for(U si=0;si<2;si++){
        auto &s=allSamplers[si];auto &root=allRoots[si];
