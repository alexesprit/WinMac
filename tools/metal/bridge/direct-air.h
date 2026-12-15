// Experimental libraries are keyed by the SHA-256 of the exact rooted DXIL
// handed to MSC. That includes the specialization and serialized root.
static NSString *air_hex(const unsigned char digest[32])
{
    char hex[65];
    for (size_t i = 0; i < 32; i++) snprintf(hex + 2 * i, 3, "%02x", digest[i]);
    return [NSString stringWithUTF8String:hex];
}

static NSString *air_digest(const void *bytes, size_t length)
{
    if (!bytes || length > UINT32_MAX) return nil;
    unsigned char digest[CC_SHA256_DIGEST_LENGTH];
    CC_SHA256(bytes, (CC_LONG)length, digest);
    return air_hex(digest);
}

static NSString *air_env(const char *name)
{
    const char *s = getenv(name);
    return s && *s ? [NSString stringWithUTF8String:s] : nil;
}

static NSString *air_mode(void)
{
    static dispatch_once_t once;
    static NSString *mode;
    dispatch_once(&once, ^{
        NSString *value = air_env("WINMAC_DIRECT_AIR");
        if ([value isEqual:@"validated"] || [value isEqual:@"experimental"]) mode = value;
    });
    return mode;
}

static BOOL air_list_contains(NSString *list, NSString *shader, NSString *family)
{
    for (NSString *entry in [list componentsSeparatedByString:@","]) {
        NSString *name = [[entry stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet] lowercaseString];
        if ([name isEqual:shader] || [name isEqual:family.lowercaseString]) return YES;
    }
    return NO;
}

static id<MTLComputePipelineState> air_pipeline(id<MTLDevice> gpu, const void *bytes, size_t len,
                                              const unsigned char title_hash[32], NSArray *threads, NSString **identity)
{
    NSString *mode = air_mode();
    if (!mode) return nil;

    static dispatch_once_t once;
    static NSString *directory, *allow, *deny;
    static NSDictionary *entries;
    dispatch_once(&once, ^{
        directory = air_env("WINMAC_DIRECT_AIR_DIR");
        allow = air_env("WINMAC_DIRECT_AIR_ALLOW");
        deny = air_env("WINMAC_DIRECT_AIR_DENY");
        NSData *data = directory ? [NSData dataWithContentsOfFile:[directory stringByAppendingPathComponent:@"manifest-v1.json"]] : nil;
        id doc = data ? [NSJSONSerialization JSONObjectWithData:data options:0 error:nil] : nil;
        if ([doc isKindOfClass:NSDictionary.class] && [doc[@"version"] isEqual:@1] &&
            [doc[@"pipelines"] isKindOfClass:NSDictionary.class]) entries = doc[@"pipelines"];
        if (!entries) fprintf(stderr, "winmac_metal: direct-air fallback reason=manifest\n");
    });
    NSString *key = air_digest(bytes, len);
    NSString *title = air_hex(title_hash);
    NSString *entry = key ? [NSString stringWithFormat:@"%@:%@", title, key] : nil;
    id row = entry ? entries[entry] : nil;
    if (![row isKindOfClass:NSDictionary.class]) {
        if (entries) fprintf(stderr, "winmac_metal: direct-air fallback dxil=%s title=%s reason=unlisted\n", key.UTF8String ?: "?", title.UTF8String);
        return nil;
    }
    NSString *shader = row[@"shader"], *family = row[@"family"], *hash = row[@"metallib"];
    id buffer_mask = row[@"buffer_mask"];
    // Both compute layouts bind the resource heap at 0 and root arguments at 2.
    // The three-buffer layout also declares the sampler heap at 1.
    BOOL valid_buffer_mask = !buffer_mask ||
        ([buffer_mask isKindOfClass:NSNumber.class] &&
         ([buffer_mask isEqual:@5] || [buffer_mask isEqual:@7]));
    NSString *why = nil;
    if (![shader isKindOfClass:NSString.class] || ![family isKindOfClass:NSString.class] ||
        ![hash isKindOfClass:NSString.class] || hash.length != 64 ||
        [hash rangeOfCharacterFromSet:[[NSCharacterSet characterSetWithCharactersInString:@"0123456789abcdef"] invertedSet]].location != NSNotFound ||
        ![row[@"width"] isKindOfClass:NSNumber.class] || ![row[@"shared"] isKindOfClass:NSNumber.class] ||
        !valid_buffer_mask)
        why = @"manifest entry";
    else if (air_list_contains(deny, shader, family) || (allow && !air_list_contains(allow, shader, family)))
        why = @"filter";
    else if ([mode isEqual:@"validated"] && ![row[@"validated"] isEqual:@YES])
        why = @"fixture validation";
    else if (![threads isEqual:row[@"threads"]])
        why = @"threadgroup";
    if (why) {
        fprintf(stderr, "winmac_metal: direct-air fallback dxil=%s reason=%s\n", key.UTF8String, why.UTF8String);
        return nil;
    }

    NSString *file = [directory stringByAppendingPathComponent:[hash stringByAppendingPathExtension:@"metallib"]];
    NSData *data = [NSData dataWithContentsOfFile:file];
    if (!data || ![air_digest(data.bytes, data.length) isEqual:hash]) {
        fprintf(stderr, "winmac_metal: direct-air fallback shader=%s reason=artifact\n", shader.UTF8String);
        return nil;
    }
    NSError *error = nil;
    dispatch_data_t raw = dispatch_data_create(data.bytes, data.length, nil, DISPATCH_DATA_DESTRUCTOR_DEFAULT);
    id<MTLLibrary> library = [gpu newLibraryWithData:raw error:&error];
    id<MTLFunction> function = [library newFunctionWithName:@"main"];
    id<MTLComputePipelineState> pipeline = nil;
    if (function && buffer_mask) {
        MTLComputePipelineDescriptor *descriptor = [MTLComputePipelineDescriptor new];
        descriptor.computeFunction = function;
        MTLComputePipelineReflection *reflection = nil;
        pipeline = [gpu newComputePipelineStateWithDescriptor:descriptor options:MTLPipelineOptionBindingInfo
                                                  reflection:&reflection error:&error];
        if (pipeline) {
            unsigned found = 0;
            for (id<MTLBinding> binding in reflection.bindings) {
                if (binding.type != MTLBindingTypeBuffer || binding.index >= 3 || (found & (1u << binding.index))) {
                    found = 0;
                    break;
                }
                found |= 1u << binding.index;
            }
            if (found != [buffer_mask unsignedIntValue]) {
                fprintf(stderr, "winmac_metal: direct-air fallback shader=%s reason=binding reflection\n", shader.UTF8String);
                return nil;
            }
        }
    } else if (function) {
        pipeline = [gpu newComputePipelineStateWithFunction:function error:&error];
    }
    NSUInteger count = [threads[0] unsignedIntegerValue] * [threads[1] unsignedIntegerValue] * [threads[2] unsignedIntegerValue];
    if (!pipeline || count > pipeline.maxTotalThreadsPerThreadgroup || pipeline.threadExecutionWidth != [row[@"width"] unsignedIntegerValue] ||
        pipeline.staticThreadgroupMemoryLength != [row[@"shared"] unsignedIntegerValue]) {
        fprintf(stderr, "winmac_metal: direct-air fallback shader=%s reason=pipeline %s\n",
                shader.UTF8String, error.localizedDescription.UTF8String ?: "function or pipeline metadata mismatch");
        return nil;
    }
    *identity = shader;
    return pipeline;
}

static char air_shader_key;

static BOOL workload_on(void)
{
    static dispatch_once_t once;
    static BOOL enabled;
    dispatch_once(&once, ^{ enabled = air_env("WINMAC_SHADER_WORKLOAD") != nil || [air_env("WINMAC_WORKLOAD_STATS") isEqual:@"1"]; });
    return enabled;
}

// One bucket per pipeline per submission. The completion handler counts only
// successful command buffers. Indirect records include GPU-clamped zero work.
static void workload_add(NSMutableDictionary *hits, u64 handle, unsigned kind, u64 count)
{
    if (!hits || !handle) return;
    NSNumber *key = @(handle);
    NSMutableData *data = hits[key];
    if (!data) hits[key] = data = [NSMutableData dataWithLength:4 * sizeof(u64)];
    ((u64 *)data.mutableBytes)[kind] += count;
}

static void workload_done(NSDictionary *hits, u64 air_direct, u64 air_indirect)
{
    static os_unfair_lock lock = OS_UNFAIR_LOCK_INIT;
    static NSMutableDictionary *totals;
    static u64 start, reported, direct, indirect;
    if (!hits.count && !air_direct && !air_indirect) return;

    os_unfair_lock_lock(&lock);
    if (!totals) totals = [NSMutableDictionary new];
    for (NSNumber *key in hits) {
        const u64 *counts = [hits[key] bytes];
        for (unsigned kind = 0; kind < 4; kind++)
            if (counts[kind]) workload_add(totals, key.unsignedLongLongValue, kind, counts[kind]);
    }
    direct += air_direct;
    indirect += air_indirect;
    u64 now = now_ns();
    if (!start) start = now;
    if (now - reported >= 5000000000ull) {
        fprintf(stderr, "winmac_metal: shader workload interval start_ms=%llu end_ms=%llu\n",
                reported ? (reported - start) / 1000000ull : 0, (now - start) / 1000000ull);
        for (NSNumber *key in totals) {
            const u64 *c = [totals[key] bytes];
            fprintf(stderr, "winmac_metal: shader workload handle=0x%llx dispatch=%llu indirect_dispatch_slots=%llu draw=%llu indirect_draw_slots=%llu\n",
                    key.unsignedLongLongValue, c[0], c[1], c[2], c[3]);
        }
        [totals removeAllObjects];
        if (direct || indirect)
            fprintf(stderr, "winmac_metal: direct-air completed direct=%llu indirect_slots=%llu\n", direct, indirect);
        direct = indirect = 0;
        reported = now;
    }
    os_unfair_lock_unlock(&lock);
}
