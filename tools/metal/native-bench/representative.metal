// Authored workloads using the dispatch and arithmetic patterns documented in
// research/VOTES.md, SHAPES.md, REPORT.md and DEVICE-READS.md.

#define WAVE WORDS, uint tid [[thread_position_in_threadgroup]]
template<bool reuse, bool branch>
inline uint wave64_loop(uint value, uint lane40, uint tid, threadgroup uint *votes) {
    uint halfID = tid / 32, result = 0;
    for (uint iter = 0; iter < 64; iter++) {
        bool active = branch ? iter < value : iter == value;
        uint local = uint(ulong(simd_ballot(active)));
        if ((tid & 31u) == 0) votes[halfID] = local;
        threadgroup_barrier(mem_flags::mem_threadgroup);
        uint lo = votes[0], hi = votes[1];
        if constexpr (!reuse) {
            uint repeated = uint(ulong(simd_ballot(active)));
            if ((tid & 31u) == 0) votes[2 + halfID] = repeated;
        }
        // The reuse comparison retains the same barrier schedule.
        threadgroup_barrier(mem_flags::mem_threadgroup);
        uint otherLo = reuse ? lo : votes[2], otherHi = reuse ? hi : votes[3];
        if constexpr (branch) {
            if ((lo | hi) != 0) result = ((result * 33u + lo) * 33u + otherHi) + lane40;
        } else if (active) {
            uint first = otherLo ? ctz(otherLo) : 32 + ctz(otherHi);
            result = popcount(lo) + popcount(hi) + (first << 8) + ((first ^ 53u) << 16);
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
    return result ^ tid;
}

#define WAVE64(NAME, REUSE, BRANCH) \
    kernel void NAME(WAVE) { \
        threadgroup uint votes[4]; \
        output[i] = wave64_loop<REUSE, BRANCH>(input[i], input[i-tid+40], tid, votes); \
    }
WAVE64(wave64_repeat, false, false)
WAVE64(wave64_reuse, true, false)
WAVE64(wave64_branch_repeat, false, true)
WAVE64(wave64_branch_reuse, true, true)

template<bool local>
inline uint tile_list(device const uint *input, uint tid, uint i, threadgroup uint &selected) {
    uint tile = i - tid;
    uint key = input[tile];
    if constexpr (!local) {
        if (tid == 0) selected = key;
        threadgroup_barrier(mem_flags::mem_threadgroup);
        key = selected;
    }
    // Two group-uniform light-list indices, with per-lane participation.
    uint lists = (key ^ (key >> 4)) & 3;
    uint mask = input[i] & 3;
    return (lists & mask) * (tid + 1);
}
kernel void tile_exchange(WAVE) {
    threadgroup uint key;
    output[i] = tile_list<false>(input, tid, i, key);
}
kernel void tile_lane_local(WAVE) {
    threadgroup uint key;
    output[i] = tile_list<true>(input, tid, i, key);
}

template<bool narrow, bool split>
inline uint high_word(device const uint *input, uint i) {
    uint wide = split || !narrow ? input[i] : 0;
    device const ushort *halves = reinterpret_cast<device const ushort *>(input);
    uint hi = narrow ? uint(halves[2*i+1]) : wide >> 16;
    return hi + (split ? 3u * (wide & 65535u) : 0u);
}
kernel void upper_wide(WORDS) { output[i] = high_word<false, false>(input, i); }
kernel void upper_narrow(WORDS) { output[i] = high_word<true, false>(input, i); }
kernel void upper_split_wide(WORDS) { output[i] = high_word<false, true>(input, i); }
kernel void upper_split_narrow(WORDS) { output[i] = high_word<true, true>(input, i); }

template<unsigned method>
inline uint indexed_chain(device const uint *input, uint idx) {
    device const uint *records = input + 64;
    device const uint4 *vectors = reinterpret_cast<device const uint4 *>(records);
    uint checksum = 0;
    for (uint step = 0; step < 8; step++) {
        if constexpr (method == 1) {
            uint4 row = vectors[idx];
            checksum += row.z + row.w;
            idx = row.y;
        } else {
            uint at = method == 2 ? input[idx >> 8] + (idx & 255u)*4 : idx*4;
            checksum += records[at+2] + records[at+3];
            idx = records[at+1];
        }
    }
    return (checksum ^ idx) & 0x7fffffffu;
}
kernel void indexed_scalar(WORDS) { output[i] = indexed_chain<0>(input, i & 16383u); }
kernel void indexed_vector(WORDS) { output[i] = indexed_chain<1>(input, i & 16383u); }
kernel void indexed_page_table(WORDS) { output[i] = indexed_chain<2>(input, i & 16383u); }

// One author-generated RGBA16Float backing buffer, with separate immutable
// operand ranges. Only the placement of texture-buffer fences changes.
#define VIEWS device const half4 *input [[buffer(0)]], device float4 *output [[buffer(1)]], \
    texture_buffer<half, access::read_write> view [[texture(0)]], uint i [[thread_position_in_grid]]
template<unsigned mode>
inline half4 view_load(device const half4 *input, texture_buffer<half, access::read_write> view,
                       uint pos) {
    if constexpr (mode == 3) return input[pos];
    if constexpr (mode == 1) view.fence();
    return view.read(pos);
}
template<unsigned steps, unsigned mode>
inline float4 textured_dot(device const half4 *input, texture_buffer<half, access::read_write> view,
                           uint i) {
    half4 acc = 0;
    if constexpr (mode == 2) view.fence();
    for (uint k = 0; k < steps; k += 4) {
        uint a = (i*9 + k) & 4092u, b = 4096 + ((i*13 + k) & 4092u);
        float4 a0 = float4(view_load<mode>(input, view, a));
        float4 a1 = float4(view_load<mode>(input, view, a+1));
        float4 a2 = float4(view_load<mode>(input, view, a+2));
        float4 a3 = float4(view_load<mode>(input, view, a+3));
        float4 b0 = float4(view_load<mode>(input, view, b));
        float4 b1 = float4(view_load<mode>(input, view, b+1));
        float4 b2 = float4(view_load<mode>(input, view, b+2));
        float4 b3 = float4(view_load<mode>(input, view, b+3));
        half4 first = half4(fma(a0, b0, float4(half4(a1*b1))));
        half4 second = half4(fma(a2, b2, float4(half4(a3*b3))));
        acc = half4(float4(acc) + float4(half4(float4(first) + float4(second))));
    }
    return float4(acc);
}

#define TEXTURED(N) \
    kernel void texture_none_##N(VIEWS) { output[i] = textured_dot<N,0>(input, view, i); } \
    kernel void texture_inner_##N(VIEWS) { output[i] = textured_dot<N,1>(input, view, i); } \
    kernel void texture_outer_##N(VIEWS) { output[i] = textured_dot<N,2>(input, view, i); } \
    kernel void texture_raw_##N(VIEWS) { output[i] = textured_dot<N,3>(input, view, i); }
TEXTURED(128)
TEXTURED(1536)

// A radius-four separable filter using the 256x256 RGBA16Float dimensions in
// the paired shadow-blur study. Both variants write the same two pixels.
inline float blur_sample(texture2d<half, access::read> view, int line, int pos, bool vertical) {
    uint z = uint(clamp(pos, 0, 255));
    return float(view.read(vertical ? uint2(line, z) : uint2(z, line)).x);
}
template<bool reuse, bool vertical>
inline float2 blur_pair(texture2d<half, access::read> view, uint i) {
    int pos = int(i % 128)*2, line = int(i / 128);
    constexpr float weights[] = {1, 8, 28, 56, 70, 56, 28, 8, 1};
    float2 acc = 0;
    float previous = reuse ? blur_sample(view, line, pos-4, vertical) : 0;
    for (int k = 0; k < 9; k++) {
        float first = reuse ? previous : blur_sample(view, line, pos+k-4, vertical);
        float second = blur_sample(view, line, pos+k-3, vertical);
        acc += float2(first, second) * weights[k];
        previous = second;
    }
    return acc / 256.0f;
}
#define BLUR(NAME, REUSE, VERTICAL) \
    kernel void NAME(device float2 *out [[buffer(1)]], texture2d<half, access::read> t [[texture(0)]], \
                     uint i [[thread_position_in_grid]]) { out[i] = blur_pair<REUSE,VERTICAL>(t, i); }
BLUR(blur_horizontal_independent, false, false)
BLUR(blur_horizontal_paired, true, false)
BLUR(blur_vertical_independent, false, true)
BLUR(blur_vertical_paired, true, true)

template<unsigned m, unsigned k, unsigned n, unsigned threads, bool shuffled>
inline void guest_shape(device const half *input, device float *output, uint batch, uint tid) {
    device const half *a = input + batch*(m*k+k*n);
    device const half *b = a + m*k;
    device float *out = output + batch*m*n;
    if constexpr (!shuffled) {
        for (uint cell = tid; cell < m*n; cell += threads) {
            uint row = cell/n, col = cell%n;
            half acc = 0;
            for (uint j = 0; j < k; j += 4) {
                half u = half(fma(float(a[row*k+j]), float(b[j*n+col]),
                    float(half(float(a[row*k+j+1])*float(b[(j+1)*n+col])))));
                half v = half(fma(float(a[row*k+j+2]), float(b[(j+2)*n+col]),
                    float(half(float(a[row*k+j+3])*float(b[(j+3)*n+col])))));
                acc = half(float(acc) + float(half(float(u) + float(v))));
            }
            out[cell] = float(acc);
        }
    } else {
        constexpr uint tileCols = (n+7)/8, tileRows = (m+7)/8;
        uint lane = tid % 32;
        for (uint tile = tid/32; tile < tileCols*tileRows; tile += threads/32) {
            uint row = tile/tileCols*8 + lane/4, col = tile%tileCols*8 + (lane%4)*2;
            half2 acc = 0;
            for (uint j = 0; j < k; j += 4) {
                half left = row < m ? a[row*k+j+lane%4] : half(0);
                ushort first = ushort(lane & ~3u);
                float a0 = float(simd_shuffle(left, first));
                float a1 = float(simd_shuffle(left, first+1));
                float a2 = float(simd_shuffle(left, first+2));
                float a3 = float(simd_shuffle(left, first+3));
                float2 v[4];
                for (uint l = 0; l < 4; l++) {
                    v[l].x = col < n ? float(b[(j+l)*n+col]) : 0;
                    v[l].y = col+1 < n ? float(b[(j+l)*n+col+1]) : 0;
                }
                half2 u = half2(fma(a0, v[0], float2(half2(a1*v[1]))));
                half2 w = half2(fma(a2, v[2], float2(half2(a3*v[3]))));
                acc = half2(float2(acc) + float2(half2(float2(u) + float2(w))));
            }
            if (row < m && col < n) out[row*n+col] = float(acc.x);
            if (row < m && col+1 < n) out[row*n+col+1] = float(acc.y);
        }
    }
}
#define SHAPE(NAME, M, K, N, TG) \
    kernel void shape_scalar_##NAME(device const half *in [[buffer(0)]], device float *out [[buffer(1)]], \
                    uint batch [[threadgroup_position_in_grid]], uint tid [[thread_index_in_threadgroup]]) { \
        guest_shape<M,K,N,TG,false>(in, out, batch, tid); \
    } \
    kernel void shape_shuffle_##NAME(device const half *in [[buffer(0)]], device float *out [[buffer(1)]], \
                    uint batch [[threadgroup_position_in_grid]], uint tid [[thread_index_in_threadgroup]]) { \
        guest_shape<M,K,N,TG,true>(in, out, batch, tid); \
    }
SHAPE(narrow, 9, 32, 3, 64)
SHAPE(wide, 50, 128, 32, 256)

template<bool cooperative>
inline void ambient_coefficients(device const float4 *cells, device float4 *out, uint point, uint lane) {
    float4 acc = 0;
    uint base = (point * 17u) & 4095u;
    if (cooperative || lane == 0) {
        for (uint j = lane; j < 2304; j += cooperative ? 32 : 1)
            acc += cells[(base+j)&4095u];
    }
    if constexpr (cooperative) acc = simd_sum(acc);
    if (lane == 0) out[point] = acc;
}
#define AMBIENT(NAME, COOPERATIVE) \
    kernel void NAME(device const float4 *in [[buffer(0)]], device float4 *out [[buffer(1)]], \
                     uint point [[threadgroup_position_in_grid]], uint lane [[thread_index_in_simdgroup]]) { \
        ambient_coefficients<COOPERATIVE>(in, out, point, lane); \
    }
AMBIENT(ambient_serial, false)
AMBIENT(ambient_simd, true)
