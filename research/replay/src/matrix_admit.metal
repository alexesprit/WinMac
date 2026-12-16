// Private replay adapter. Like PR 59, a whole grid either runs or writes
// dimensions for the original pipeline. Constant data can still be GPU-resident.
// The host has admitted immutable buffer-backed views and checked their backing.
struct Check {
    ulong records[12];
    uint flags[4];
    uint kind,gx,gy,test;
};
inline uint eligible(constant Slot *h,constant Root &r,constant Check &proof,
                     uint2 expanded,uint span){
    uint offset=r.w[4]/32;
    constant Slot *e=h+offset;
    constant ulong *entries=(constant ulong*)e;
    for(uint n=0;n<12;n++)if(entries[n]!=proof.records[n])return 1;
    for(uint n=0;n<4;n++)if(r.flags[offset+n]!=proof.flags[n])return 2;
    // Negative cases perturb a private value, never the original dispatch.
    Params p=*(device const Params*)e[3].base;
    if(proof.test==3)p.s++;
    if(proof.test==4)p.c=0x40000000u;
    if(proof.test==5)p.c=p.a;
    uint big=proof.kind==0,scalar=proof.kind==1;
    uint edge=big?64:32;
    if(proof.kind>2||!p.M||p.M>256||p.s||p.K!=(big?128u:32u))return 3;
    if(big?(p.N!=32&&p.N!=128):p.N!=(scalar?3u:32u))return 3;
    if(proof.gx!=(p.M+edge-1)/edge||proof.gy!=(p.N+edge-1)/edge ||
       any(expanded!=uint2(proof.gx,proof.gy)*(edge/span)))return 3;
    // This bounded replay admits only the fixture's same-base A and C case.
    // Guard a full final quartet of B in the scalar path, although the fourth
    // element is dead. The replacement never reads this extra half.
    ulong a=ulong(p.a)*16,b=ulong(p.b)*16,c=ulong(p.c)*16;
    ulong ae=a+2*p.M*p.K,be=b+2*(p.K*p.N+scalar),ce=c+2*p.M*p.N;
    if(ae>e[scalar?0:2].meta||be>e[scalar?1:0].meta||ce>e[scalar?2:1].meta)return 4;
    if(a<ce&&c<ae)return 5;
    return 0;
}
#define ARGS ABI,device uint4 *choice [[buffer(3)]],constant Check &proof [[buffer(4)]],uint2 expanded [[threadgroups_per_grid]]
#define GATE(S) uint reason=eligible(h,r,proof,expanded,S); \
    if(all(group==0)&&lane==0)*choice=uint4(reason?proof.gx:0,proof.gy,1,reason); \
    if(reason)return;
kernel void sgp08(ARGS){GATE(8) tileSame<true,2,false>(h,r,group,lane);}
kernel void mxp08(ARGS){GATE(8) tileSame<true,1,false>(h,r,group,lane);}
kernel void sgq08(ARGS){
    GATE(8) Matrix q=bound(h,r);
    if(8*group.x<q.m&&8*group.y<q.n)grid_block8<8,float,false>(q,group,sg,count,lane);
}
kernel void mpq16(ARGS){GATE(16) typedTensor<false,false,true>(h,r,group,lane);}
kernel void mpv16(ARGS){GATE(16) typedTensor<true,false,true>(h,r,group,lane);}
