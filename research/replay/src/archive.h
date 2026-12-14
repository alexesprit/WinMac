// Keep the replay descriptor. Serialize and re-open via strict archive lookup.
static void studyArchive(id<MTLDevice> gpu, MTLComputePipelineDescriptor *d,NSString *path) {
    NSError *err=nil;
    d.binaryArchives=@[];
    id<MTLBinaryArchive> a=[gpu newBinaryArchiveWithDescriptor:[MTLBinaryArchiveDescriptor new] error:&err];
    check([a addComputePipelineFunctionsWithDescriptor:d error:&err],err.description);
    MTLBinaryArchiveDescriptor *ad=[MTLBinaryArchiveDescriptor new];
    ad.url=[NSURL fileURLWithPath:[path stringByAppendingString:@".archive"]];
    check([a serializeToURL:ad.url error:&err],err.description);
    id<MTLBinaryArchive> saved=[gpu newBinaryArchiveWithDescriptor:ad error:&err];
    check(saved!=nil,err.description);
    d.binaryArchives=@[saved];
}
