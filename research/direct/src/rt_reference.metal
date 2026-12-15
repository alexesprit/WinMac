#include <metal_stdlib>
using namespace metal;
// Reproduce the 24-byte per-record layout of the synthetic WinMac fixture.
// A different typed entry at each slot allows Metal to load each view directly.
struct Image2 { ulong va; texture2d<float> t; ulong extra; };
struct Image3 { ulong va; texture3d<float> t; ulong extra; };
struct Cube { ulong va; texturecube<float> t; ulong extra; };
struct Write3 { ulong va; texture3d<float,access::write> t; ulong extra; };
struct Store { ulong va; texture_buffer<uint,access::write> t; ulong extra; };
struct Buffer { device uint *p; ulong object; ulong size; };
struct Atom { device atomic_uint *p; ulong object; ulong size; };
struct Sampler { sampler s; ulong pad[2]; };
struct Resources {
    Buffer output;
    array<Image2,2> planes;
    Image3 volume;
    Cube cube;
    Buffer structured;
    Atom counts;
    Image2 strip;
    Write3 writeVolume;
    Store encoded;
    Buffer raw;
};
struct Root {
    uint words[8];
    device const uint *formats;
    constant Sampler *fixed;
};
static_assert(sizeof(Resources)==24*11,"entry packing");
static_assert(sizeof(Sampler)==24 && sizeof(Root)==48,"root packing");
using U=uint;
[[max_total_threads_per_threadgroup(32)]]
kernel void reference(constant Resources &heap [[buffer(0)]],
                      constant Sampler *table [[buffer(1)]],constant Root &args [[buffer(2)]],
                      uint group [[threadgroup_position_in_grid]],
                      uint physical [[thread_index_in_threadgroup]],
                      uint lane [[thread_index_in_simdgroup]]){
    const bool tile=MODE==0 || MODE==1;
    uint q=physical/4;
    uint x=tile ? 2*(q%4)+(physical%2) : physical%8;
    uint y=tile ? 2*(q/4)+((physical/2)%2) : physical/8;
    uint local=x+8*y, id=group*32+local;
    uint l=group%4;
    float step=float(1u<<l)*(1.0/16);
    float2 uv=float2(1.0/16)+step*float2(MODE==1?0:x%2,MODE==1?y%2:(x/2)%2);
    float3 uvw=float3(uv,0.5);
    texture2d<float> t2=heap.planes[0].t;
    texture3d<float> t3=heap.volume.t;
    sampler nearS=table[args.words[1]].s;
    sampler farS=table[args.words[2]].s;
    device uint *out=heap.output.p+id*32;
    out[0]=args.words[0];
    out[1]=args.formats[0];
    out[2]=id;
    out[3]=as_type<uint>(heap.planes[x%2].t.read(uint2(x,y),0).x);
    out[4]=as_type<uint>(t2.sample(args.fixed[0].s,uv,level(0)).x);
    out[6]=as_type<uint>(t3.sample(nearS,uvw,level(0)).x);
    if(MODE==3){
        out[5]=as_type<uint>(t2.sample(nearS,uv,level(float(l))).x);
        out[7]=as_type<uint>(t3.sample(nearS,uvw,level(float(l))).x);
    }else{
        // Derivatives of these affine test coordinates on their logical 2x2 quad.
        float2 dx=float2(MODE==1?0.0f:step,0.0f);
        float2 dy=float2(0.0f,MODE==0?0.0f:step);
        out[5]=as_type<uint>(t2.sample(nearS,uv,gradient2d(dx,dy),
                            min_lod_clamp(as_type<float>(uint(heap.planes[0].extra)))).x);
        out[7]=as_type<uint>(t3.sample(nearS,uvw,gradient3d(float3(dx,0),float3(dy,0)),
                            min_lod_clamp(as_type<float>(uint(heap.volume.extra)))).x);
    }
    out[8]=as_type<uint>(heap.strip.t.sample(nearS,float2(uv.x,0.5),level(0)).x);
    out[9]=as_type<uint>(heap.cube.t.sample(nearS,float3(1,0,0),level(0)).x);
    float4 gathered=t2.gather(nearS,uv);
    for(int i=0;i<4;i++)out[10+i]=as_type<uint>(gathered[i]);
    out[14]=t2.get_width();out[15]=t2.get_height();out[16]=t2.get_num_mip_levels();
    out[17]=t3.get_width();out[18]=t3.get_height();out[19]=t3.get_depth();out[20]=t3.get_num_mip_levels();
    out[21]=heap.strip.t.get_width();out[22]=heap.strip.t.get_num_mip_levels();
    out[23]=uint(heap.structured.size)/20;
    out[24]=heap.structured.p[id*5+(local%2)];
    out[25]=atomic_fetch_min_explicit(heap.counts.p+id,local,memory_order_relaxed);
    out[26]=simd_or(1u<<lane);
    out[27]=l?clz(1u<<lane):0xffffffffu;
    out[28]=uint(heap.raw.size);
    out[29]=as_type<uint>(t2.sample(farS,uv,level(0)).x);
    out[30]=args.words[7];
    out[31]=lane;
    heap.writeVolume.t.write(float4(uvw,1),uint3(x,y,group));
    heap.encoded.t.write(uint4(id,x,y,args.words[0]),id);
}
