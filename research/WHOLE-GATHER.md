# Full Gather programs with synthetic bindings

[Four further stress profiles](EXP.md) · [Graph reader](rt/scripts/whole.py) · [Host interpreter](rt/src/whole_cpu.cpp) · [Inputs](rt/src/whole_data.hpp) · [Metal driver](rt/src/whole_device.mm) · [Reproduction](REPRODUCE.md#whole-gather)

**Verified.** The two unmodified MSC libraries corresponding to 776d and 8bbc now run with a synthetic classification buffer, synthetic descriptor tables and images. Together they accounted for 2.6124 ms of the old instrumented profile. Nothing here measures the original data or frame performance. The full direct AIR builds and the MSC early-CSE variants also ran. Full dispatch here means all instructions are present in the executable. Coverage depends on the fixture. Neither shader has been reproduced independently in MSL.

## Resource and control checks

**Verified on the retained graphs.** The [stream compiler](rt/scripts/whole_code.py) parses each of the two symbolic modules from the [late split](RT-SSA.md). It reduces address expressions using the fixture root and checks every mask, offset and read width. Both shaders have 209 raw reads. All end within the first 3,412 bytes of their own 32 KiB table. Only the format table has an index calculated from a descriptor ID. The computed slot is 273. The high bit of the format entry selects the unsigned R32 view of a 1,024-word tile list. The live 32-byte constants start at the root base. Its next addresses point at formats and eight sampler records. Bind the resource heap, dynamic sampler placeholder and root at Metal indices 0, 1 and 2. Each record is 24 bytes. [Bindings](rt/raw/whole/776d835da5ffa646-handles.csv) include eleven raw tables, one typed view and forty images.

**Verified for the tested inputs.** The host executes the typed WinMac graph independently of DXIL, MSC and direct AIR. It tracks 32 lanes, simultaneous phis, the lowest pending block, all image coordinates, ownership of writable texels, table bounds, valid numeric casts and shifts, a conservative visit cap and WinMac's safety exit. First-lane operations had uniform arguments. This is a restricted test interpreter. It assumes structured block ordering and synthetic nearest samples with a single mip and constant surfaces for gather, and cannot detect shared errors upstream of the split. Its CPU math uses binary32, Apple denormal flushing and explicit fused operations.

**Verified negative.** Host-only mutations reject equal local extrema, a shortened image, a NaN conversion and two workgroups sharing one tile. The 3 × 3 extrema need a unique winner for each 3D output column. The fixture gives each of the nine positions a distinct exactly representable value. There are 32 × 32 groups, each 8 × 4, writing eight 256 × 128 2D outputs and two 86 × 43 × 72 volumes. Each volume gets 242,760 writes. The tests include unused layers and edge texels.

## First two cases

**Verified.** The [first panel](rt/raw/whole/whole.csv) restores every output before each command, verifies archive hits and compares all output bytes to the first run of the respective variant on each repetition. All 240 saved surfaces from eight panels, three variants and ten images match the independent host interpreter exactly, including untouched regions. [Masks and sample counts](rt/raw/whole/776d-full1.txt) use synthetic values. Modes 0 and 1 differ at a single threshold. They visit 22 and 55 of 232 blocks in the host model. Many channels are constant. Observed coverage is a host prediction, not a GPU trace.

**Preliminary.** The [resident panel](rt/raw/whole/serial.csv) records microseconds per dispatch. Every pass has eight independent output sets with shared read-only inputs. The next pass reuses the same sets and restores the only two read/write textures (285 and 290). Each of 12 timed trials rotates the order. After timing, a separate invocation of each build snapshots all eight sets and compares them to one another and the host. Correctness of individual timed invocations is not read back in this version. Forward / reverse medians are shown.

| Input | MSC | Early CSE | Direct AIR |
|---|---:|---:|---:|
| 776d mode 0 | 127.7 / 119.2 | 123.6 / 125.4 | 121.5 / 122.3 |
| 776d mode 1 | 141.9 / 150.8 | 138.5 / 142.0 | 150.4 / 152.2 |
| 8bbc mode 0 | 128.0 / 119.2 | 124.1 / 114.3 | 118.5 / 133.7 |
| 8bbc mode 1 | 149.9 / 147.4 | 144.5 / 148.6 | 152.1 / 152.8 |

The original and early-CSE archive mains are byte-identical on both programs. Their paired differences from −9.2% to +7.2% give a useful control on the strength of other evidence. No reliable speedup is demonstrated.

## Clock controls

**Verified.** Only the timestamp set was exposed. The driver uses [stage boundaries](https://developer.apple.com/documentation/metal/sampling-gpu-data-into-counter-sample-buffers), [resolved counters](https://developer.apple.com/documentation/metal/converting-a-gpus-counter-data-into-a-readable-format) and [paired CPU and GPU timestamps](https://developer.apple.com/documentation/metal/mtldevice/sampletimestamps%28%29). The CPU and GPU pair values are equal in nanoseconds on this device. Convert only the independently measured Mach ticks with the Mach timebase. The separate device frequency query returns 24 MHz. Using that frequency directly on resolved nanoseconds would be wrong here.

**Rejected data.** [Clock checks](rt/raw/whole/clock.csv) detect a factor of 125/3 error in time-pilot1, high variance with per-pass copies in time-pilot2 and 30 / 29 out-of-order or overlapping intervals when outputs were fully disjoint between builds. The last pair summed to about 350 ms on command buffers lasting about 230 ms. The [ordered variant](rt/scripts/whole_batch.py) and [independent audit](rt/scripts/whole_audit.py) require in-order intervals and an enclosing GPU time bound.
