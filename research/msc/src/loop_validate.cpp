// Read-only, default full-container validation with the existing DXC shim.
#include "dxc.inc"
#include <fstream>
#include <iterator>
struct Validator : IUnknown {
    virtual HRESULT Validate(IDxcBlob *, uint32_t, IDxcOperationResult **) = 0;
};
static constexpr GUID cls = {0x8ca3e215,0xf728,0x4cf3,{0x8c,0xdd,0x88,0xaf,0x91,0x75,0x87,0xa1}};
static constexpr GUID iid = {0xa6e82bd2,0x1fd7,0x4826,{0x98,0x11,0x28,0x57,0xe7,0x97,0xf4,0x9a}};
int main(int argc,char**argv) {
    if(argc<2 || !getenv("DXC_LIB"))return 1;
    auto lib=dlopen(getenv("DXC_LIB"),RTLD_NOW|RTLD_LOCAL);
    auto create=lib?reinterpret_cast<CreateInstance>(dlsym(lib,"DxcCreateInstance")):nullptr;
    Validator *v=nullptr;
    if(!create)return 2;
    HRESULT hr=create(cls,iid,(void**)&v);
    fprintf(stderr,"create %08x\n",hr);
    if(hr<0 || !v)return 3;
    puts("path,call,status,diagnostics");
    for(int i=1;i<argc;i++) {
        std::ifstream f(argv[i],std::ios::binary);
        if(!f)return 4;
        auto b=new Text;
        b->bytes.assign(std::istreambuf_iterator<char>(f),{});
        IDxcOperationResult *result=nullptr;
        hr=v->Validate(b,0,&result);
        HRESULT status=-1;
        IDxcBlob *diag=nullptr;
        if(hr>=0 && result) {
            result->GetStatus(&status);
            result->GetErrorBuffer(&diag);
        }
        size_t size=diag?diag->GetBufferSize():0;
        printf("%s,%08x,%08x,%zu\n",argv[i],hr,status,size);fflush(stdout);
        if(size) {
            fprintf(stderr,"%s\n",argv[i]);
            fwrite(diag->GetBufferPointer(),1,size,stderr);
        }
        if(diag)diag->Release();
        if(result)result->Release();
        b->Release();
    }
    v->Release();
}
