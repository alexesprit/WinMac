// Offline single-function archive writer. No command buffer or dispatch.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <stdio.h>

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    @autoreleasepool {
        NSError *error = nil;
        id<MTLDevice> device = MTLCreateSystemDefaultDevice();
        NSURL *input = [NSURL fileURLWithPath:@(argv[1])];
        id<MTLLibrary> library = [device newLibraryWithURL:input error:&error];
        MTLComputePipelineDescriptor *descriptor = [MTLComputePipelineDescriptor new];
        descriptor.computeFunction = [library newFunctionWithName:@"main"];
        if (!descriptor.computeFunction) {
            fprintf(stderr, "load %s: %s\n", argv[1], error.localizedDescription.UTF8String ?: "missing main");
            return 1;
        }
        id<MTLBinaryArchive> archive =
            [device newBinaryArchiveWithDescriptor:[MTLBinaryArchiveDescriptor new] error:&error];
        NSURL *output = [NSURL fileURLWithPath:@(argv[2])];
        if (!archive || ![archive addComputePipelineFunctionsWithDescriptor:descriptor error:&error] ||
            ![archive serializeToURL:output error:&error]) {
            fprintf(stderr, "archive %s: %s\n", argv[1], error.localizedDescription.UTF8String ?: "no archive");
            return 1;
        }
    }
    return 0;
}
