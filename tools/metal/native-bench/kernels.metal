#include <metal_stdlib>
#include <metal_simdgroup_matrix>
using namespace metal;

// Keep the tested rounding points independent of the compiler's default.
#pragma clang fp contract(off)

inline uint repaired_half(float value) {
    uint bits = as_type<uint>(value);
    uint magnitude = bits & 0x7fffffffu;
    uint converted = as_type<ushort>(half(value)) & 0x7fffu;
    uint nan = 0x7e00u | ((bits >> 13) & 0x3ffu);
    return ((bits >> 16) & 0x8000u) | (magnitude > 0x7f800000u ? nan : converted);
}

inline float half_left(uint bits) { return float(as_type<half>(ushort(bits))); }
inline float half_right(uint bits) { return half_left(bits >> 16); }

#define WORDS device const uint *input [[buffer(0)]], device uint *output [[buffer(1)]], \
    uint i [[thread_position_in_grid]]
#define REPAIR(NAME, EXPR) \
    kernel void NAME##_repaired(WORDS) { uint x = input[i]; output[i] = repaired_half(EXPR); } \
    kernel void NAME##_bare(WORDS) { uint x = input[i]; output[i] = as_type<ushort>(half(EXPR)); }

REPAIR(repair_add, half_left(x) + half_right(x))
REPAIR(repair_sub, half_left(x) - half_right(x))
REPAIR(repair_mul, half_left(x) * half_right(x))
REPAIR(repair_negate, -(half_left(x) + half_right(x)))
REPAIR(repair_raw, as_type<float>(x))

#define HALF_FMA(NAME, EXPR) \
    kernel void NAME(device const ushort *input [[buffer(0)]], device uint *output [[buffer(1)]], \
                     uint i [[thread_position_in_grid]]) { \
        half a = as_type<half>(input[3*i]); \
        half b = as_type<half>(input[3*i+1]); \
        half c = as_type<half>(input[3*i+2]); \
        output[i] = as_type<ushort>(half(EXPR)); \
    }

HALF_FMA(fma_half, fma(a, b, c))
HALF_FMA(fma_float, fma(float(a), float(b), float(c)))
HALF_FMA(fma_separate, float(half(float(a) * float(b))) + float(c))

#define UNARY(NAME, EXPR) \
    kernel void NAME(device const float *input [[buffer(0)]], device float *output [[buffer(1)]], \
                     uint i [[thread_position_in_grid]]) { float x = input[i]; output[i] = EXPR; }

UNARY(rcp_precise, 1.0f / x)
UNARY(rcp_fast, fast::divide(1.0f, x))
UNARY(rsqrt_precise, 1.0f / precise::sqrt(x))
UNARY(rsqrt_fast, fast::rsqrt(x))
UNARY(exp2_precise, precise::exp2(x))
UNARY(exp2_fast, fast::exp2(x))
UNARY(log2_precise, precise::log2(x))
UNARY(log2_fast, fast::log2(x))

#define SIMD WORDS, uint lane [[thread_index_in_simdgroup]]

kernel void sum_native(SIMD) { output[i] = simd_sum(input[i]); }
kernel void sum_shuffle(SIMD) {
    uint x = input[i];
    for (ushort step = 16; step > 0; step >>= 1) x += simd_shuffle_xor(x, step);
    output[i] = x;
}

kernel void prefix_native(SIMD) { output[i] = simd_prefix_exclusive_sum(input[i]); }
kernel void prefix_shuffle(SIMD) {
    uint original = input[i], x = original;
    for (ushort step = 1; step < 32; step <<= 1) {
        uint other = simd_shuffle_up(x, step);
        if (lane >= step) x += other;
    }
    output[i] = x - original;
}

kernel void ballot_native(SIMD) {
    uint x = input[i];
    uint mask = uint(ulong(simd_ballot((x & 3u) == 3u)));
    output[i] = (x & 1u) ? mask : 0;
}
kernel void ballot_shuffle(SIMD) {
    uint x = input[i];
    uint mask = (x & 3u) == 3u ? 1u << lane : 0;
    for (ushort step = 16; step > 0; step >>= 1) mask |= simd_shuffle_xor(mask, step);
    output[i] = (x & 1u) ? mask : 0;
}
kernel void ballot_conditional(SIMD) {
    uint x = input[i];
    uint mask = 0;
    if (x & 1u) mask = uint(ulong(simd_ballot((x & 2u) != 0)));
    output[i] = mask;
}

#define MATRIX device const half *input [[buffer(0)]], device float *output [[buffer(1)]], \
    uint group [[threadgroup_position_in_grid]], uint lane [[thread_index_in_simdgroup]]
constant uint width = 16;
constant uint cells = width * width;

inline float matrix_dot(device const half *a, device const half *b, uint row, uint col) {
    float acc = 0;
    for (uint k = 0; k < width; k++) acc = fma(float(a[row*width+k]), float(b[k*width+col]), acc);
    return acc;
}

inline float matrix_guest_dot(device const half *a, device const half *b, uint row, uint col) {
    // The quartet recurrence measured in research/MATRIX.md, with initial C = 0.
    half acc = 0;
    for (uint k = 0; k < width; k += 4) {
        half odd1 = half(float(a[row*width+k+1]) * float(b[(k+1)*width+col]));
        half odd2 = half(float(a[row*width+k+3]) * float(b[(k+3)*width+col]));
        half first = half(fma(float(a[row*width+k]), float(b[k*width+col]), float(odd1)));
        half second = half(fma(float(a[row*width+k+2]), float(b[(k+2)*width+col]), float(odd2)));
        acc = half(float(acc) + float(half(float(first) + float(second))));
    }
    return float(acc);
}

#define MATRIX_SCALAR(NAME, DOT) \
    kernel void NAME(MATRIX) { \
        device const half *a = input + group*2*cells; \
        for (uint i = lane; i < cells; i += 32) \
            output[group*cells+i] = DOT(a, a + cells, i/width, i%width); \
    }

MATRIX_SCALAR(matrix_scalar, matrix_dot)
MATRIX_SCALAR(matrix_guest_order, matrix_guest_dot)

kernel void matrix_simdgroup(MATRIX) {
    device const half *a = input + group*2*cells;
    device const half *b = a + cells;
    for (uint row = 0; row < width; row += 8) {
        for (uint col = 0; col < width; col += 8) {
            auto acc = make_filled_simdgroup_matrix<float,8,8>(0.0f);
            for (uint k = 0; k < width; k += 8) {
                simdgroup_half8x8 left, right;
                simdgroup_load(left, a + row*width+k, width);
                simdgroup_load(right, b + k*width+col, width);
                simdgroup_multiply_accumulate(acc, left, right, acc);
            }
            simdgroup_store(acc, output + group*cells+row*width+col, width);
        }
    }
}
