#!/bin/bash
# Build an offline bridge probe plus a one-workgroup synthetic differential test.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../.." && pwd)
out=${1:?supply a private output directory}
mkdir -p "$out"
{
    printf '%s\n' '#import <Foundation/Foundation.h>' '#import <Metal/Metal.h>' '#include <dlfcn.h>' '#include <stdatomic.h>' 'typedef uint64_t u64;'
    sed -n '/^#define ABI /p; /^struct init_args /p; /^struct pipeline_args /p; /^struct submit_args /p; /^struct wait_args /p; /^struct new_buffer_args /p; /^struct release_args /p' "$repo/tools/macos/metal-bridge.sh"
    cat <<'OBJC'
int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc == 6 && !strcmp(argv[1], "probe")) {
            id<MTLDevice> device = MTLCreateSystemDefaultDevice();
            if (!device) { fprintf(stderr, "no Metal device\n"); return 3; }
            NSError *error = nil;
            NSData *data = [NSData dataWithContentsOfFile:@(argv[2])];
            if (!data) return 2;
            dispatch_data_t blob = dispatch_data_create(data.bytes, data.length, nil, DISPATCH_DATA_DESTRUCTOR_DEFAULT);
            id<MTLLibrary> library = [device newLibraryWithData:blob error:&error];
            id<MTLFunction> fn = [library newFunctionWithName:@"main"];
            id<MTLComputePipelineState> p = fn ? [device newComputePipelineStateWithFunction:fn error:&error] : nil;
            if (!p) { fprintf(stderr, "%s\n", error.localizedDescription.UTF8String ?: "missing main"); return 2; }
            int n = atoi(argv[3]) * atoi(argv[4]) * atoi(argv[5]);
            printf("width=%lu shared=%lu max_threads=%lu\n",
                   p.threadExecutionWidth, p.staticThreadgroupMemoryLength, p.maxTotalThreadsPerThreadgroup);
            return n < 1 || n > p.maxTotalThreadsPerThreadgroup;
        }
        if (argc != 5) return 1;
        void *library = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
        if (!library) { fprintf(stderr, "%s\n", dlerror()); return 1; }
        uint32_t (**calls)(void *) = dlsym(library, "__wine_unix_call_funcs");
        _Atomic u64 completion = 0, errors = 0;
        struct init_args init = {.abi=ABI, .completion=(uintptr_t)&completion, .errors=(uintptr_t)&errors};
        if (!calls || calls[0](&init) || !init.ok) { fprintf(stderr, "%s\n", init.err); return 3; }
        NSData *program = [NSData dataWithContentsOfFile:@(argv[2])];
        unsigned char title[32];
        if (strlen(argv[3]) != 64 || !program) return 1;
        for (int i = 0; i < 32; i++) if (sscanf(argv[3] + 2*i, "%2hhx", &title[i]) != 1) return 1;
        struct pipeline_args pipe = {.dxil=(uintptr_t)program.bytes, .len=program.length, .title_hash=(uintptr_t)title};
        if (calls[6](&pipe) || !pipe.ok) { fprintf(stderr, "%s\n", pipe.err); return 2; }
        if (!strcmp(argv[4], "pso-only")) {
            printf("bridge created pipeline %llux%llux%llu\n", pipe.threads_x, pipe.threads_y, pipe.threads_z);
            id<MTLComputePipelineState> state = (__bridge id)(void *)(uintptr_t)pipe.handle;
            printf("bridge metadata width=%lu shared=%lu max_threads=%lu\n",
                   state.threadExecutionWidth, state.staticThreadgroupMemoryLength, state.maxTotalThreadsPerThreadgroup);
            return 0;
        }
        if (strcmp(argv[4], "synthetic-uint") || pipe.threads_x != 64 || pipe.threads_y != 1 || pipe.threads_z != 1)
            return 2;
        // The retained synthetic fixture reads heap slots 5/6 via a root CBV.
        enum { N = 64 * 4 };
        enum { INPUT, OUTPUT, ROOT, HEAP, SAMPLERS, BUFFERS };
        struct new_buffer_args b[BUFFERS] = {};
        for (int i = INPUT; i < BUFFERS; i++) {
            b[i].len = i == HEAP ? 7 * 24 : i >= ROOT ? 256 : N * 4;
            if (calls[16](&b[i]) || !b[i].ok) return 2;
        }
        uint32_t *input = (void *)(uintptr_t)b[INPUT].cpu;
        uint32_t *result = (void *)(uintptr_t)b[OUTPUT].cpu;
        for (int i = 0; i < N; i++) {
            input[i] = (uint32_t)i * 31337u + ((i & 1) ? 0x80000000u : 0u);
            result[i] = 0xdeadbeefu;
        }
        ((uint32_t *)(uintptr_t)b[ROOT].cpu)[4] = 5 * 32;
        u64 (*heap)[3] = (void *)(uintptr_t)b[HEAP].cpu;
        heap[5][0] = b[INPUT].gpu; heap[5][2] = N * 4;
        heap[6][0] = b[OUTPUT].gpu; heap[6][2] = N * 4;
        const u64 cbv[] = {b[ROOT].gpu, 0, 256};
        const u64 stream[] = {(12ull << 16) | 1, pipe.handle, b[HEAP].handle, b[SAMPLERS].handle,
                              (uintptr_t)cbv, sizeof cbv, 1, 1, 1, 64, 1, 1};
        struct submit_args submit = {.stream=(uintptr_t)stream, .words=sizeof stream/sizeof *stream};
        if (calls[7](&submit) || !submit.ok) { fprintf(stderr, "submit error %llu\n", submit.bad); return 2; }
        struct wait_args wait = {.serial=submit.serial, .timeout_ms=5000};
        if (calls[8](&wait) || wait.done < submit.serial || atomic_load(&completion) < submit.serial || atomic_load(&errors)) return 2;
        for (int i = 0; i < N; i++) {
            float value = (float)input[i];
            uint32_t bits;
            memcpy(&bits, &value, sizeof bits);
            if (result[i] != bits) {
                fprintf(stderr, "word %d mismatch %08x != %08x\n", i, result[i], bits);
                return 2;
            }
        }
        for (int i = INPUT; i < BUFFERS; i++) {
            struct release_args release = {.handle=b[i].handle};
            calls[5](&release);
        }
        struct release_args release = {.handle=pipe.handle};
        calls[5](&release);
        printf("synthetic uint output: %d words matched CPU\n", N);
        return 0;
    }
}
OBJC
} | /usr/bin/clang -arch x86_64 -O2 -fobjc-arc -framework Foundation -framework Metal -x objective-c - -o "$out/smoke"
