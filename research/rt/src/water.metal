#include <metal_stdlib>
using namespace metal;

struct Record {
    device uint *out;
    texture2d<float, access::read> view;
    ulong length;
};
struct Bindings {
    constant uint *table;
};
static_assert(sizeof(Record)==24, "descriptor stride");
kernel void width_and_tag(constant Record *heap [[buffer(0)]],
                          constant Bindings &refs [[buffer(2)]],
                          uint group [[threadgroup_position_in_grid]],
                          uint lane [[thread_index_in_threadgroup]]) {
    const uint base=refs.table[0];
    const uint idx=((base+((lane & (IMAGES-1))<<5))>>5);
    auto view=heap[idx].view;
    const uint tag=as_type<uint>(view.read(uint2(lane,0)).x);
    heap[(base+1024)>>5].out[(group<<5)+lane]=tag | (view.get_width()-1);
}
