# Testing the Gather split beyond two programs

See [the two-pass design](INTERVALS.md) and [reproduction commands](REPRODUCE.md#family-wide-gather-screen). All input tables, images and class lists here are synthetic. These complete shaders retain game logic and remain in ignored directories.

## Eligibility and a different ABI

**Verified offline.** [All seven graphs](rt/raw/family/screen.csv) have two pairs of 3D writes to separate float volumes with identical XY. With the test root they target 284 and 283. The [screen](rt/scripts/family_screen.py) also detected an unsafe assumption. Three MSC signatures place the resource heap at argument 7. Using argument 6 as in the first two programs would have selected the root. Those mismatched modules were never submitted.

[The proof prototype](rt/scripts/family_check.py) checks the actual typed AIR of each backend. It follows coordinates and colors through vector construction, checks mip, alpha and signed comparison, latch and safety cap, requires no escaping loop-local values, and rejects other users of those output handles. It also checks for unknown operations and that the coordinate and handle definitions cannot execute again after a store. It accepted the originals and renamed equivalents, and [rejected 322 local edits](rt/raw/family/mutants.csv) covering 23 failure kinds per module. Some negative inputs deliberately violate SSA. This is a restricted recognizer that relies on well-formed input IR.

**Host conditions.** Check identical view format, one writer per XY for the entire invocation, in-bounds coordinates, nonaliasing output and input views including alternate handles, no intervening observers or barriers, sufficient scratch, explicit buffer availability, tracked ordering and a compatible consumer before enabling. Neither the synthetic heap addresses nor ownership follow from AIR structure alone. Always retain the unmodified entry as fallback.

**Verified on M5 Pro.** [Extend the kernel argument metadata and function types](rt/scripts/family_air.py) with a read-write device pointer to uint4 at location 3. Leave argument buffers 0–2 unchanged. Both direct and MSC producers take this explicit pointer. Repack the original containers. The older descriptor 319 is left empty. All 28 original and modified libraries passed [strict reload with reflection](rt/raw/family/reflect.csv). Every changed PSO has a fourth used read-write binding, `ranges`. [Native bodies](rt/raw/family/native.csv) grew, including 48,042→49,720 bytes for 776d MSC and 54,622→56,060 for 87df direct.

[Shared curve](rt/raw/family/abi-curve/scores.csv) and [private mix](rt/raw/family/abi-mix/scores.csv) execute a single grid on 776d and 8bbc. All 80 image checks passed. Both routes reproduced the prior heap-based records for each fixture byte for byte. **Preliminary.** Paired medians fell 19–45% versus the unmodified same route. Clock conditions varied sharply across runs. These tests support ABI viability, with no measured preference between the two scratch bindings.

## Extending complete replay to the seven programs

**Source and verified host walks.** The [encoder](rt/scripts/family_model.py) and [interpreter](rt/scripts/family_cpu.py) extend the earlier checked host graph. [Layouts](rt/raw/family/model/shapes.csv) now include 70–78 constant entries and a comparison sampler at index 6 or 7. The three programs with wave ORs also need an RGBA32Uint texture buffer at 21, images 70 and 74 and checks on 32 indirect reads into buffer 116. The lane-ID broadcast is recognized only at entry with all 32 lanes active. Its sole user discards the low five bits. Other first-lane reads must still be uniform. The same modeling limitations as [the first device fixture](WHOLE-GATHER.md) apply.

**Verified negative controls.** The [initial probe](rt/raw/family/pilot.log) caught a 64-layer image too small for the first mask fetch. The initial bin index reaches 32, with six layers per bin and offset 5. A [198-layer fixture](rt/raw/family/wide-1024.log) suffices for the two mask words tested, 0 or 1. A malformed high-bit mask caused [layer 215 and byte 109,328](rt/raw/family/model/wide-87df-short-3f800000-2/cpu.log) on a subsequent indirect fetch. Only CPU checks ran for those invalid cases.

**Verified M5 Pro.** [Ten panels](rt/raw/family/grid.csv) run the complete stock MSC, transformed MSC, direct and transformed direct versions on the short depth distribution. Each uses one grid of 1,024 groups, 32 lanes per group, ascending row order, one warmup and eight rotated measured commands per build. Each grid covers 3,570 separate columns, 12,528 ranges, and 242,760 voxels in each volume. All four builds reproduce the MSC result across all ten surface checks in each panel, 400 comparisons including controls. Both transformed paths also exactly match every predicted interval record, using the stock device RGB and the host-predicted positions, cutoffs and endpoints. All 40 native main hashes agree with the separately archived PSOs.

| Shader | Mask | Storage | MSC µs | Split µs | Paired Δ | Direct µs | Split µs | Paired Δ |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| 776d | 0 | shared | 248.7 | 195.7 | −19.0% | 230.1 | 187.6 | −15.0% |
| 87df | 0 | private | 266.1 | 207.6 | −22.6% | 245.5 | 205.7 | −13.8% |
| 87df | 1 | private | 292.8 | 223.6 | −21.3% | 249.8 | 221.3 | −11.5% |
| 8bbc | 0 | shared | 257.4 | 192.7 | −19.7% | 222.4 | 190.6 | −14.6% |
| 84ea | 0 | private | 204.8 | 131.4 | −35.1% | 243.1 | 131.4 | −45.2% |
| 8a7b | 0 | shared | 259.4 | 142.4 | −43.0% | 282.6 | 147.6 | −47.2% |
| 8a7b | 1 | shared | 297.2 | 158.3 | −47.8% | 280.7 | 154.1 | −46.3% |
| bc6c | 0 | private | 261.9 | 144.2 | −41.0% | 265.0 | 143.5 | −40.6% |
| bc6c | 1 | private | 262.6 | 154.5 | −36.3% | 257.2 | 147.3 | −41.3% |
| c7fe | 0 | shared | 197.8 | 137.8 | −29.6% | 217.3 | 133.3 | −30.6% |

**Preliminary.** Every paired median favors the split on this distribution. All scratch clears and encoder transitions are in the GPU duration. The twenty comparisons share related programs and similar input distributions. The [earlier short case](INTERVALS.md#keeping-the-count-in-ssa-and-testing-overlapping-ranges) regressed for a different order. Do not extrapolate the percentages to the historical profile.

### Confirming dynamic reads

**Verified.** The bit-zero selector alone did not change the output images with the three used payload components set to zero. [Instrument just the additional typed reads](rt/scripts/family_typed.py). Set a recognizable value in the otherwise unused fourth component, without altering the XYZ values, and accumulate read type, index sum and marker sum per thread using buffer 3. On the separate diagnostic builds, [all 12 sets of 32,768 lane records](rt/raw/family/typed/verification.csv) matched the independent model, including zero reads with mask 0 and 150,436 integer reads with mask 1 per grid. All 120 surface comparisons matched the original. This verifies execution in the instrumented builds. Per-lane sums cannot establish the order of reads or the exact code of an uninstrumented pipeline.

### Numerical model

**Verified CPU intervention.** [Baseline host errors](rt/raw/family/host.csv) above the [earlier threshold](EXP.md) occur only on surface 287. The original independent exp2 lookup reproduced 225,654/225,654 arguments at the final triple on the three larger programs. Replacing those host operations reduced errors from 10,602 to 1 per panel. Only two calls hit the same table in each of the smaller programs. A [fresh 5,965-input test](rt/raw/family/exp/new/table.csv) yielded identical results across the original six standalone kernels. Of those, 2,716 were nearest binary32, 2,124 one step higher, 1,118 one lower and seven two lower. [Adding the new exact mappings](rt/raw/family/exp/new/results.csv) reduced errors from 46,668 to six per panel. Host visits, resource counts and interval events did not change. The CPU model remains approximate. The performance comparison uses full byte equality against MSC on the same device.
