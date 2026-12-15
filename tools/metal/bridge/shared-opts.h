// Opt-in live contract for the f8425d3c03df62a0 combined MSC study.
// The rooted DXIL digests pin the entire shader, root layout and option set.
static const char shared_base[] = "fcf99e28c63723a4104dda50067ce291685bcb8b1a61b00471ee51fe21eab739";
static const char shared_variant[] = "530c37e6dfa714a1aaf160482254bfad353b1f6fa175e0a8f002ce69929fbb7f";
static const char shared_guard[] = "58f3b628bd6928f9cd27c7ba1eb7d9e6c70075cf51b3294a0c6180b04e75c5d4";
static char shared_pipeline_key, shared_guard_key;
static os_unfair_lock shared_lock = OS_UNFAIR_LOCK_INIT;
static NSMapTable<NSNumber *, id<MTLBuffer>> *shared_buffers;
static NSMapTable<NSNumber *, id<MTLTexture>> *shared_views;
static NSArray<NSNumber *> *shared_addresses;
static _Atomic u64 shared_completed;

static const char *shared_path(void)
{
    static const char *path;
    static dispatch_once_t once;
    dispatch_once(&once, ^{ path = getenv("WINMAC_SHARED_OPTS_DXIL"); });
    return path && *path ? path : NULL;
}

static BOOL shared_digest(const void *bytes, size_t size, const char *expected)
{
    unsigned char digest[CC_SHA256_DIGEST_LENGTH];
    char hex[sizeof(digest) * 2 + 1];
    CC_SHA256(bytes, (CC_LONG)size, digest);
    for (size_t i = 0; i < sizeof(digest); ++i) snprintf(hex + 2*i, 3, "%02x", digest[i]);
    return strcmp(hex, expected) == 0;
}

static BOOL shared_compatible(id<MTLComputePipelineState> p, id<MTLComputePipelineState> base)
{
    return p && p.threadExecutionWidth == base.threadExecutionWidth &&
        p.staticThreadgroupMemoryLength == base.staticThreadgroupMemoryLength &&
        p.maxTotalThreadsPerThreadgroup >= 256;
}

static void shared_prepare(const struct pipeline_args *a, id<MTLComputePipelineState> base)
{
    const char *path = shared_path();
    if (!path || a->len != 45632 || a->threads_x != 16 || a->threads_y != 16 || a->threads_z != 1 ||
        !shared_digest((const void *)(uintptr_t)a->dxil, a->len, shared_base)) return;
    NSData *dxil = [NSData dataWithContentsOfFile:@(path)];
    if (dxil.length != 45724 || !shared_digest(dxil.bytes, dxil.length, shared_variant)) {
        fprintf(stderr, "winmac_metal: shared-opts fallback variant digest\n");
        return;
    }
    char message[256] = "";
    NSString *reflection = nil;
    int cached = only_cached;
    only_cached = 0;
    id<MTLFunction> f = convert((u64)(uintptr_t)dxil.bytes, dxil.length, message, sizeof(message), &reflection);
    only_cached = cached;
    u64 threads[3];
    three(reflection, "tg_size", threads);
    NSError *error = nil;
    id<MTLComputePipelineState> p = f && threads[0] == 16 && threads[1] == 16 && threads[2] == 1
        ? [device newComputePipelineStateWithFunction:f error:&error] : nil;
    if (!shared_compatible(p, base)) {
        fprintf(stderr, "winmac_metal: shared-opts fallback variant pipeline %s %s\n",
                message, error.localizedDescription.UTF8String ?: "");
        return;
    }
    objc_setAssociatedObject(base, &shared_pipeline_key, p, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    fprintf(stderr, "winmac_metal: shared-opts ready shader=f8425d3c03df62a0\n");
    const char *guard_path = getenv("WINMAC_SHARED_OPTS_RANGE_AIR");
    if (!guard_path || !*guard_path) return;
    NSData *artifact = [NSData dataWithContentsOfFile:@(guard_path)];
    if (!artifact.length || artifact.length > UINT32_MAX ||
        !shared_digest(artifact.bytes, artifact.length, shared_guard)) {
        fprintf(stderr, "winmac_metal: shared-opts fallback range artifact digest\n");
        return;
    }
    error = nil;
    dispatch_data_t bytes = dispatch_data_create(artifact.bytes, artifact.length, NULL, DISPATCH_DATA_DESTRUCTOR_DEFAULT);
    id<MTLLibrary> lib = [device newLibraryWithData:bytes error:&error];
    id<MTLFunction> entry = [lib newFunctionWithName:@"main"];
    id<MTLComputePipelineState> guard = entry ? [device newComputePipelineStateWithFunction:entry error:&error] : nil;
    if (!shared_compatible(guard, base)) {
        fprintf(stderr, "winmac_metal: shared-opts fallback range pipeline %s\n", error.localizedDescription.UTF8String ?: "");
        return;
    }
    objc_setAssociatedObject(base, &shared_guard_key, guard, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    fprintf(stderr, "winmac_metal: shared-opts range guard ready shader=f8425d3c03df62a0\n");
}

static void shared_track_buffer(id<MTLBuffer> b)
{
    if (!shared_path()) return;
    os_unfair_lock_lock(&shared_lock);
    if (!shared_buffers) shared_buffers = [NSMapTable strongToWeakObjectsMapTable];
    [shared_buffers setObject:b forKey:@(b.gpuAddress)];
    shared_addresses = nil;
    os_unfair_lock_unlock(&shared_lock);
}

static void shared_track_view(id<MTLTexture> t)
{
    if (!shared_path()) return;
    os_unfair_lock_lock(&shared_lock);
    if (!shared_views) shared_views = [NSMapTable strongToWeakObjectsMapTable];
    [shared_views setObject:t forKey:@(t.gpuResourceID._impl)];
    os_unfair_lock_unlock(&shared_lock);
}

static id<MTLBuffer> shared_find_buffer(u64 gpu)
{
    os_unfair_lock_lock(&shared_lock);
    id<MTLBuffer> b = [shared_buffers objectForKey:@(gpu)];
    if (!b) {
        if (!shared_addresses) shared_addresses = [shared_buffers.keyEnumerator.allObjects sortedArrayUsingSelector:@selector(compare:)];
        NSUInteger lo = 0, hi = shared_addresses.count;
        while (lo < hi) {
            NSUInteger at = lo + (hi-lo)/2;
            if (shared_addresses[at].unsignedLongLongValue <= gpu) lo = at + 1;
            else hi = at;
        }
        if (lo) b = [shared_buffers objectForKey:shared_addresses[lo-1]];
    }
    os_unfair_lock_unlock(&shared_lock);
    return b && gpu >= b.gpuAddress && gpu - b.gpuAddress < b.length ? b : nil;
}

struct shared_range { u64 cpu, gpu, size, object, offset; };
static BOOL shared_range(id<MTLBuffer> b, u64 gpu, u64 size, struct shared_range *r)
{
    if (!b || b.storageMode != MTLStorageModeShared || !b.contents ||
        !size || gpu < b.gpuAddress || gpu - b.gpuAddress >= b.length ||
        size > b.length - (gpu - b.gpuAddress)) return NO;
    const u64 cpu = (u64)(uintptr_t)b.contents + (gpu - b.gpuAddress);
    mach_vm_address_t region = cpu;
    mach_vm_size_t length = 0;
    natural_t depth = 0;
    vm_region_submap_info_data_64_t info;
    mach_msg_type_number_t count = VM_REGION_SUBMAP_INFO_COUNT_64;
    do {
        count = VM_REGION_SUBMAP_INFO_COUNT_64;
        if (mach_vm_region_recurse(mach_task_self(), &region, &length, &depth,
                                   (vm_region_recurse_info_t)&info, &count) != KERN_SUCCESS) return NO;
        if (info.is_submap) ++depth;
    } while (info.is_submap);
    if (count < VM_REGION_SUBMAP_INFO_V2_COUNT_64 || !info.object_id_full ||
        info.shadow_depth || info.external_pager || region > cpu ||
        cpu-region >= length || size > length-(cpu-region)) {
        static _Atomic u64 details;
        if (atomic_fetch_add(&details, 1) < 6)
            fprintf(stderr, "winmac_metal: shared-opts backing bytes=%llu mapped=%llu shadow=%u pager=%u share=%u\n",
                    size, length, info.shadow_depth, info.external_pager, info.share_mode);
        return NO;
    }
    *r = (struct shared_range){cpu, gpu, size, info.object_id_full, info.offset + cpu-region};
    return YES;
}

static BOOL shared_overlap(u64 a, u64 n, u64 b, u64 m)
{
    return a <= b ? b-a < n : a-b < m;
}

struct shared_entry { u64 gpu, view, length; };
struct shared_args { uint32_t constants[8]; u64 types; };

static struct shared_entry shared_read_entry(const struct shared_entry *src)
{
    const u64 *words = (const u64 *)src;
    u64 length = __atomic_load_n(words+2, __ATOMIC_ACQUIRE);
    u64 gpu = __atomic_load_n(words, __ATOMIC_ACQUIRE);
    u64 view = __atomic_load_n(words+1, __ATOMIC_ACQUIRE);
    if (length != __atomic_load_n(words+2, __ATOMIC_ACQUIRE)) length = 0;
    return (struct shared_entry){gpu, view, length};
}

static const char *shared_snapshot(id<MTLBuffer> heap, struct shared_args *root,
                                   struct shared_entry entries[4], uint32_t flags[4],
                                   NSMutableArray *resources, BOOL *shared_output)
{
    const u64 offset = root->constants[4], slot = offset / 32;
    id<MTLBuffer> types = shared_find_buffer(root->types);
    if (!heap.contents || !types.contents || types.gpuAddress != root->types ||
        offset % 32 || slot > 2097151-3 ||
        (slot+4)*sizeof(*entries) > heap.length || (slot+4)*sizeof(*flags) > types.length)
        return "table";
    const struct shared_entry *src = (const struct shared_entry *)heap.contents + slot;
    const uint32_t *kinds = (const uint32_t *)types.contents + slot;
    struct shared_range ranges[4];
    for (unsigned i = 0; i < 4; ++i) {
        entries[i] = shared_read_entry(src+i);
        flags[i] = __atomic_load_n(kinds+i, __ATOMIC_ACQUIRE);
        struct shared_entry e = entries[i];
        const u64 length = e.length;
        id<MTLBuffer> b = nil;
        if (i < 3) {
            os_unfair_lock_lock(&shared_lock);
            id<MTLTexture> view = [shared_views objectForKey:@(e.view)];
            os_unfair_lock_unlock(&shared_lock);
            b = view.buffer;
            if (!b || view.textureType != MTLTextureTypeTextureBuffer ||
                (flags[i] != 8 && flags[i] != 0x80000008u) || flags[i] != flags[0] ||
                view.pixelFormat != (flags[i] == 8 ? MTLPixelFormatRGBA16Float : MTLPixelFormatRGBA16Uint) ||
                view.width * 8 != length || b.gpuAddress + view.bufferOffset != e.gpu) {
                static _Atomic u64 details;
                if (atomic_fetch_add(&details, 1) < 8)
                    fprintf(stderr, "winmac_metal: shared-opts view slot=%u fmt=%lu flags=%#x bytes=%llu\n",
                            i, (unsigned long)view.pixelFormat, flags[i], e.length);
                return "typed-view";
            }
            [resources addObject:view];
        } else {
            if (length < 32 || length > UINT32_MAX || flags[i] != 4) {
                static _Atomic u64 details;
                if (atomic_fetch_add(&details, 1) < 6)
                    fprintf(stderr, "winmac_metal: shared-opts constants flags=%#x bytes=%llu\n", flags[i], length);
                return "constants";
            }
            b = shared_find_buffer(e.gpu);
        }
        if (!shared_range(b, e.gpu, length, &ranges[i])) return "backing";
        [resources addObject:b];
        for (unsigned j = 0; j < i; ++j) {
            struct shared_range a = ranges[i], b = ranges[j];
            BOOL gpu = shared_overlap(a.gpu, a.size, b.gpu, b.size);
            BOOL cpu = shared_overlap(a.cpu, a.size, b.cpu, b.size);
            BOOL backing = a.object == b.object && shared_overlap(a.offset, a.size, b.offset, b.size);
            if (gpu || cpu || backing) {
                // The guarded shader can compare relative offsets only when
                // A and C start at the identical physical byte.
                if (j == 1 && i == 2 && gpu && cpu && backing && a.gpu == b.gpu &&
                    a.cpu == b.cpu && a.offset == b.offset && a.size == b.size &&
                    flags[i] == 0x80000008u && entries[j].view == e.view) {
                    *shared_output = YES;
                    continue;
                }
                static _Atomic u64 details;
                if (atomic_fetch_add(&details, 1) < 8)
                    fprintf(stderr, "winmac_metal: shared-opts overlap slots=%u,%u gpu=%d cpu=%d backing=%d "
                                    "same_base=%d bytes=%llu,%llu\n",
                            j, i, gpu, cpu, backing, a.gpu == b.gpu, b.size, a.size);
                return "alias";
            }
        }
    }
    for (unsigned i = 0; i < 4; ++i) {
        struct shared_entry current = shared_read_entry(src+i);
        if (memcmp(&entries[i], &current, sizeof(current)) || flags[i] != __atomic_load_n(kinds+i, __ATOMIC_ACQUIRE))
            return "descriptor changed";
    }
    return NULL;
}

static BOOL shared_dispatch(id<MTLCommandBuffer> commands, id<MTLComputeCommandEncoder> encoder,
                            id<MTLComputePipelineState> variant, id<MTLComputePipelineState> guard, const u64 *o)
{
    struct shared_args root;
    if (!o[1] || !o[3] || o[4] != sizeof(root) || !o[5] || !o[6] || o[7] != 1 ||
        o[8] != 16 || o[9] != 16 || o[10] != 1) return NO;
    memcpy(&root, (const void *)(uintptr_t)o[3], sizeof(root));
    NSMutableArray *resources = [NSMutableArray arrayWithObject:variant];
    struct { struct shared_entry entries[4]; uint32_t flags[4], status; } snapshot = {0};
    BOOL shared_output = NO;
    const char *fallback = shared_snapshot(OBJ(o[1]), &root, snapshot.entries, snapshot.flags, resources, &shared_output);
    if (!fallback && shared_output && (!guard || o[5] > UINT32_MAX || o[6] > UINT32_MAX))
        fallback = "range guard unavailable";
    if (fallback) {
        static _Atomic u64 seen;
        u64 n = atomic_fetch_add(&seen, 1) + 1;
        if ((n & (n-1)) == 0) fprintf(stderr, "winmac_metal: shared-opts fallback %s count=%llu\n", fallback, n);
        return NO;
    }
    // These private tables have no writers. All heap uses in this exact
    // shader are relative to this table base. The input data remains live.
    id<MTLBuffer> heap = [device newBufferWithBytes:&snapshot length:sizeof(snapshot) options:MTLResourceStorageModeShared];
    if (!heap) return NO;
    [resources addObject:heap];
    root.constants[4] = 0;
    root.types = heap.gpuAddress + sizeof(snapshot.entries);
    if (shared_output) {
        const u64 status = heap.gpuAddress + sizeof(snapshot.entries) + sizeof(snapshot.flags);
        memcpy(root.constants, &status, sizeof(status));
        root.constants[2] = (uint32_t)o[5];
        root.constants[3] = (uint32_t)o[6];
        [resources addObject:guard];
        [encoder useResource:heap usage:MTLResourceUsageRead | MTLResourceUsageWrite];
    }
    [encoder setComputePipelineState:shared_output ? guard : variant];
    [encoder setBuffer:heap offset:0 atIndex:0];
    [encoder setBytes:&root length:sizeof(root) atIndex:2];
    [encoder dispatchThreadgroups:MTLSizeMake(o[5], o[6], o[7]) threadsPerThreadgroup:MTLSizeMake(16, 16, 1)];
    [commands addCompletedHandler:^(id<MTLCommandBuffer> done) {
        (void)resources;
        if (done.status == MTLCommandBufferStatusCompleted) {
            if (shared_output) {
                const uint32_t *status = (const uint32_t *)((char *)heap.contents +
                    sizeof(snapshot.entries) + sizeof(snapshot.flags));
                if (*status != 1) {
                    static _Atomic u64 range_rejected;
                    u64 r = atomic_fetch_add(&range_rejected, 1) + 1;
                    if ((r & (r-1)) == 0) fprintf(stderr, "winmac_metal: shared-opts fallback GPU range proof count=%llu\n", r);
                    return;
                }
            }
            u64 n = atomic_fetch_add(&shared_completed, 1) + 1;
            if (n == 1 || n % 128 == 0) fprintf(stderr, "winmac_metal: shared-opts completed total=%llu\n", n);
        }
    }];
    return YES;
}
