#include <metal_stdlib>
using namespace metal;
// TILE controls how many adjacent layers one thread may cover. Every layer
// of a column has the same record list. Higher indices have precedence.
#ifndef TILE
#define TILE 1
#endif
#ifndef POLICY
#define POLICY 0
#endif
using Volume=texture3d<float,access::write>;
inline bool direct(uint4 head,uint z){
    return (head.x>>31) && ((head[1+(z>>5)]>>(z&31))&1u);
}
inline void put(Volume a,Volume b,uint2 xy,uint z,uint4 u,uint4 v){
    a.write(float4(as_type<float3>(u.xyz),0.f),uint3(xy,z));
    b.write(float4(as_type<float3>(v.xyz),int(z)<=as_type<int>(v.w)?1.f:0.f),uint3(xy,z));
}
kernel void reference(device const uint4* data [[buffer(0)]],constant uint4& cfg [[buffer(1)]],
                      Volume a [[texture(0)]],Volume b [[texture(1)]],
                      uint tid [[thread_index_in_threadgroup]],
                      uint3 group [[threadgroup_position_in_grid]]){
    const uint i=group.x*32+tid;
    const uint4 head=data[i];
    const uint n=min(head.x&0x7fffffffu,cfg.w);
    if(!n)return;
    uint2 xy=uint2(i%cfg.x,i/cfg.x);
    const uint begin=group.y*TILE,end=min(cfg.z,begin+TILE);
#if POLICY == 0
    // Find the most recent matching write for each layer assigned to us.
    for(uint z=begin;z<end;z++){
        if(direct(head,z))continue;
        for(uint j=n;j!=0;--j){
            uint4 u=data[(2*j-1)*cfg.y+i];
            if((u.w&65535u)<=z && z<(u.w>>16)){
                put(a,b,xy,z,u,data[2*j*cfg.y+i]);break;
            }
        }
    }
#elif POLICY == 1
    // Clip an ordered run to a small fixed chunk of layers.
    for(uint j=0;j<n;j++){
        uint4 u=data[(2*j+1)*cfg.y+i];
        uint4 v=data[(2*j+2)*cfg.y+i];
        for(uint z=max(begin,u.w&65535u);z<min(end,u.w>>16);z++)
            if(!direct(head,z))put(a,b,xy,z,u,v);
    }
#elif POLICY == 2
    // Keep six ranges live and select the final match at each depth.
    uint4 us[6],vs[6];
    #pragma clang loop unroll(full)
    for(uint j=0;j<6;j++){
        us[j]=data[(2*j+1)*cfg.y+i];
        vs[j]=data[(2*j+2)*cfg.y+i];
    }
    #pragma clang loop unroll(disable)
    for(uint z=begin;z<end;z++){
        bool live=false;
        uint4 u=0,v=0;
        #pragma clang loop unroll(full)
        for(uint j=0;j<6;j++){
            bool select=j<n && (us[j].w&65535u)<=z && z<(us[j].w>>16);
            live|=select;
            u=select?us[j]:u;
            v=select?vs[j]:v;
        }
        if(live&&!direct(head,z))put(a,b,xy,z,u,v);
    }
#elif POLICY == 3
    // Stream monotonically ordered runs. If the next start is earlier than
    // the preceding end, use the general reverse search instead.
    uint previous=0;
    bool ordered=true;
    for(uint j=0;j<n;j++){
        uint word=data[(2*j+1)*cfg.y+i].w;
        ordered&=previous<=(word&65535u);
        previous=word>>16;
    }
    if(ordered){
        uint cursor=0;
        uint4 a0=data[cfg.y+i],b0=data[2*cfg.y+i];
        #pragma clang loop unroll(disable)
        for(uint z=begin;z<end;z++){
            while(z>=(a0.w>>16) && cursor+1<n){
                cursor++;
                a0=data[(2*cursor+1)*cfg.y+i];
                b0=data[(2*cursor+2)*cfg.y+i];
            }
            if(z>=(a0.w&65535u)&&z<(a0.w>>16)&&!direct(head,z))put(a,b,xy,z,a0,b0);
        }
    } else {
        for(uint z=begin;z<end;z++)if(!direct(head,z))
            for(uint j=n;j!=0;--j){
                uint4 u=data[(2*j-1)*cfg.y+i];
                if((u.w&65535u)<=z && z<(u.w>>16)){
                    put(a,b,xy,z,u,data[2*j*cfg.y+i]);break;
                }
            }
    }
#else
#error unexpected policy
#endif
}
