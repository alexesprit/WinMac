// Independent double oracle for scattered addresses in the retained mask fixtures.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>
#include <cassert>
using namespace std;
constexpr int n=32768;
template<typename T> vector<T> read_file(string file,int count){
    vector<T> x(count);FILE *fp=fopen(file.c_str(),"rb");
    assert(fp && fread(x.data(),sizeof(T),count,fp)==size_t(count) && fgetc(fp)==EOF);
    fclose(fp);return x;
}
int main(int argc,char **argv){
    assert(argc==2);
    string dir=string(argv[1])+"/";
    auto table=read_file<float>(dir+"table.bin",49152*4);
    for(int c=0;c<9;c++){
        auto masks=read_file<uint32_t>(dir+"input-"+to_string(c)+".bin",8*n);
        for(int whole:{0,1}){
            vector<double> result(4*n);
            for(int i=0;i<n;i++){
                double* r=result.data()+4*i;
                fill(r,r+4,(i%32)*0.001);
                for(int g=0;g<8;g++){
                    uint32_t set=masks[i*8+g];
                    if(whole) for(int j=i&~31;j<(i&~31)+32;j++) set|=masks[j*8+g];
                    while(set){
                        int bit=__builtin_ctz(set);set&=set-1;
                        int p=64*(bit+32*g)+(i*37+bit*5)%64;
                        auto a=&table[4*p], b=a+4*16384, z=b+4*16384;
                        double d=0, dot=0, light[4];
                        for(int k=0;k<3;k++){
                            const double v=b[k]-r[k]/32;
                            dot+=(a[k]-0.5)*v;
                            d+=v*v;
                            light[k]=double(a[k])*b[k]+z[k];
                        }
                        d=max(d,0.001);
                        light[3]=min(max(dot/sqrt(d),0.),1.)*z[3];
                        for(int k=0;k<4;k++)r[k]+=light[k]*light[3]/(1+d);
                    }
                }
            }
            string file=dir+"oracle-"+to_string(c)+"-"+to_string(whole)+".bin";
            FILE *f=fopen(file.c_str(),"wb");assert(f);
            assert(fwrite(result.data(),sizeof(double),result.size(),f)==result.size());fclose(f);
        }
    }
}
