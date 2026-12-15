// Execute only the extracted single-bit body with a separate ordered host traversal.
// This is a traversal oracle. Arithmetic is shared through the extracted IR.
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>
using Word = uint32_t;
using Vec = std::vector<Word>;
static uint64_t hits[6];
extern "C" {
void hit(unsigned index) { assert(index<6); ++hits[index]; }
void one(Word group, Word bit, float x, float y, float z, float scale,
         Word* state, const void* records, const void* indices, const void* settings);
float host_fma(float x,float y,float z) { return std::fma(x,y,z); }
float host_sqrt(float x) { return std::sqrt(x); }
float host_rsqrt(float x) { return 1.f/std::sqrt(x); }
float host_fabs(float x) { return std::fabs(x); }
float host_fmax(float x,float y) { return std::fmax(x,y); }
float host_sat(float x) { return std::fmin(1.f,std::fmax(0.f,x)); }
float host_ext(_Float16 x) { return float(x); }
}
static Vec load(const std::string& file) {
    FILE* f=std::fopen(file.c_str(),"rb");
    assert(f && !std::fseek(f,0,SEEK_END));
    long len=std::ftell(f);
    assert(len>0 && len%4==0);
    std::rewind(f);
    Vec data(len/4);
    assert(std::fread(data.data(),4,data.size(),f)==data.size());
    std::fclose(f);
    return data;
}
int main(int argc,char** argv) {
    assert(argc==2);
    const std::string path=std::string(argv[1])+"/";
    const Vec table=load(path+"table.bin");
    assert(table.size()>=143360/4);
    for(unsigned c=0;c<12;++c){
        const auto id=std::to_string(c);
        const Vec masks=load(path+"input-"+id+".bin");
        assert(masks.size()%8==0);
        const size_t lanes=masks.size()/8;
        Vec outputs(4*lanes);
        uint64_t calls=0;
        for(auto& count:hits) count=0;
        for(size_t lane=0;lane<lanes;++lane){
            const float e=float(lane%32)*.001f;
            Word* dst=outputs.data()+4*lane;
            dst[3]=lane;
            // Deliberately linear search instead of ctz and clear-bit.
            for(unsigned index=8;index<256;++index){
                const unsigned group=index/32, bit=index%32;
                if((masks[8*lane+group]>>bit)&1u){
                    one(group,bit,.25f+e,.5f-e,.75f+e,1.f+e,dst,table.data(),
                        table.data()+131072/4,table.data()+139264/4);
                    ++calls;
                }
            }
        }
        FILE* out=std::fopen((path+"cpu-"+id+".bin").c_str(),"wb");
        assert(out && std::fwrite(outputs.data(),4,outputs.size(),out)==outputs.size());
        std::fclose(out);
        std::printf("%u,%zu,%llu",c,lanes,(unsigned long long)calls);
        for(auto count:hits) std::printf(",%llu",(unsigned long long)count);
        std::printf("\n");
    }
}
