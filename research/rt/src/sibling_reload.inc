// Only reload the exact products committed to local disk in the first panel.
static void studyArchive(id<MTLDevice> gpu, MTLComputePipelineDescriptor *d, NSString *path) {
    NSString *prev=@(getenv("SIBLING_ARCHIVES"));
    NSString *input=[prev stringByAppendingPathComponent:path.lastPathComponent];
    NSData *old=[NSData dataWithContentsOfFile:input options:NSDataReadingMappedIfSafe error:nil];
    check(old.length && [old isEqualToData:[NSData dataWithContentsOfFile:path]],@"library mismatch");
    NSError *err=nil;
    NSString *local=[path stringByAppendingString:@".archive"];
    check([[NSFileManager defaultManager] copyItemAtPath:[input stringByAppendingString:@".archive"]
                                                  toPath:local error:&err],err.description);
    auto ad=[MTLBinaryArchiveDescriptor new];
    ad.url=[NSURL fileURLWithPath:local];
    id<MTLBinaryArchive> saved=[gpu newBinaryArchiveWithDescriptor:ad error:&err];
    check(saved!=nil,err.description);
    d.binaryArchives=@[saved];
}
