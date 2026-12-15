#include <metal_stdlib>
using namespace metal;
// One header and a bounded series of records per output column. The prefix
// is deferred. Writes made later by the original kernel take precedence.
kernel void reference(device const uint4 *table [[buffer(0)]],
                      constant uint4 &cfg [[buffer(1)]],
                      texture3d<float,access::write> a [[texture(0)]],
                      texture3d<float,access::write> b [[texture(1)]],
                      uint tid [[thread_index_in_threadgroup]],
                      uint3 group [[threadgroup_position_in_grid]]) {
    uint i=group.x*32+tid;
    uint4 head=table[i];
    uint n=head.x&0x7fffffffu;
    uint2 xy=uint2(i%cfg.x,i/cfg.x);
    for(uint j=0;j<min(n,cfg.w);j++) {
        uint4 u=table[(2*j+1)*cfg.y+i];
        uint4 v=table[(2*j+2)*cfg.y+i];
        uint lo=u.w&65535u,hi=min(u.w>>16,cfg.z);
        for(uint z=lo;z<hi;z++){
            if((head.x>>31) && ((head[1+(z>>5)]>>(z&31))&1u))continue;
            a.write(float4(as_type<float3>(u.xyz),0.f),uint3(xy,z));
            b.write(float4(as_type<float3>(v.xyz),int(z)<=as_type<int>(v.w)?1.f:0.f),uint3(xy,z));
        }
    }
}
