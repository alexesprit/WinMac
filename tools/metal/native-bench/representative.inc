static NSArray *exactPolicies(NSUInteger count) {
    NSMutableArray *p = [NSMutableArray arrayWithCapacity:count];
    for (NSUInteger i = 0; i < count; i++) [p addObject:@"exact_cpu"];
    return p;
}

static NSArray *repeatOracle(NSData *data, NSUInteger count) {
    NSMutableArray *r = [NSMutableArray arrayWithCapacity:count];
    for (NSUInteger i = 0; i < count; i++) [r addObject:data];
    return r;
}

static void note(NSString *kind, NSArray<NSString *> *sources) {
    results.lastObject[@"fixture_kind"] = kind;
    results.lastObject[@"sources"] = sources;
}

static float guestQuartet(float p0, float p1, float p2, float p3, float acc) {
    float u = halfFloat(halfWord(p0 + halfFloat(halfWord(p1))));
    float v = halfFloat(halfWord(p2 + halfFloat(halfWord(p3))));
    return halfFloat(halfWord(acc + halfFloat(halfWord(u+v))));
}

static void translatedPair(NSString *suite, NSString *name, NSString *profile,
                           NSData *input, NSData *oracle, unsigned words, OutputType type,
                           NSArray<NSString *> *labels) {
    NSMutableArray *pipelines = [NSMutableArray array], *variants = [NSMutableArray array];
    for (unsigned i = 0; i < labels.count; i++) {
        NSString *file = [NSString stringWithFormat:@"%@-%c.dxil", name, 'A' + i];
        NSData *data = [NSData dataWithContentsOfFile:[work stringByAppendingPathComponent:file]];
        require(data != nil, [@"Missing translated workload " stringByAppendingString:file]);
        NSMutableDictionary *metadata = variant(labels[i], @"exact_cpu");
        [pipelines addObject:dxilPipeline(data, file, metadata)];
        [variants addObject:metadata];
    }
    runCase(suite, name, profile, input, words, words/256, 64, type, pipelines, variants,
            repeatOracle(oracle, labels.count), true, nil);
}

static void compilerPRCases(unsigned words) {
    const uint32_t edges[] = {0, 0x80000000u, 0x3f800000u, 0xbf800000u, 0x7f800000u,
        0xff800000u, 0x7f800001u, 0xffc00000u, 0x007fffffu, 0x807fffffu, 0x00800000u};
    for (NSString *name in @[@"finite", @"infinity", @"median", @"unorm2", @"unorm8",
                             @"unorm10", @"snorm16", @"reuse-loads"]) @autoreleasepool {
        NSMutableData *input = [NSMutableData dataWithLength:words*4u];
        NSMutableData *oracle = [NSMutableData dataWithLength:words*4u];
        uint32_t *x = input.mutableBytes, *y = oracle.mutableBytes;
        if ([name isEqual:@"reuse-loads"]) {
            for (unsigned i = 0; i < words; i += 4) {
                float a = unit(i), b = unit(i+1), c = unit(i+2), d = unit(i+3);
                x[i] = floatWord(a); x[i+1] = floatWord(b); x[i+2] = floatWord(c); x[i+3] = floatWord(d);
                float repeated = fmaf(a,b,c);
                y[i] = floatWord(a+a+repeated); y[i+1] = floatWord(b+b+repeated);
                y[i+2] = floatWord(c+c); y[i+3] = floatWord(d+d);
            }
            translatedPair(@"compiler_pr114", name, @"repeated_srv_loads_and_fma", input, oracle,
                           words, Float, @[@"off", @"reuse_only", @"loads_only", @"reuse_and_loads"]);
            note(@"operation", @[@"https://github.com/sahib453/WinMac/pull/114"]);
            continue;
        }
        BOOL median = [name isEqual:@"median"], finite = [name isEqual:@"finite"];
        unsigned width = [name isEqual:@"unorm2"] ? 2 : [name isEqual:@"unorm8"] ? 8 :
                         [name isEqual:@"unorm10"] ? 10 : [name isEqual:@"snorm16"] ? 16 : 0;
        for (unsigned i = 0; i < words; i++) {
            uint32_t bits = i < sizeof edges/sizeof *edges ? edges[i] : mix(i ^ seed);
            // The odd multiplier visits every code of each normalized format.
            x[i] = width ? (bits & 0xffff0000u) | ((i*40503u) & 0xffffu) : bits;
            uint32_t mag = bits & 0x7fffffffu;
            if (!width && !median) y[i] = finite ? mag < 0x7f800000u : mag == 0x7f800000u;
            else if (median) {
                float f = wordFloat(bits);
                y[i] = floatWord(mag >= 0x00800000u && f > 0 ? fminf(f, 1) : 0);
            } else if (width == 16) {
                int code = (int16_t)x[i];
                y[i] = floatWord((code < -32767 ? -32767 : code)/32767.0);
            } else {
                unsigned top = (1u << width)-1;
                y[i] = floatWord((double)(x[i]&top)/top);
            }
        }
        translatedPair(@"compiler_pr75", name, width ? @"all_format_codes" : @"float_bits_and_edges",
                       input, oracle, words, width || median ? Float : Bits,
                       @[@"compiler_baseline", @"metal_specialization"]);
        note(@"operation", @[@"https://github.com/sahib453/WinMac/pull/75"]);
    }
    // A synthetic packed-vertex block keeps three actual normalized loads,
    // the median, and dependent shading arithmetic in one translated shader.
    NSMutableData *input = [NSMutableData dataWithLength:words*4u];
    NSMutableData *oracle = [NSMutableData dataWithLength:words*4u];
    uint32_t *x = input.mutableBytes, *y = oracle.mutableBytes;
    for (unsigned i = 0; i < words; i += 4) {
        unsigned code = i/4*40503u;
        x[i] = code & 1023u;
        x[i+1] = (code ^ (code >> 8)) & 255u;
        x[i+2] = code & 65535u;
        x[i+3] = floatWord(unit(i+3)*2);
        int s = (int16_t)x[i+2];
        float u = x[i]/1023.0, v = x[i+1]/255.0, z = (s < -32767 ? -32767 : s)/32767.0;
        float clamp = fminf(fmaxf(wordFloat(x[i+3]), 0), 1);
        y[i] = floatWord(u); y[i+1] = floatWord(v); y[i+2] = floatWord(z);
        y[i+3] = floatWord(fmaf(z, fmaf(u,v,clamp), u));
    }
    translatedPair(@"compiler_pr75", @"packed-vertex", @"three_formats_and_dependent_shading",
                   input, oracle, words, Float, @[@"compiler_baseline", @"metal_specialization"]);
    note(@"reconstructed_workload", @[@"https://github.com/sahib453/WinMac/pull/75"]);
}

static void waveWorkloads(id<MTLLibrary> lib, unsigned groups) {
    unsigned words = groups*64;
    NSMutableData *input = [NSMutableData dataWithLength:words*4u];
    NSMutableData *oracle = [NSMutableData dataWithLength:words*4u];
    uint32_t *x = input.mutableBytes, *y = oracle.mutableBytes;
    // Reuse the 12 populations, seed and 64 changing predicates of reuse_oracle.h.
    uint32_t state = 0x5ffca41u;
    for (unsigned i = 0; i < words; i++) {
        unsigned lane = i % 64, group = i / 64;
        state = state*1664525u+1013904223u;
        unsigned value = state >> 26;
        switch (group % 12) {
            case 0: value = 0; break;
            case 1: value = 255; break;
            case 2: value = lane; break;
            case 3: value = lane % 32; break;
            case 4: value = lane < 32 ? 255 : 31; break;
            case 5: value = lane >= 32 ? 255 : 32; break;
            case 6: value = lane == 31 || lane == 32; break;
            case 7: value = lane == 63 ? 63 : 255; break;
            case 8: value = lane == group % 64; break;
            case 9: value &= 3; break;
            case 10: value &= 15; break;
        }
        x[i] = value;
    }
    for (unsigned branch = 0; branch < 2; branch++) {
        memset(y, 0, words*4u);
        for (unsigned g = 0; g < words; g += 64) {
            for (unsigned step = 0; step < 64; step++) {
                uint64_t mask = 0;
                for (unsigned j = 0; j < 64; j++)
                    if (branch ? step < x[g+j] : step == x[g+j]) mask |= UINT64_C(1) << j;
                if (!mask) continue;
                if (branch) {
                    for (unsigned j = 0; j < 64; j++)
                        y[g+j] = ((y[g+j]*33u+(uint32_t)mask)*33u+(uint32_t)(mask>>32))+x[g+40];
                } else {
                    unsigned first = __builtin_ctzll(mask);
                    uint32_t packed = __builtin_popcountll(mask) + (first<<8) + ((first^53u)<<16);
                    for (unsigned j = 0; j < 64; j++) if ((mask>>j)&1) y[g+j] = packed;
                }
            }
            for (unsigned j = 0; j < 64; j++) y[g+j] ^= j;
        }
        NSArray *names = branch ? @[@"wave64_branch_repeat", @"wave64_branch_reuse"] :
                                  @[@"wave64_repeat", @"wave64_reuse"];
        mslCase(lib, @"representative_wave64", branch ? @"lockstep_light_list" : @"same_block_votes",
                @"64_iterations_12_mask_populations", input, words, groups, 64, Bits,
                names, exactPolicies(2), repeatOracle(oracle, 2), nil);
        note(@"reconstructed_workload", @[@"research/VOTES.md", @"research/msc/src/reuse_oracle.h",
            @"https://github.com/sahib453/WinMac/pull/66", @"https://github.com/sahib453/WinMac/pull/69"]);
    }
    for (unsigned i = 0; i < words; i++) {
        uint32_t key = x[i & ~63u];
        y[i] = ((key ^ (key >> 4)) & x[i] & 3) * ((i & 63u)+1);
    }
    mslCase(lib, @"representative_wave64", @"uniform_tile_exchange", @"two_light_indices", input,
            words, groups, 64, Bits, @[@"tile_exchange", @"tile_lane_local"],
            exactPolicies(2), repeatOracle(oracle, 2), nil);
    note(@"reconstructed_workload", @[@"https://github.com/sahib453/WinMac/pull/62",
                                     @"https://github.com/sahib453/WinMac/pull/69"]);
}

static void addressingCases(id<MTLLibrary> lib, unsigned words) {
    NSMutableData *input = [NSMutableData dataWithLength:words*4u];
    NSMutableData *oracle = [NSMutableData dataWithLength:words*4u];
    uint32_t *x = input.mutableBytes, *y = oracle.mutableBytes;
    for (unsigned i = 0; i < words; i++) x[i] = mix(i ^ seed);
    for (unsigned split = 0; split < 2; split++) {
        for (unsigned i = 0; i < words; i++) y[i] = (x[i] >> 16) + (split ? 3*(x[i]&65535u) : 0);
        mslCase(lib, @"memory_addressing", @"high_half", split ? @"split_consumers" : @"sole_consumer",
                input, words, words/64, 64, Bits,
                split ? @[@"upper_split_wide", @"upper_split_narrow"] : @[@"upper_wide", @"upper_narrow"],
                exactPolicies(2), repeatOracle(oracle, 2), nil);
        note(@"operation", @[@"research/UPPER.md"]);
    }
    input = [NSMutableData dataWithLength:(64+16384*4)*4u];
    x = input.mutableBytes;
    for (unsigned i = 0; i < 64; i++) x[i] = i*1024;
    uint32_t *records = x+64;
    for (unsigned i = 0; i < 16384; i++) for (unsigned c = 0; c < 4; c++)
        records[4*i+c] = (i*(4051 + c*2) + 421 + c*59) & 16383u;
    for (unsigned i = 0; i < words; i++) {
        uint32_t idx = i & 16383u, checksum = 0;
        for (unsigned step = 0; step < 8; step++) {
            checksum += records[4*idx+2] + records[4*idx+3];
            idx = records[4*idx+1];
        }
        y[i] = (checksum ^ idx) & 0x7fffffffu;
    }
    mslCase(lib, @"memory_addressing", @"indexed_reads", @"16384_records_eight_dependent_reads",
            input, words, words/64, 64, Bits,
            @[@"indexed_scalar", @"indexed_vector", @"indexed_page_table"], exactPolicies(3),
            repeatOracle(oracle, 3), nil);
    note(@"reconstructed_workload", @[@"research/DEVICE-READS.md"]);
}

static void textureWorkloads(id<MTLLibrary> lib) {
    NSMutableData *input = [NSMutableData dataWithLength:8192*8];
    uint16_t *x = input.mutableBytes;
    // Dense signed dyadic data makes the CPU reference independent of host FMA.
    for (unsigned i = 0; i < 8192*4; i++) x[i] = halfWord(((int)(mix(i ^ seed)%33)-16)/16.0);
    MTLTextureDescriptor *view = [MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:MTLPixelFormatRGBA16Float
                            width:8192 resourceOptions:MTLResourceStorageModeShared
                            usage:MTLTextureUsageShaderRead | MTLTextureUsageShaderWrite];
    for (NSNumber *count in (quick ? @[@128] : @[@128, @1536])) @autoreleasepool {
        unsigned k = count.unsignedIntValue, groups = quick ? 2 : 16, words = groups*64*4;
        NSMutableData *oracle = [NSMutableData dataWithLength:words*4u];
        float *y = oracle.mutableBytes;
        for (unsigned i = 0; i < words/4; i++) for (unsigned c = 0; c < 4; c++) {
            float acc = 0;
            for (unsigned j = 0; j < k; j += 4) {
                unsigned a = (i*9+j)&4092u, b = 4096+((i*13+j)&4092u);
                float p[4];
                for (unsigned t = 0; t < 4; t++) p[t] = halfFloat(x[(a+t)*4+c]) * halfFloat(x[(b+t)*4+c]);
                acc = guestQuartet(p[0], p[1], p[2], p[3], acc);
            }
            y[i*4+c] = acc;
        }
        NSMutableArray *names = [NSMutableArray array];
        for (NSString *mode in @[@"none", @"inner", @"outer", @"raw"])
            [names addObject:[NSString stringWithFormat:@"texture_%@_%u", mode, k]];
        mslViewCase(lib, @"representative_texture", @"texture_buffer_fences",
                    [NSString stringWithFormat:@"rgba16float_k%u", k], input, words, groups, 64,
                    Float, names, exactPolicies(4), repeatOracle(oracle, 4), nil, view);
        note(@"reconstructed_workload", @[@"research/REPORT.md#controlling-for-heap-and-texture-overhead",
                                        @"research/AIR-MATMUL.md"]);
    }

    input = [NSMutableData dataWithLength:256*256*8];
    x = input.mutableBytes;
    for (unsigned i = 0; i < 256*256*4; i++) x[i] = halfWord(((int)(mix(i ^ seed)%65)-32)/32.0);
    view = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA16Float
                                                            width:256 height:256 mipmapped:NO];
    view.storageMode = MTLStorageModeShared;
    view.usage = MTLTextureUsageShaderRead;
    const unsigned words = 256*256;
    const unsigned weights[] = {1, 8, 28, 56, 70, 56, 28, 8, 1};
    NSMutableData *oracle = [NSMutableData dataWithLength:words*4u];
    float *out = oracle.mutableBytes;
    for (unsigned vertical = 0; vertical < 2; vertical++) {
        for (unsigned i = 0; i < words/2; i++) for (unsigned t = 0; t < 2; t++) {
            int pos = 2*(int)(i%128)+(int)t, line = i/128;
            float sum = 0;
            for (int k = 0; k < 9; k++) {
                int z = pos+k-4;
                z = z < 0 ? 0 : z > 255 ? 255 : z;
                unsigned at = vertical ? z*256+line : line*256+z;
                sum += halfFloat(x[at*4])*weights[k];
            }
            out[i*2+t] = sum/256;
        }
        NSArray *names = vertical ? @[@"blur_vertical_independent", @"blur_vertical_paired"] :
                                    @[@"blur_horizontal_independent", @"blur_horizontal_paired"];
        mslViewCase(lib, @"representative_texture", @"paired_shadow_blur",
                    vertical ? @"256x256_vertical_radius4" : @"256x256_horizontal_radius4",
                    input, words, words/128, 64, Float, names, exactPolicies(2),
                    repeatOracle(oracle, 2), nil, view);
        note(@"reconstructed_workload", @[@"https://github.com/sahib453/WinMac/pull/60",
                                         @"https://github.com/sahib453/WinMac/pull/63"]);
    }
}

static void shapedMatrices(id<MTLLibrary> lib) {
    for (unsigned narrow = 0; narrow < 2; narrow++) @autoreleasepool {
        unsigned m = narrow ? 9 : 50, k = narrow ? 32 : 128, n = narrow ? 3 : 32;
        unsigned threads = narrow ? 64 : 256, groups = quick ? 8 : 64;
        unsigned stride = m*k+k*n, words = groups*m*n;
        NSMutableData *input = [NSMutableData dataWithLength:groups*stride*2u];
        NSMutableData *oracle = [NSMutableData dataWithLength:words*4u];
        uint16_t *x = input.mutableBytes;
        float *y = oracle.mutableBytes;
        for (unsigned i = 0; i < groups*stride; i++) x[i] = halfWord(unit(i));
        for (unsigned g = 0; g < groups; g++) {
            const uint16_t *a = x+g*stride, *b = a+m*k;
            for (unsigned row = 0; row < m; row++) for (unsigned col = 0; col < n; col++) {
                float acc = 0;
                for (unsigned l = 0; l < k; l += 4) {
                    float p[4];
                    for (unsigned t = 0; t < 4; t++)
                        p[t] = halfFloat(a[row*k+l+t])*halfFloat(b[(l+t)*n+col]);
                    acc = guestQuartet(p[0], p[1], p[2], p[3], acc);
                }
                y[g*m*n+row*n+col] = acc;
            }
        }
        NSArray *names = narrow ? @[@"shape_scalar_narrow", @"shape_shuffle_narrow"] :
                                  @[@"shape_scalar_wide", @"shape_shuffle_wide"];
        mslCase(lib, @"representative_matrix", @"guest_order_tiling",
                narrow ? @"9x32x3_64_threads" : @"50x128x32_256_threads", input, words, groups,
                threads, Float, names, exactPolicies(2), repeatOracle(oracle, 2), nil);
        note(@"reconstructed_workload", @[@"research/SHAPES.md", @"research/MATRIX-GRID.md",
                                          @"https://github.com/sahib453/WinMac/pull/58",
                                          @"https://github.com/sahib453/WinMac/pull/59"]);
    }
}

static void ambientWorkload(id<MTLLibrary> lib) {
    unsigned points = quick ? 16*9 : 160*90, words = points*4;
    NSMutableData *input = [NSMutableData dataWithLength:4096*16];
    NSMutableData *oracle = [NSMutableData dataWithLength:words*4u];
    float *x = input.mutableBytes, *y = oracle.mutableBytes;
    for (unsigned i = 0; i < 4096*4; i++) x[i] = ((int)(mix(i ^ seed)%65)-32)/256.0f;
    for (unsigned p = 0; p < points; p++) for (unsigned c = 0; c < 4; c++) {
        float sum = 0;
        for (unsigned j = 0; j < 2304; j++) sum += x[((p*17+j)&4095u)*4+c];
        y[p*4+c] = sum;
    }
    mslCase(lib, @"representative_lighting", @"ambient_simd_gather",
            quick ? @"16x9_points_2304_cells" : @"160x90_points_2304_cells", input, words,
            points, 32, Float, @[@"ambient_serial", @"ambient_simd"], exactPolicies(2),
            repeatOracle(oracle, 2), nil);
    note(@"reconstructed_workload", @[@"https://github.com/sahib453/WinMac/pull/57"]);
}
