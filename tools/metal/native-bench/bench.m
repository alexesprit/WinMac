// Reuse the converter API and raw-resource layout used by the existing probes.
#define main msc_probes_main
#include "../msc-probes/msc_probes.m"
#undef main
#include <CommonCrypto/CommonDigest.h>
#include <math.h>
#include <time.h>

static unsigned appleFamily, samples, warmups;
static bool quick, failed, batchShort;
static double warmupTimeout;
static NSMutableArray *results;
static NSString *work;
static const uint32_t seed = 0x18c05f21u, sentinel = 0xdeadbeefu;
static const double numericAbsoluteLimit = 2e-6, numericRelativeLimit = 2e-5;
static const unsigned warmupBlockRounds = 8, warmupStableBlocks = 3;
static const double warmupBlockSeconds = 0.04, warmupMedianSpreadLimit = 0.03;
static const unsigned shortBatchSize = 8;
static const double shortBaselineLimitUs = 50;
static const unsigned driftBlocks = 4;
static const double driftSpreadLimitPct = 3;

static void require(bool condition, NSString *message) {
    if (!condition) {
        fprintf(stderr, "%s\n", message.UTF8String);
        exit(2);
    }
}

static NSString *env(const char *key) {
    const char *value = getenv(key);
    return value ? @(value) : @"";
}

static NSString *sha256(NSData *data) {
    unsigned char bytes[CC_SHA256_DIGEST_LENGTH];
    CC_SHA256(data.bytes, (CC_LONG)data.length, bytes);
    NSMutableString *hex = [NSMutableString string];
    for (unsigned i = 0; i < sizeof bytes; i++) [hex appendFormat:@"%02x", bytes[i]];
    return hex;
}

static id<MTLComputePipelineState> pipeline(id<MTLLibrary> library, NSString *name,
                                            NSError **error) {
    id<MTLFunction> f = [library newFunctionWithName:name];
    return f ? [dev newComputePipelineStateWithFunction:f error:error] : nil;
}

static id<MTLComputePipelineState> dxilPipeline(NSData *data, NSString *name,
                                               NSMutableDictionary *metadata) {
    RootParameter1 rp = {KIND_CONSTANTS, 0, {0, 0, 8, 0}, VIS_ALL, 0};
    P root = make_root(&rp, 1, NULL, 0, HEAP_DIRECT);
    P input = msc.object_from_dxil(data.bytes, data.length, 0);
    P compiler = msc.compiler_create(), error = NULL;
    require(root && input && compiler, @"Could not initialize the converter");
    msc.set_root_signature(compiler, root);
    msc.set_gpu_family(compiler, appleFamily);
    msc.set_compat(compiler, 2 | 4 | 16 | 0x80 | 0x600);
    msc.set_entry(compiler, "winmac_main");
    P object = msc.compile(compiler, NULL, input, &error);
    require(object != NULL, [NSString stringWithFormat:@"%@: converter error %u", name,
                             error ? msc.error_code(error) : 0]);
    P lib = msc.metallib_create();
    require(lib && msc.get_metallib(object, STAGE_COMPUTE, lib), @"Missing compute metallib");
    NSMutableData *bytes = [NSMutableData dataWithLength:msc.metallib_size(lib)];
    msc.metallib_bytes(lib, bytes.mutableBytes);
    msc.metallib_destroy(lib);
    msc.object_destroy(object);
    msc.object_destroy(input);
    msc.compiler_destroy(compiler);
    msc.root_signature_destroy(root);
    metadata[@"dxil_bytes"] = @(data.length);
    metadata[@"dxil_sha256"] = sha256(data);
    metadata[@"metallib_bytes"] = @(bytes.length);
    metadata[@"metallib_sha256"] = sha256(bytes);
    NSError *psError = nil;
    id<MTLFunction> f = function(bytes);
    id<MTLComputePipelineState> ps = f ? [dev newComputePipelineStateWithFunction:f error:&psError] : nil;
    require(ps != nil, [NSString stringWithFormat:@"%@: %@", name, psError ?: @"missing Metal function"]);
    return ps;
}

static id<MTLBuffer> buffer(size_t size) {
    id<MTLBuffer> b = [dev newBufferWithLength:size options:MTLResourceStorageModeShared];
    require(b != nil, @"Could not allocate a Metal buffer");
    return b;
}

static double dispatch(id<MTLComputePipelineState> ps, id<MTLBuffer> input,
                       NSArray<id<MTLBuffer>> *outputs, NSArray<id<MTLBuffer>> *heaps, id<MTLBuffer> dummy,
                       id<MTLTexture> texture,
                       unsigned groups, unsigned threads) {
    id<MTLCommandBuffer> cb = [queue commandBuffer];
    id<MTLComputeCommandEncoder> e = [cb computeCommandEncoder];
    require(e != nil, @"Could not create a compute encoder");
    [e setComputePipelineState:ps];
    if (heaps) {
        uint32_t root[8] = {};
        [e setBuffer:dummy offset:0 atIndex:1];
        [e setBytes:root length:sizeof root atIndex:2];
        [e useResource:input usage:MTLResourceUsageRead];
    } else {
        [e setBuffer:input offset:0 atIndex:0];
        if (texture) [e setTexture:texture atIndex:0];
    }
    for (NSUInteger i = 0; i < outputs.count; i++) {
        if (heaps) {
            [e setBuffer:heaps[i] offset:0 atIndex:0];
            [e useResource:outputs[i] usage:MTLResourceUsageWrite];
        } else {
            [e setBuffer:outputs[i] offset:0 atIndex:1];
        }
        [e dispatchThreadgroups:MTLSizeMake(groups, 1, 1)
          threadsPerThreadgroup:MTLSizeMake(threads, 1, 1)];
    }
    [e endEncoding];
    [cb commit];
    [cb waitUntilCompleted];
    require(cb.status == MTLCommandBufferStatusCompleted,
            [NSString stringWithFormat:@"GPU dispatch failed: %@", cb.error]);
    double duration = cb.GPUEndTime - cb.GPUStartTime;
    require(cb.GPUStartTime > 0 && isfinite(duration) && duration > 0,
            @"Metal GPU timestamps are unavailable");
    return duration * 1e6;
}

static float wordFloat(uint32_t bits) { float f; memcpy(&f, &bits, sizeof f); return f; }
static uint32_t floatWord(float f) { uint32_t bits; memcpy(&bits, &f, sizeof bits); return bits; }
static uint16_t halfWord(double x) { _Float16 h = x; uint16_t bits; memcpy(&bits, &h, sizeof bits); return bits; }
static float halfFloat(uint16_t bits) { _Float16 h; memcpy(&h, &bits, sizeof bits); return h; }

typedef enum { Bits, Half, Float } OutputType;

static NSDictionary *compare(const uint32_t *actual, const uint32_t *expected,
                             unsigned words, OutputType type) {
    unsigned different = 0, nonfinite = 0, finite = 0;
    double maxAbs = 0, maxRel = 0, sumSquared = 0;
    NSDictionary *first = nil;
    for (unsigned i = 0; i < words; i++) {
        uint32_t a = actual[i], b = expected[i];
        if (a != b) {
            different++;
            if (!first) first = @{@"word_index": @(i), @"actual": @(a), @"expected": @(b)};
        }
        if (type == Bits) continue;
        double x = type == Half ? halfFloat(a) : wordFloat(a);
        double y = type == Half ? halfFloat(b) : wordFloat(b);
        if (!isfinite(x) || !isfinite(y)) {
            if (a != b) nonfinite++;
            continue;
        }
        double absError = fabs(x - y);
        maxAbs = fmax(maxAbs, absError);
        // A zero reference contributes to absolute error only.
        if (y != 0) maxRel = fmax(maxRel, absError / fabs(y));
        sumSquared += absError * absError;
        finite++;
    }
    NSMutableDictionary *out = [@{@"different_words": @(different),
        @"first_difference": first ?: NSNull.null} mutableCopy];
    if (type != Bits) {
        out[@"max_absolute_error"] = @(maxAbs);
        out[@"max_relative_error_nonzero_reference"] = @(maxRel);
        out[@"rmse"] = finite ? @(sqrt(sumSquared / finite)) : NSNull.null;
        out[@"nonfinite_bit_mismatches"] = @(nonfinite);
    }
    return out;
}

static double sortedMedian(NSArray<NSNumber *> *ordered) {
    NSUInteger n = ordered.count;
    return (ordered[(n-1)/2].doubleValue + ordered[n/2].doubleValue) / 2;
}

static NSDictionary *sampleDistribution(NSArray<NSNumber *> *raw, NSString *unit) {
    NSArray<NSNumber *> *ordered = [raw sortedArrayUsingSelector:@selector(compare:)];
    NSUInteger n = ordered.count;
    return @{[@"samples_" stringByAppendingString:unit]: raw,
             [@"median_" stringByAppendingString:unit]: @(sortedMedian(ordered)),
             [@"p10_" stringByAppendingString:unit]: ordered[(n-1)/10],
             [@"p90_" stringByAppendingString:unit]: ordered[(n-1)*9/10]};
}

static NSArray<NSNumber *> *chronologicalMedians(NSArray<NSNumber *> *raw) {
    NSMutableArray *medians = [NSMutableArray arrayWithCapacity:driftBlocks];
    for (unsigned block = 0; block < driftBlocks; block++) {
        NSUInteger start = raw.count * block / driftBlocks;
        NSUInteger end = raw.count * (block + 1) / driftBlocks;
        NSArray<NSNumber *> *ordered = [[raw subarrayWithRange:NSMakeRange(start, end - start)]
                                        sortedArrayUsingSelector:@selector(compare:)];
        [medians addObject:@(sortedMedian(ordered))];
    }
    return medians;
}

static NSDictionary *timedMeasurements(NSArray<NSNumber *> *raw) {
    NSMutableDictionary *timing = [sampleDistribution(raw, @"us") mutableCopy];
    NSArray<NSNumber *> *medians = chronologicalMedians(raw);
    double low = INFINITY, high = 0;
    for (NSNumber *median in medians) {
        low = fmin(low, median.doubleValue);
        high = fmax(high, median.doubleValue);
    }
    double spread = 100 * (high - low) / low;
    timing[@"drift"] = @{
        @"block_medians_us": medians,
        @"first_to_last_pct": @(100 * (medians.lastObject.doubleValue / medians.firstObject.doubleValue - 1)),
        @"block_median_spread_pct": @(spread),
        @"flagged": spread > driftSpreadLimitPct ? @YES : @NO,
    };
    return timing;
}

static NSDictionary *pairedDeltas(NSArray<NSNumber *> *raw, NSArray<NSNumber *> *reference,
                                  NSString *referenceName, unsigned dispatches) {
    NSMutableArray *absolute = [NSMutableArray arrayWithCapacity:raw.count];
    NSMutableArray *relative = [NSMutableArray arrayWithCapacity:raw.count];
    for (NSUInteger i = 0; i < raw.count; i++) {
        double base = reference[i].doubleValue, delta = raw[i].doubleValue - base;
        [absolute addObject:@(delta / dispatches)];
        [relative addObject:@(100 * delta / base)];
    }
    return @{@"reference": referenceName,
             @"absolute": sampleDistribution(absolute, @"us"),
             @"relative": sampleDistribution(relative, @"pct"),
             @"relative_block_medians_pct": chronologicalMedians(relative)};
}

static NSArray *identicalCodeControls(NSArray<NSDictionary *> *variants, NSArray *times,
                                      unsigned dispatches) {
    NSMutableArray *controls = [NSMutableArray array];
    for (NSUInteger v = 1; v < variants.count; v++) {
        NSDictionary *candidate = variants[v];
        NSString *key = candidate[@"metallib_sha256"] ? @"metallib_sha256" : @"kernel";
        for (NSUInteger ref = 0; ref < v; ref++) {
            if (![candidate[key] isEqual:variants[ref][key]]) continue;
            [controls addObject:@{@"variant": candidate[@"name"], @"identical_by": key,
                @"paired_delta": pairedDeltas(times[v], times[ref], variants[ref][@"name"], dispatches)}];
            break;
        }
    }
    return controls;
}

static void printTiming(const char *mode, NSDictionary *timing, NSDictionary *paired) {
    NSDictionary *drift = timing[@"drift"], *relative = paired[@"relative"];
    fprintf(stderr, "    %s %.2f µs | paired vs %s %+.2f%% [p10 %+.2f%%, p90 %+.2f%%]",
            mode, [timing[@"median_us"] doubleValue], [paired[@"reference"] UTF8String],
            [relative[@"median_pct"] doubleValue], [relative[@"p10_pct"] doubleValue],
            [relative[@"p90_pct"] doubleValue]);
    fprintf(stderr, " | blocks");
    for (NSNumber *median in drift[@"block_medians_us"]) fprintf(stderr, " %.2f", median.doubleValue);
    fprintf(stderr, " µs (spread %.1f%%)%s\n", [drift[@"block_median_spread_pct"] doubleValue],
            [drift[@"flagged"] boolValue] ? " DRIFT" : "");
}

static void printControls(const char *mode, NSArray<NSDictionary *> *controls) {
    for (NSDictionary *control in controls) {
        NSDictionary *paired = control[@"paired_delta"], *relative = paired[@"relative"];
        fprintf(stderr, "  %s identical-code control %s vs %s | paired %+.2f%% [p10 %+.2f%%, p90 %+.2f%%]\n",
                mode, [control[@"variant"] UTF8String], [paired[@"reference"] UTF8String],
                [relative[@"median_pct"] doubleValue], [relative[@"p10_pct"] doubleValue],
                [relative[@"p90_pct"] doubleValue]);
    }
}

typedef void (^DispatchRound)(unsigned round, NSArray<NSMutableArray<NSNumber *> *> *times);

static DispatchRound timingRound(NSArray<id<MTLComputePipelineState>> *pipelines,
                                 id<MTLBuffer> input, NSArray<id<MTLBuffer>> *outputs,
                                 NSArray<id<MTLBuffer>> *heaps, id<MTLBuffer> dummy,
                                 id<MTLTexture> texture, unsigned groups, unsigned threads) {
    // Rotate and reverse starting positions. Every variant gets one command buffer per round.
    return ^(unsigned round, NSArray<NSMutableArray<NSNumber *> *> *values) {
        for (NSUInteger i = 0; i < pipelines.count; i++) @autoreleasepool {
            NSUInteger position = (round / pipelines.count) % 2 ? pipelines.count - 1 - i : i;
            NSUInteger v = (round + position) % pipelines.count;
            double us = dispatch(pipelines[v], input, outputs, heaps, dummy, texture, groups, threads);
            if (values) [values[v] addObject:@(us)];
        }
    };
}

static bool mediansStable(NSArray<NSDictionary *> *blocks, NSUInteger variants) {
    if (blocks.count < warmupStableBlocks) return false;
    NSUInteger start = blocks.count - warmupStableBlocks;
    for (NSUInteger v = 0; v < variants; v++) {
        double low = INFINITY, high = 0;
        for (NSUInteger i = start; i < blocks.count; i++) {
            double median = [blocks[i][@"medians_us"][v] doubleValue];
            low = fmin(low, median);
            high = fmax(high, median);
        }
        if ((high - low) / low > warmupMedianSpreadLimit) return false;
    }
    return true;
}

static NSDictionary *warmUp(NSUInteger variants, DispatchRound runRound) {
    double start = clock_gettime_nsec_np(CLOCK_UPTIME_RAW) * 1e-9;
    if (warmupTimeout == 0) {
        for (unsigned round = 0; round < warmups; round++) runRound(round, nil);
        return @{@"status": @"fixed", @"rounds_per_variant": @(warmups),
                 @"elapsed_seconds": @(clock_gettime_nsec_np(CLOCK_UPTIME_RAW) * 1e-9 - start)};
    }

    NSMutableArray<NSMutableArray<NSNumber *> *> *values = [NSMutableArray array];
    for (NSUInteger v = 0; v < variants; v++) [values addObject:[NSMutableArray array]];
    NSMutableArray<NSDictionary *> *blocks = [NSMutableArray array];
    double elapsed = 0, blockStart = 0;
    unsigned rounds = 0;
    bool stable = false;
    do {
        runRound(rounds, values);
        rounds++;
        elapsed = clock_gettime_nsec_np(CLOCK_UPTIME_RAW) * 1e-9 - start;
        if (values[0].count >= warmupBlockRounds && elapsed - blockStart >= warmupBlockSeconds) {
            NSMutableArray *blockMedians = [NSMutableArray array];
            NSUInteger blockRounds = values[0].count;
            for (NSMutableArray *times in values) {
                [blockMedians addObject:@(sortedMedian([times sortedArrayUsingSelector:@selector(compare:)]))];
                [times removeAllObjects];
            }
            [blocks addObject:@{@"rounds_per_variant": @(blockRounds), @"end_seconds": @(elapsed),
                               @"medians_us": blockMedians}];
            blockStart = elapsed;
            stable = elapsed <= warmupTimeout && mediansStable(blocks, variants);
        }
    } while (!stable && elapsed < warmupTimeout);
    return @{@"status": stable ? @"stable" : @"timeout", @"rounds_per_variant": @(rounds),
             @"elapsed_seconds": @(elapsed), @"blocks": blocks};
}

static void initializeOutput(id<MTLBuffer> output, unsigned words) {
    uint32_t *data = output.contents;
    for (unsigned i = 0; i < words; i++) data[i] = sentinel;
}

static NSDictionary *batchValidation(id<MTLComputePipelineState> pipeline,
                                     id<MTLBuffer> input, NSArray<id<MTLBuffer>> *outputs,
                                     NSArray<id<MTLBuffer>> *heaps, id<MTLBuffer> dummy,
                                     id<MTLTexture> texture, unsigned groups, unsigned threads,
                                     NSData *source, NSData *reference) {
    for (id<MTLBuffer> output in outputs) initializeOutput(output, (unsigned)(reference.length / 4));
    dispatch(pipeline, input, outputs, heaps, dummy, texture, groups, threads);
    NSMutableArray *different = [NSMutableArray array];
    for (NSUInteger i = 0; i < outputs.count; i++) {
        if (memcmp(outputs[i].contents, reference.bytes, reference.length) != 0)
            [different addObject:@(i)];
    }
    bool inputMatches = memcmp(input.contents, source.bytes, source.length) == 0;
    return @{@"passed": inputMatches && !different.count ? @YES : @NO,
             @"input_unchanged": inputMatches ? @YES : @NO,
             @"dispatches_checked": @(outputs.count), @"mismatching_dispatch_indices": different};
}

static NSDictionary *runShortBatch(double baseline, NSData *source, unsigned words,
                                   unsigned groups, unsigned threads,
                                   NSArray<id<MTLComputePipelineState>> *pipelines,
                                   NSArray<NSMutableDictionary *> *variants, NSArray<NSData *> *reference,
                                   id<MTLBuffer> input, id<MTLBuffer> dummy, id<MTLTexture> texture) {
    NSMutableArray<id<MTLBuffer>> *outputs = [NSMutableArray array];
    NSMutableArray<id<MTLBuffer>> *heaps = dummy ? [NSMutableArray array] : nil;
    for (unsigned i = 0; i < shortBatchSize; i++) {
        id<MTLBuffer> out = buffer(words * 4u);
        [outputs addObject:out];
        if (heaps) {
            id<MTLBuffer> heap = buffer(48);
            Entry entries[] = {raw_entry(input, 0, source.length), raw_entry(out, 0, words * 4u)};
            memcpy(heap.contents, entries, sizeof entries);
            [heaps addObject:heap];
        }
    }
    NSMutableArray<NSMutableArray<NSNumber *> *> *times = [NSMutableArray array];
    NSMutableArray<NSDictionary *> *before = [NSMutableArray array];
    for (NSUInteger v = 0; v < pipelines.count; v++) {
        [times addObject:[NSMutableArray arrayWithCapacity:samples]];
        [before addObject:batchValidation(pipelines[v], input, outputs, heaps, dummy, texture,
                                          groups, threads, source, reference[v])];
    }
    DispatchRound runRound = timingRound(pipelines, input, outputs, heaps, dummy, texture, groups, threads);
    NSDictionary *warmup = warmUp(pipelines.count, runRound);
    unsigned firstSample = [warmup[@"rounds_per_variant"] unsignedIntValue];
    for (unsigned sample = 0; sample < samples; sample++) runRound(firstSample + sample, times);

    NSMutableArray *reported = [NSMutableArray array];
    bool passed = true;
    for (NSUInteger v = 0; v < pipelines.count; v++) {
        NSDictionary *after = batchValidation(pipelines[v], input, outputs, heaps, dummy, texture,
                                              groups, threads, source, reference[v]);
        bool valid = [before[v][@"passed"] boolValue] && [after[@"passed"] boolValue];
        passed &= valid;
        NSMutableArray *perDispatch = [NSMutableArray arrayWithCapacity:samples];
        for (NSNumber *time in times[v]) [perDispatch addObject:@(time.doubleValue / shortBatchSize)];
        [reported addObject:@{@"name": variants[v][@"name"], @"passed": valid ? @YES : @NO,
            @"batch_gpu_time": timedMeasurements(times[v]),
            @"amortized_gpu_time_per_dispatch": timedMeasurements(perDispatch),
            @"paired_delta": pairedDeltas(times[v], times[0], variants[0][@"name"], shortBatchSize),
            @"validation_before_timing": before[v], @"validation_after_timing": after}];
    }
    return @{@"eligible": @YES, @"status": passed ? @"ok" : @"failed",
             @"single_baseline_median_us": @(baseline), @"dispatches_per_buffer": @(shortBatchSize),
             @"warmup": warmup, @"variants": reported,
             @"identical_code_controls": identicalCodeControls(variants, times, shortBatchSize)};
}

static void skip(NSString *suite, NSString *name, NSString *reason) {
    [results addObject:@{@"suite": suite, @"case": name, @"status": @"skipped", @"reason": reason}];
    fprintf(stderr, "Skipped %s: %s\n", name.UTF8String, reason.UTF8String);
}

// Each variant supplies its own policy and optional oracle. The baseline output
// is always compared bitwise, including for deliberate numerical trade-offs.
static void runCase(NSString *suite, NSString *name, NSString *profile, NSData *source,
                    unsigned words, unsigned groups, unsigned threads, OutputType type,
                    NSArray<id<MTLComputePipelineState>> *pipelines,
                    NSArray<NSMutableDictionary *> *variants, NSArray *oracles, bool translated,
                    MTLTextureDescriptor *view) {
    id<MTLBuffer> in = buffer(source.length), out = buffer(words * 4u);
    id<MTLBuffer> heap = translated ? buffer(48) : nil;
    id<MTLBuffer> dummy = translated ? buffer(256) : nil;
    memcpy(in.contents, source.bytes, source.length);
    id<MTLTexture> texture = nil;
    if (view) {
        NSUInteger rowBytes = view.width * 8; // All representative views are RGBA16Float.
        texture = [in newTextureWithDescriptor:view offset:0 bytesPerRow:rowBytes];
        if (!texture) {
            skip(suite, name, [NSString stringWithFormat:@"%@: buffer-backed RGBA16Float view unavailable", profile]);
            return;
        }
    }
    if (translated) {
        Entry entries[] = {raw_entry(in, 0, source.length), raw_entry(out, 0, words * 4u)};
        memcpy(heap.contents, entries, sizeof entries);
    }
    NSArray *outputs = @[out], *heaps = heap ? @[heap] : nil;
    NSMutableArray<NSMutableArray<NSNumber *> *> *times = [NSMutableArray array];
    NSMutableArray<NSData *> *checked = [NSMutableArray array];
    uint32_t *output = out.contents;
    bool caseFailed = false;
    for (unsigned v = 0; v < variants.count; v++) {
        initializeOutput(out, words);
        dispatch(pipelines[v], in, outputs, heaps, dummy, texture, groups, threads);
        NSData *value = [NSData dataWithBytes:output length:words * 4u];
        [checked addObject:value];
        [times addObject:[NSMutableArray arrayWithCapacity:samples]];
        NSString *policy = variants[v][@"policy"];
        NSDictionary *delta = compare(output, checked[0].bytes, words, type);
        variants[v][@"against_baseline"] = delta;
        unsigned missing = 0;
        for (unsigned i = 0; i < words; i++) if (output[i] == sentinel) missing++;
        variants[v][@"sentinel_words"] = @(missing);
        variants[v][@"output_sha256"] = sha256(value);
        variants[v][@"first_output_word"] = @(output[0]);
        bool executionPassed = missing == 0 && memcmp(in.contents, source.bytes, source.length) == 0;
        bool bitwise = [delta[@"different_words"] unsignedIntValue] == 0;
        bool diagnostic = [policy isEqual:@"observe"];
        bool policyPassed = diagnostic || ([policy isEqual:@"exact_baseline"] && bitwise);
        NSMutableDictionary *validation = [@{
            @"execution_checks_passed": executionPassed ? @YES : @NO,
            @"bitwise_matches_baseline": bitwise ? @YES : @NO,
        } mutableCopy];
        if ([policy isEqual:@"numeric_cpu"]) {
            validation[@"tolerance"] = @{
                @"max_absolute_error": @(numericAbsoluteLimit),
                @"max_relative_error_nonzero_reference": @(numericRelativeLimit),
                @"absolute_or_relative": @YES,
                @"nonfinite_bit_mismatches_allowed": @0,
            };
        }
        if (oracles && oracles[v] != NSNull.null) {
            NSData *oracle = oracles[v];
            NSDictionary *reference = compare(output, oracle.bytes, words, type);
            variants[v][@"against_cpu"] = reference;
            if ([policy isEqual:@"exact_cpu"]) policyPassed = [reference[@"different_words"] unsignedIntValue] == 0;
            if ([policy isEqual:@"numeric_cpu"]) {
                double absolute = [reference[@"max_absolute_error"] doubleValue];
                double relative = [reference[@"max_relative_error_nonzero_reference"] doubleValue];
                policyPassed = (absolute <= numericAbsoluteLimit || relative <= numericRelativeLimit) &&
                    [reference[@"nonfinite_bit_mismatches"] unsignedIntValue] == 0;
            }
        }
        validation[@"policy_outcome"] = diagnostic ? @"diagnostic" : policyPassed ? @"passed" : @"failed";
        variants[v][@"validation"] = validation;
        bool passes = executionPassed && policyPassed;
        variants[v][@"passed"] = @(passes);
        caseFailed |= !passes;
    }
    DispatchRound runRound = timingRound(pipelines, in, outputs, heaps, dummy, texture, groups, threads);
    NSDictionary *warmup = warmUp(variants.count, runRound);
    unsigned firstSample = [warmup[@"rounds_per_variant"] unsignedIntValue];
    for (unsigned sample = 0; sample < samples; sample++) runRound(firstSample + sample, times);
    double baseline = 0;
    for (unsigned v = 0; v < variants.count; v++) {
        initializeOutput(out, words);
        dispatch(pipelines[v], in, outputs, heaps, dummy, texture, groups, threads);
        bool repeat = memcmp(output, checked[v].bytes, words * 4u) == 0 &&
                      memcmp(in.contents, source.bytes, source.length) == 0;
        variants[v][@"repeat_matches"] = @(repeat);
        variants[v][@"passed"] = @([variants[v][@"passed"] boolValue] && repeat);
        NSMutableDictionary *validation = variants[v][@"validation"];
        if (!repeat) validation[@"execution_checks_passed"] = @NO;
        caseFailed |= !repeat;
        NSDictionary *timing = timedMeasurements(times[v]);
        variants[v][@"gpu_time"] = timing;
        variants[v][@"paired_delta"] = pairedDeltas(times[v], times[0], variants[0][@"name"], 1);
        double median = [timing[@"median_us"] doubleValue];
        if (v == 0) baseline = median;
        variants[v][@"gpu_time_change_pct"] = @(100 * (median / baseline - 1));
    }
    NSDictionary *batch = nil;
    if (batchShort) {
        bool eligible = baseline <= shortBaselineLimitUs;
        if (eligible && !caseFailed) {
            batch = runShortBatch(baseline, source, words, groups, threads, pipelines, variants,
                                  checked, in, dummy, texture);
            caseFailed |= [batch[@"status"] isEqual:@"failed"];
        } else {
            batch = @{@"eligible": eligible ? @YES : @NO, @"status": @"skipped",
                      @"single_baseline_median_us": @(baseline),
                      @"reason": eligible ? @"single_dispatch_checks_failed" : @"baseline_above_threshold"};
        }
    }
    NSArray *controls = identicalCodeControls(variants, times, 1);
    NSMutableDictionary *report = [@{@"suite": suite, @"case": name, @"profile": profile,
        @"status": caseFailed ? @"failed" : @"ok", @"output_words": @(words),
        @"threadgroups": @(groups), @"threads_per_group": @(threads), @"variants": variants,
        @"warmup": warmup, @"identical_code_controls": controls,
        @"backend": translated ? @"rdna2_dxil_msc" : @"authored_msl"} mutableCopy];
    if (batch) report[@"batch"] = batch;
    [results addObject:report];
    failed |= caseFailed;
    fprintf(stderr, "%s/%s: %s\n", name.UTF8String, profile.UTF8String,
            caseFailed ? "FAILED" : "ok");
    if (warmupTimeout > 0) {
        fprintf(stderr, "  warm-up %s after %.3f s (%u rounds per variant)\n",
                [warmup[@"status"] UTF8String], [warmup[@"elapsed_seconds"] doubleValue], firstSample);
    }
    if (batch) {
        fprintf(stderr, "  batch %s (single baseline %.2f µs)\n", [batch[@"status"] UTF8String], baseline);
    }
    NSArray *batchVariants = batch[@"variants"];
    for (NSUInteger i = 0; i < variants.count; i++) {
        NSDictionary *v = variants[i];
        NSString *policy = v[@"policy"];
        NSString *outcome = v[@"validation"][@"policy_outcome"];
        unsigned different = [v[@"against_baseline"][@"different_words"] unsignedIntValue];
        fprintf(stderr, "  %s | %s: %s", [v[@"name"] UTF8String], policy.UTF8String, outcome.UTF8String);
        if ([policy isEqual:@"numeric_cpu"]) {
            fprintf(stderr, " (abs <= %.0e or rel <= %.0e, matching nonfinite bits)",
                    numericAbsoluteLimit, numericRelativeLimit);
        }
        if (different) fprintf(stderr, " | %u/%u words differ from baseline", different, words);
        else fprintf(stderr, " | bitwise match to baseline");
        if (![v[@"validation"][@"execution_checks_passed"] boolValue])
            fprintf(stderr, " | execution checks FAILED");
        fputc('\n', stderr);
        printTiming("single", v[@"gpu_time"], v[@"paired_delta"]);
        if (batchVariants) {
            NSDictionary *b = batchVariants[i];
            printTiming("batch per dispatch", b[@"amortized_gpu_time_per_dispatch"], b[@"paired_delta"]);
        }
    }
    printControls("single", controls);
    printControls("batch", batch[@"identical_code_controls"]);
}

static uint32_t mix(uint32_t x) {
    x ^= x >> 16; x *= 0x7feb352du;
    x ^= x >> 15; x *= 0x846ca68bu;
    return x ^ (x >> 16);
}

static float unit(uint32_t i) { return (mix(i ^ seed) >> 8) / 8388608.0f - 1.0f; }

static unsigned referenceHalf(uint32_t bits, bool towardZero) {
    if ((bits & 0x7fffffffu) > 0x7f800000u)
        return ((bits >> 16) & 0x8000u) | 0x7e00u | ((bits >> 13) & 0x3ffu);
    float value = wordFloat(bits);
    unsigned narrowed = halfWord(value);
    if (towardZero && fabsf(halfFloat(narrowed)) > fabsf(value)) narrowed--;
    return narrowed;
}

static NSMutableDictionary *variant(NSString *name, NSString *policy) {
    return [@{@"name": name, @"policy": policy} mutableCopy];
}

static void mslViewCase(id<MTLLibrary> lib, NSString *suite, NSString *name, NSString *profile,
                    NSData *input, unsigned words, unsigned groups, unsigned threads,
                    OutputType type, NSArray<NSString *> *names, NSArray<NSString *> *policies,
                    NSArray *oracles, id<MTLComputePipelineState> extra, MTLTextureDescriptor *view) {
    NSMutableArray *pipelines = [NSMutableArray array];
    NSMutableArray *variants = [NSMutableArray array];
    for (unsigned i = 0; i < names.count; i++) {
        NSError *error = nil;
        NSString *kernel = names[i];
        NSString *label = [names indexOfObject:kernel] == i ? kernel : [kernel stringByAppendingString:@"_repeat"];
        id<MTLComputePipelineState> ps = [kernel isEqual:@"matrix_mpp"] ?
            extra : pipeline(lib, kernel, &error);
        require(ps != nil, [NSString stringWithFormat:@"%@: %@", names[i], error ?: @"kernel not found"]);
        [pipelines addObject:ps];
        NSMutableDictionary *metadata = variant(label, policies[i]);
        metadata[@"kernel"] = kernel;
        [variants addObject:metadata];
    }
    runCase(suite, name, profile, input, words, groups, threads, type, pipelines, variants, oracles, false, view);
}

static void mslCase(id<MTLLibrary> lib, NSString *suite, NSString *name, NSString *profile,
                    NSData *input, unsigned words, unsigned groups, unsigned threads,
                    OutputType type, NSArray<NSString *> *names, NSArray<NSString *> *policies,
                    NSArray *oracles, id<MTLComputePipelineState> extra) {
    mslViewCase(lib, suite, name, profile, input, words, groups, threads, type, names, policies,
                oracles, extra, nil);
}

static void translatedCases(unsigned words, bool bounded) {
    const uint32_t conversionEdges[] = {
        0, 0x80000000, 0x3f800000, 0xbf800000, 0x33000000, 0x33000001,
        0xb3000001, 0x387fffff, 0x38800000, 0x3f801000, 0x3f801001,
        0x477fefff, 0x477ff000, 0xc77ff000, 0x7f800000, 0xff800000,
        0x7f800001, 0x7fc12345, 0xff923456, 1, 0x807fffff,
    };
    const uint32_t arithmeticEdges[] = {0x3e00, 0x3956, 1, 0, 0x80000000,
                                        0x7e017d23, 0xfc007c00, 0x00018001};
    const char *labels[] = {"A", "B", "C", "D"};
    NSArray *ids = @[@"integer", @"legacy_host", @"native_rne", @"both"];
    for (NSString *name in @[@"rne", @"rtz", @"packed", @"fma", @"arithmetic"]) @autoreleasepool {
        bool conversion = [name isEqual:@"rne"] || [name isEqual:@"rtz"];
        NSMutableData *input = [NSMutableData dataWithLength:words * 4u];
        uint32_t *x = input.mutableBytes;
        for (unsigned i = 0; i < words; i++) {
            if (!bounded) x[i] = mix(i ^ seed);
            else if (conversion) x[i] = floatWord(unit(i));
            else x[i] = halfWord(unit(i)) | ((uint32_t)halfWord(unit(i ^ 0x12345678u)) << 16);
        }
        if (conversion) memcpy(x, conversionEdges, sizeof conversionEdges);
        else memcpy(x, arithmeticEdges, sizeof arithmeticEdges);
        NSArray *oracles = nil;
        if (conversion) {
            NSMutableData *oracle = [NSMutableData dataWithLength:words * 4u];
            uint32_t *expected = oracle.mutableBytes;
            bool towardZero = [name isEqual:@"rtz"];
            for (unsigned i = 0; i < words; i++) expected[i] = referenceHalf(x[i], towardZero);
            oracles = @[oracle, oracle, oracle, oracle];
        }
        NSMutableArray *pipelines = [NSMutableArray array];
        NSMutableArray *variants = [NSMutableArray array];
        for (unsigned v = 0; v < 4; v++) {
            NSString *file = [NSString stringWithFormat:@"%@-%s.dxil", name, labels[v]];
            NSData *bytes = [NSData dataWithContentsOfFile:[work stringByAppendingPathComponent:file]];
            require(bytes != nil, [@"Missing translated benchmark shader " stringByAppendingString:file]);
            NSString *policy = v >= 2 ? @"exact_baseline" : @"observe";
            if (v == 0 && conversion) policy = @"exact_cpu";
            NSMutableDictionary *meta = variant(ids[v], policy);
            meta[@"id"] = @(labels[v]);
            [pipelines addObject:dxilPipeline(bytes, file, meta)];
            [variants addObject:meta];
        }
        require([variants[2][@"dxil_sha256"] isEqual:variants[3][@"dxil_sha256"]],
                @"C and D should have identical translated DXIL");
        runCase(@"translated_fp16", name, bounded ? @"unit_range_and_edges" : @"full_range_bits_and_edges",
                input, words, words / 256, 64, conversion ? Half : Bits, pipelines, variants, oracles, true, nil);
    }
}

static void translatedContraction(unsigned words) {
    NSMutableData *input = [NSMutableData dataWithLength:words*4u];
    uint32_t *x = input.mutableBytes;
    // Use the same 16-byte per-thread footprint and stable bounded operands
    // for both samples of this reconstructed contraction.
    for (unsigned i = 0; i < words; i++) {
        x[i] = halfWord(unit(i)/8) | ((uint32_t)halfWord(unit(i ^ 0x12345678u)/8) << 16);
    }
    NSArray *ids = @[@"integer", @"legacy_host", @"native_rne", @"both"];
    NSMutableArray *pipelines = [NSMutableArray array], *variants = [NSMutableArray array];
    for (unsigned v = 0; v < 4; v++) {
        NSString *file = [NSString stringWithFormat:@"packed-chain-%c.dxil", 'A'+v];
        NSData *data = [NSData dataWithContentsOfFile:[work stringByAppendingPathComponent:file]];
        require(data != nil, [@"Missing translated contraction " stringByAppendingString:file]);
        NSMutableDictionary *metadata = variant(ids[v], v >= 2 ? @"exact_baseline" : @"observe");
        [pipelines addObject:dxilPipeline(data, file, metadata)];
        [variants addObject:metadata];
    }
    runCase(@"representative_fp16", @"packed_contraction", @"32_rounds_four_accumulators",
            input, words, words/256, 64, Bits, pipelines, variants, nil, true, nil);
    results.lastObject[@"fixture_kind"] = @"reconstructed_workload";
    results.lastObject[@"sources"] = @[@"research/SHAPES.md", @"research/AIR-MATMUL.md"];
}

static void repairCases(id<MTLLibrary> lib, unsigned words) {
    const uint32_t edges[] = {0x7fc02000, 0xff812345, 0x7c007c00, 0xfc007c00, 0x7c000000,
                              0x80008000, 0x00000001, 0x80000000};
    NSMutableData *input = [NSMutableData dataWithLength:words * 4u];
    NSMutableData *oracle = [NSMutableData dataWithLength:words * 4u];
    uint32_t *x = input.mutableBytes, *expected = oracle.mutableBytes;
    for (unsigned i = 0; i < words; i++) x[i] = mix(i ^ seed);
    memcpy(x, edges, sizeof edges);
    for (unsigned i = 0; i < words; i++) expected[i] = referenceHalf(x[i], false);
    for (NSString *op in @[@"add", @"sub", @"mul", @"negate", @"raw"]) @autoreleasepool {
        BOOL raw = [op isEqual:@"raw"];
        // The bare path is experimental on a new stack. The negative controls
        // report raw differences even when all non-NaN results agree.
        NSArray *policies = @[raw ? @"exact_cpu" : @"observe", @"observe"];
        NSArray *names = @[[NSString stringWithFormat:@"repair_%@_repaired", op],
                           [NSString stringWithFormat:@"repair_%@_bare", op]];
        mslCase(lib, @"fp16_repair", op, @"full_range_bits_and_edges", input,
                words, words / 64, 64, Half, names, policies, raw ? @[oracle, oracle] : nil, nil);
    }
}

static void mathCases(id<MTLLibrary> lib, unsigned words) {
    NSMutableData *triples = [NSMutableData dataWithLength:words * 6u];
    NSMutableData *fused = [NSMutableData dataWithLength:words * 4u];
    NSMutableData *wide = [NSMutableData dataWithLength:words * 4u];
    NSMutableData *separate = [NSMutableData dataWithLength:words * 4u];
    uint16_t *halves = triples.mutableBytes;
    uint32_t *fusedWords = fused.mutableBytes, *wideWords = wide.mutableBytes;
    uint32_t *separateWords = separate.mutableBytes;
    for (unsigned i = 0; i < words; i++) {
        halves[3*i] = halfWord(unit(i * 3));
        halves[3*i+1] = halfWord(unit(i * 3 + 1));
        halves[3*i+2] = halfWord(unit(i * 3 + 2));
    }
    halves[0] = 0x3e00; halves[1] = 0x3956; halves[2] = 1;
    for (unsigned i = 0; i < words; i++) {
        float a = halfFloat(halves[3*i]), b = halfFloat(halves[3*i+1]), c = halfFloat(halves[3*i+2]);
        fusedWords[i] = halfWord(fma((double)a, b, c));
        wideWords[i] = halfWord(fmaf(a, b, c));
        separateWords[i] = halfWord(halfFloat(halfWord(a * b)) + c);
    }
    mslCase(lib, @"native_math", @"fma", @"finite_halves_and_midpoint", triples,
            words, words / 64, 64, Half, @[@"fma_half", @"fma_float", @"fma_separate"],
            @[@"observe", @"exact_cpu", @"exact_cpu"], @[fused, wide, separate], nil);

    for (NSString *op in @[@"rcp", @"rsqrt", @"exp2", @"log2"]) @autoreleasepool {
        NSMutableData *input = [NSMutableData dataWithLength:words * 4u];
        NSMutableData *oracle = [NSMutableData dataWithLength:words * 4u];
        float *x = input.mutableBytes, *y = oracle.mutableBytes;
        BOOL rcp = [op isEqual:@"rcp"], rsqrt = [op isEqual:@"rsqrt"], exp = [op isEqual:@"exp2"];
        for (unsigned i = 0; i < words; i++) {
            x[i] = exp ? 8 * unit(i) : exp2f(8 * unit(i));
            if (rcp) y[i] = 1.0 / (double)x[i];
            else if (rsqrt) y[i] = 1.0 / sqrt((double)x[i]);
            else if (exp) y[i] = exp2((double)x[i]);
            else y[i] = log2((double)x[i]);
        }
        NSArray *names = @[[op stringByAppendingString:@"_precise"], [op stringByAppendingString:@"_fast"]];
        mslCase(lib, @"native_math", op, @"bounded_finite", input, words, words / 64, 64,
                Float, names, @[@"numeric_cpu", @"observe"], @[oracle, oracle], nil);
    }
}

static void simdCases(id<MTLLibrary> lib, unsigned words) {
    NSMutableData *input = [NSMutableData dataWithLength:words * 4u];
    NSMutableData *sum = [NSMutableData dataWithLength:words * 4u];
    NSMutableData *prefix = [NSMutableData dataWithLength:words * 4u];
    NSMutableData *ballot = [NSMutableData dataWithLength:words * 4u];
    uint32_t *x = input.mutableBytes, *s = sum.mutableBytes, *p = prefix.mutableBytes, *b = ballot.mutableBytes;
    for (unsigned i = 0; i < words; i++) x[i] = mix(i ^ seed) & 0xffu;
    for (unsigned group = 0; group < words; group += 32) {
        uint32_t total = 0, mask = 0;
        for (unsigned lane = 0; lane < 32; lane++) {
            uint32_t value = x[group+lane];
            p[group+lane] = total;
            total += value;
            if ((value & 3) == 3) mask |= 1u << lane;
        }
        for (unsigned lane = 0; lane < 32; lane++) {
            s[group+lane] = total;
            b[group+lane] = x[group+lane] & 1 ? mask : 0;
        }
    }
    mslCase(lib, @"simd", @"sum", @"simd32", input, words, words / 64, 64, Bits,
            @[@"sum_shuffle", @"sum_native", @"sum_native"],
            @[@"exact_cpu", @"exact_cpu", @"exact_cpu"], @[sum, sum, sum], nil);
    mslCase(lib, @"simd", @"prefix", @"simd32", input, words, words / 64, 64, Bits,
            @[@"prefix_shuffle", @"prefix_native"], @[@"exact_cpu", @"exact_cpu"],
            @[prefix, prefix], nil);
    mslCase(lib, @"simd", @"ballot", @"simd32_explicit_participation", input, words,
            words / 64, 64, Bits, @[@"ballot_shuffle", @"ballot_native", @"ballot_conditional"],
            @[@"exact_cpu", @"exact_cpu", @"observe"], @[ballot, ballot, ballot], nil);
}

static void matrixCases(id<MTLLibrary> core, id<MTLComputePipelineState> mpp, unsigned groups) {
    const unsigned words = groups * 256;
    for (unsigned dataset = 0; dataset < 2; dataset++) @autoreleasepool {
        NSMutableData *input = [NSMutableData dataWithLength:words * 4u];
        NSMutableData *dot = [NSMutableData dataWithLength:words * 4u];
        NSMutableData *guest = [NSMutableData dataWithLength:words * 4u];
        uint16_t *x = input.mutableBytes;
        float *y = dot.mutableBytes, *z = guest.mutableBytes;
        for (unsigned i = 0; i < 2 * words; i++)
            x[i] = halfWord(dataset ? unit(i) : (int)(mix(i ^ seed) % 9) - 4);
        for (unsigned g = 0; g < groups; g++) {
            const uint16_t *a = x + g * 512, *b = a + 256;
            for (unsigned row = 0; row < 16; row++) for (unsigned col = 0; col < 16; col++) {
                double sum = 0;
                float products[16];
                for (unsigned k = 0; k < 16; k++) {
                    products[k] = halfFloat(a[16*row+k]) * halfFloat(b[16*k+col]);
                    sum += products[k]; // Products of two halfs fit exactly in float.
                }
                float accumulated = 0;
                for (unsigned k = 0; k < 16; k += 4) {
                    float p = halfFloat(halfWord(products[k] + halfFloat(halfWord(products[k+1]))));
                    float q = halfFloat(halfWord(products[k+2] + halfFloat(halfWord(products[k+3]))));
                    accumulated = halfFloat(halfWord(accumulated + halfFloat(halfWord(p + q))));
                }
                y[g*256 + row*16 + col] = sum;
                z[g*256 + row*16 + col] = accumulated;
            }
        }
        NSMutableArray *names = [@[@"matrix_guest_order", @"matrix_scalar", @"matrix_simdgroup"] mutableCopy];
        NSMutableArray *policies = [@[@"exact_cpu", dataset ? @"numeric_cpu" : @"exact_cpu",
                                      dataset ? @"numeric_cpu" : @"exact_cpu"] mutableCopy];
        NSMutableArray *oracles = [@[guest, dot, dot] mutableCopy];
        if (mpp) {
            [names addObject:@"matrix_mpp"];
            [policies addObject:dataset ? @"numeric_cpu" : @"exact_cpu"];
            [oracles addObject:dot];
        }
        mslCase(core, @"matrix", @"batched_16x16x16", dataset ? @"fractional_halves" : @"small_integers",
                input, words, groups, 32, Float, names, policies, oracles, mpp);
    }
}

#include "representative.inc"

int main(int argc, char **argv) {
    @autoreleasepool {
        require([NSProcessInfo.processInfo
            isOperatingSystemAtLeastVersion:(NSOperatingSystemVersion){15, 0, 0}],
            @"The benchmark requires macOS 15 or later.");
        dev = MTLCreateSystemDefaultDevice();
        queue = [dev newCommandQueue];
        require(queue != nil, @"Metal GPU unavailable. Run from a macOS Terminal session with GPU access.");
        for (appleFamily = 1011; appleFamily >= 1007; appleFamily--) {
            if ([dev supportsFamily:(MTLGPUFamily)appleFamily]) break;
        }
        require(appleFamily >= 1007, @"An Apple Silicon GPU is required.");
        load_msc();
        if (argc == 2 && !strcmp(argv[1], "--preflight")) {
            puts(dev.name.UTF8String);
            return 0;
        }
        require(argc == 7, @"Usage: bench kernels.metal workdir output.json quick warmup_timeout batch_short");
        work = @(argv[2]);
        quick = !strcmp(argv[4], "1");
        batchShort = !strcmp(argv[6], "1");
        samples = quick ? 8 : 48;
        warmups = quick ? 4 : 12;
        char *end = NULL;
        warmupTimeout = strtod(argv[5], &end);
        require(end != argv[5] && !*end && isfinite(warmupTimeout) && warmupTimeout >= 0,
                @"Invalid warm-up timeout in seconds");
        results = [NSMutableArray array];
        NSError *error = nil;
        NSString *source = [NSString stringWithContentsOfFile:@(argv[1]) encoding:NSUTF8StringEncoding error:&error];
        require(source != nil, error.localizedDescription);
        MTLCompileOptions *options = [MTLCompileOptions new];
        if (@available(macOS 15.0, *)) {
            options.mathMode = MTLMathModeSafe;
            options.mathFloatingPointFunctions = MTLMathFloatingPointFunctionsPrecise;
        }
        id<MTLLibrary> core = [dev newLibraryWithSource:source options:options error:&error];
        require(core != nil, error.localizedDescription);
        id<MTLComputePipelineState> widthCheck = pipeline(core, @"sum_native", &error);
        require(widthCheck.threadExecutionWidth == 32, @"The SIMD tests require a 32-lane SIMD group");
        id<MTLComputePipelineState> mpp = nil;
        NSString *skipReason = env("BENCH_MPP_SKIP");
        if (!skipReason.length) {
            NSURL *url = [NSURL fileURLWithPath:[work stringByAppendingPathComponent:@"mpp.metallib"]];
            id<MTLLibrary> mppLib = [dev newLibraryWithURL:url error:&error];
            if (mppLib) mpp = pipeline(mppLib, @"matrix_mpp", &error);
            if (!mpp) skipReason = error.localizedDescription ?: @"MPP pipeline unavailable";
        }
        if (!mpp) skip(@"matrix", @"matrix_mpp", skipReason);

        unsigned words = quick ? 1 << 16 : 1 << 20;
        translatedCases(words, true);
        translatedCases(words, false);
        if (!quick) translatedCases(1 << 22, false);
        repairCases(core, words);
        mathCases(core, words);
        simdCases(core, words);
        if (!quick) {
            repairCases(core, 1 << 16);
            mathCases(core, 1 << 16);
            simdCases(core, 1 << 16);
        }
        matrixCases(core, mpp, quick ? 64 : 1024);
        if (!quick) matrixCases(core, mpp, 4096);
        compilerPRCases(words);
        translatedContraction(1 << 16);
        if (!quick) translatedContraction(1 << 18);
        waveWorkloads(core, quick ? 128 : 2048);
        addressingCases(core, words);
        shapedMatrices(core);
        textureWorkloads(core);
        ambientWorkload(core);

        NSString *cpuModel = env("BENCH_CPU_MODEL");
        NSDictionary *report = @{
            @"schema_version": @1, @"timestamp_utc": [[NSISO8601DateFormatter new] stringFromDate:NSDate.date],
            @"revision": env("BENCH_REVISION"), @"worktree_dirty": @(env("BENCH_DIRTY").length != 0),
            @"device": @{@"name": dev.name, @"cpu_model": cpuModel.length ? cpuModel : NSNull.null,
                         @"apple_family": @(appleFamily - 1000),
                         @"os_version": env("BENCH_OS_VERSION"), @"os_build": env("BENCH_OS_BUILD")},
            @"converter": @{@"architecture": env("BENCH_ARCH"), @"sha256": env("BENCH_CONVERTER_SHA256"),
                            @"version": env("BENCH_CONVERTER_VERSION")},
            @"msl_sha256": sha256([source dataUsingEncoding:NSUTF8StringEncoding]),
            @"settings": @{@"quick": @(quick), @"seed": @(seed), @"samples_per_variant": @(samples),
                          @"warmups_per_variant": warmupTimeout > 0 ? NSNull.null : @(warmups),
                          @"warmup_timeout_seconds": @(warmupTimeout),
                          @"batch_short": @{@"enabled": batchShort ? @YES : @NO,
                              @"baseline_limit_us": @(shortBaselineLimitUs),
                              @"dispatches_per_buffer": @(shortBatchSize)},
                          @"timing_drift": @{@"chronological_blocks": @(driftBlocks),
                              @"block_median_spread_limit_pct": @(driftSpreadLimitPct)},
                          @"adaptive_warmup": @{@"min_rounds_per_block": @(warmupBlockRounds),
                              @"min_seconds_per_block": @(warmupBlockSeconds),
                              @"stable_blocks": @(warmupStableBlocks),
                              @"max_relative_median_spread": @(warmupMedianSpreadLimit)},
                          @"time_unit": @"microseconds",
                          @"timing": @"Metal GPUStartTime to GPUEndTime, one dispatch"},
            @"status": failed ? @"failed" : @"ok", @"cases": results,
        };
        NSData *json = [NSJSONSerialization dataWithJSONObject:report
            options:NSJSONWritingPrettyPrinted | NSJSONWritingSortedKeys error:&error];
        require(json != nil, error.localizedDescription);
        require([json writeToFile:@(argv[3]) options:NSDataWritingAtomic error:&error], error.localizedDescription);
        printf("Saved %s\n", argv[3]);
        return failed ? 3 : 0;
    }
}
