#include <metal_stdlib>
using namespace metal;
struct Record {
    uint4 pos;  // column in xy, final occupied depth in z, active flag in w
    float4 a;
    float4 b;
};
using Volume=texture3d<float,access::write>;
inline void writeLayer(Volume a, Volume b, Record p, uint layer, uint axis) {
    uint3 pos=uint3(p.pos.xy,layer);
    if(axis)pos=pos.zyx;
    a.write(p.a,pos);
    b.write(float4(p.b.xyz,layer<=p.pos.z ? 1.0f : 0.0f),pos);
}
kernel void reference(device const Record *input [[buffer(0)]],
                      constant uint4 &flags [[buffer(1)]],
                      Volume a [[texture(0)]], Volume b [[texture(1)]],
                      uint tid [[thread_index_in_threadgroup]],
                      uint3 group [[threadgroup_position_in_grid]]) {
    Record p=input[32*group.x+tid];
    const uint axis=flags.x,depth=flags.z;
    if(flags.y==1){
        uint writers=uint(ulong(simd_ballot(p.pos.w!=0)));
        for(;writers!=0;writers&=writers-1) {
            ushort leader=ushort(ctz(writers));
            Record owner;
            owner.pos=simd_shuffle(p.pos,leader);
            owner.a=simd_shuffle(p.a,leader);
            owner.b=simd_shuffle(p.b,leader);
            for(uint z=tid;z<depth;z+=32)writeLayer(a,b,owner,z,axis);
        }
    } else if(p.pos.w){
        for(uint z=0;z<depth;z++)writeLayer(a,b,p,z,axis);
    }
}
