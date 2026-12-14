#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
work=$(mktemp -d "${TMPDIR:-/tmp}/winmac-ambient.XXXXXX")
trap 'rm -f "$work/check" "$work/matrix.h"; rmdir "$work"' EXIT
sh tools/macos/matmul-source.sh | tee "$work/matrix.h" >/dev/null
{
    sed -n '/^#import <AppKit\/AppKit.h>/,/^OBJC$/ { /^OBJC$/!p; }' tools/macos/metal-bridge.sh
    cat <<'OBJC'
#include <assert.h>

int main(int argc, char **argv)
{
    @autoreleasepool {
        assert(argc == 2);
        BOOL reuse_depth = atoi(argv[1]);
        device = MTLCreateSystemDefaultDevice();
        queue = [device newCommandQueue];
        id<MTLComputePipelineState> regular = ambient_pipeline(3);
        id<MTLComputePipelineState> scalar = reuse_depth ? cached_gather : regular;
        assert(queue && scalar && ambient_simd_gather[reuse_depth]);
        assert((ambient_depth != nil) == reuse_depth);

        float (*cells)[4] = ambient_cells.contents;
        for (int i = 0; i < 2304; i++) {
            cells[i][0] = 0.5f + (i % 13) / 32.0f;
            cells[i][1] = 1.0f + (i % 11) / 32.0f;
            cells[i][2] = 0.75f + (i % 7) / 32.0f;
            cells[2305 + i][0] = (i % 48 - 24) / 10.0f;
            cells[2305 + i][1] = (i / 48 - 24) / 10.0f;
            cells[2305 + i][2] = 0.5f;
            cells[2305 + i][3] = 0.25f;

        }
        MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatR32Float
            width:16 height:16 mipmapped:NO];
        desc.storageMode = MTLStorageModeShared;
        id<MTLTexture> depth = [device newTextureWithDescriptor:desc];
        float samples[256];
        for (int i = 0; i < 256; i++) samples[i] = 0.4f + (i % 9) / 32.0f;
        [depth replaceRegion:MTLRegionMake2D(0, 0, 16, 16) mipmapLevel:0
            withBytes:samples bytesPerRow:16 * sizeof(float)];
        struct {
            float level, strength, radius, near_z, tan_y, follow, most;
            uint32_t width, height;
            uint32_t rest[20];
        } params = {.near_z = 0.25f, .tan_y = 1.0f, .width = 16, .height = 16};
        id<MTLBuffer> depths[2] = {nil, nil};
        if (reuse_depth) {
            for (int i = 0; i < 2; i++)
                depths[i] = [device newBufferWithLength:ambient_depth.length options:MTLResourceStorageModeShared];
        }
        float coefficients[2][2][8][12];
        for (int simd = 0; simd < 2; simd++) {
            id<MTLCommandBuffer> commands = [queue commandBuffer];
            id<MTLComputeCommandEncoder> compute = [commands computeCommandEncoder];
            [compute setComputePipelineState:simd ? ambient_simd_gather[reuse_depth] : scalar];
            [compute setBuffer:ambient_cells offset:0 atIndex:0];
            [compute setBuffer:ambient_points offset:0 atIndex:1];
            [compute setBytes:&params length:sizeof(params) atIndex:2];
            if (reuse_depth) [compute setBuffer:depths[simd] offset:0 atIndex:3];
            [compute setTexture:depth atIndex:1];
            [compute dispatchThreadgroups:simd ? MTLSizeMake(8, 2, 1) : MTLSizeMake(1, 1, 1)
                     threadsPerThreadgroup:simd ? MTLSizeMake(32, 1, 1) : MTLSizeMake(8, 2, 1)];
            [compute endEncoding];
            [commands commit];
            [commands waitUntilCompleted];
            assert(commands.status == MTLCommandBufferStatusCompleted);
            const float (*points)[12] = ambient_points.contents;
            for (int y = 0; y < 2; y++) memcpy(coefficients[simd][y], points + y * 160, sizeof(coefficients[simd][y]));
        }
        for (int y = 0; y < 2; y++) {
            for (int x = 0; x < 8; x++) {
                assert(coefficients[0][y][x][3] > 0.0f);
                for (int i = 0; i < 12; i++)
                    assert(fabsf(coefficients[0][y][x][i] - coefficients[1][y][x][i]) < 0.0001f);
                if (reuse_depth) {
                    float previous = ((const float *)depths[0].contents)[y * 160 + x];
                    assert(previous > 0.0f && previous == ((const float *)depths[1].contents)[y * 160 + x]);
                }
            }
        }
    }
}
OBJC
} | /usr/bin/clang -arch x86_64 -mmacosx-version-min=15.0 -fobjc-arc -x objective-c - \
    -iquote "$work" -iquote tools/metal/bridge -iquote tools/metal/frame-replay \
    -framework Metal -framework MetalFX -framework QuartzCore -framework Foundation -framework AppKit -o "$work/check"
for depth in 0 1; do
    WINMAC_METAL_AMBIENT_SIMD_GATHER=1 WINMAC_METAL_AMBIENT_DEPTH_CACHE="$depth" \
        WINMAC_METAL_AMBIENT_RECIP=1 WINMAC_METAL_AMBIENT_UNROLL=1 WINMAC_METAL_AMBIENT_CACHED_GROUPS=1 \
        "$work/check" "$depth"
done
echo 'Ambient SIMD coefficients and depth agree with the upstream gather'
