#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
// Strict read of the replay's archived descriptor, without regenerating it.
// First two arguments are the fixed group dimensions.
int main(int argc,char **argv) { @autoreleasepool {
    if (argc < 4) return 2;
    id<MTLDevice> gpu=MTLCreateSystemDefaultDevice();
    if (!gpu) return 3;
    const MTLSize size=MTLSizeMake(atoi(argv[1]),atoi(argv[2]),1);
    printf("library,x,y,simd,max_threads,tg_bytes\n");
    for (int i=3;i<argc;i++) @autoreleasepool {
        NSError *err=nil;
        NSString *path=@(argv[i]);
        id<MTLLibrary> l=[gpu newLibraryWithURL:[NSURL fileURLWithPath:path] error:&err];
        if (l.functionNames.count != 1) { NSLog(@"%@ %@",path,err); return 4; }
        MTLBinaryArchiveDescriptor *ad=[MTLBinaryArchiveDescriptor new];
        ad.url=[NSURL fileURLWithPath:[path stringByAppendingString:@".archive"]];
        id<MTLBinaryArchive> a=[gpu newBinaryArchiveWithDescriptor:ad error:&err];
        if (!a) { NSLog(@"%@ %@",path,err); return 5; }
        MTLComputePipelineDescriptor *d=[MTLComputePipelineDescriptor new];
        d.computeFunction=[l newFunctionWithName:l.functionNames.firstObject];
        d.requiredThreadsPerThreadgroup=size;
        d.maxTotalThreadsPerThreadgroup=size.width*size.height;
        d.binaryArchives=@[a];
        id<MTLComputePipelineState> ps=[gpu newComputePipelineStateWithDescriptor:d
            options:MTLPipelineOptionFailOnBinaryArchiveMiss reflection:nil error:&err];
        if (!ps) { NSLog(@"%@ %@",path,err); return 6; }
        printf("%s,%lu,%lu,%lu,%lu,%lu\n",path.lastPathComponent.UTF8String,size.width,size.height,
               ps.threadExecutionWidth,ps.maxTotalThreadsPerThreadgroup,ps.staticThreadgroupMemoryLength);
    }
} }
