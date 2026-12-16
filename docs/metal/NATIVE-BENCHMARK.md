# Native Metal shader benchmark

From the WinMac checkout on Apple Silicon with macOS 15 or later:

```sh
tools/metal/bench-native.sh
```

Use `--quick` for a smoke run. The default output is
`bench-logs/metal-native-<chip>-<UTC timestamp>.json`, with a chip label such as
`m5-pro`. The runner uses the Metal device name when the CPU model is unavailable.
Use `--output PATH` to choose the filename. The runner needs Rust, Xcode command-line tools, and
[Apple Metal Shader Converter](https://developer.apple.com/metal/shader-converter/).
It checks for the converter and a usable Metal device before building the guest
fixtures. It uses `MSC_LIB` when set, then checks for an existing WinMac copy
or the standalone installation at `/usr/local/lib/libmetalirconverter.dylib`.
Only an x86-64-only converter needs Rosetta. Use a Terminal session with GPU
access. The benchmark needs no game files, Wine process, or WinMac setup.

The MPP case additionally needs the Metal 4 compiler, SDK headers and a Metal
device that can load its pipeline. Install the optional Xcode Metal toolchain
with `xcodebuild -downloadComponent MetalToolchain` if Xcode reports it missing.
The JSON records the reason when the MPP pipeline or a representative
buffer-backed texture view is unavailable.

| Suite | Comparison |
|---|---|
| Translated FP16 | A integer, B legacy host, C typed RNE, D both. Measures nearest-even and toward-zero casts, packed arithmetic, scalar FMA and a mixed workload. C and D must emit identical DXIL and match A's output bits. |
| FP16 repair | Repaired versus bare narrowing after plain half-derived add, subtract and multiply. Negated and arbitrary FP32 producers are diagnostic controls. The raw repaired case is checked against a CPU reference. |
| Native math | Half FMA, FP32 FMA then narrowing, and separately rounded half arithmetic. Precise and fast reciprocal, reciprocal square root, exp2 and log2 use the same finite inputs and have CPU references. |
| SIMD32 | Native integer sum, exclusive prefix, and ballot versus explicit shuffles. The ballot includes an explicit participation mask and a branch-local diagnostic. The sum includes an identical-kernel timing control. |
| Matrix | Batched 16×16×16 matrices on small integer and fractional half inputs. The baseline uses the guest-style quartet rounding sequence. Scalar FP32, SIMD-group matrix multiply and optional MPP use ordinary dot products. Each path is checked against the CPU reference for its own arithmetic. |
| PR #75 lowering | Compile both variants from the same guest instructions. Test finite and infinity class masks, the literal 0–1 median, and all UNORM2, UNORM8, UNORM10 and SNORM16 codes separately. A packed-vertex workload combines three formats and dependent shading arithmetic. |
| PR #114 cleanup | Translate a repeated SRV load and repeated FMA with cleanup off, REUSE alone, LOADS alone and both. Each variant is checked against the CPU output. |
| FP16 contraction | Four dependent packed accumulators execute 32 rounds on bounded inputs. The translated shader compares integer, legacy host, typed RNE and both switches. |
| Wave64 and light lists | Reuse the research seed, twelve mask populations and 64 changing predicates across two SIMD32 groups. Compare repeated and reused votes with identical barriers. A two-light tile test compares shared exchange with lane-local selection. |
| Addressing | Compare wide and narrow high-half reads for sole and split consumers. A separate dependent read stream compares scalar, vector and page-table addressing across 16,384 packed records. |
| Texture-buffer fences | RGBA16Float views over immutable inputs feed a packed quartet loop at K=128 and K=1536. Compare the same reads without fences, with a fence before each read, and with a fence before the loop. Raw buffer reads are a separate addressing comparison. |
| Representative matrix shapes | Use authored half matrices at 9×32×3 and 50×128×32. Compare scalar tiling and cooperative shuffles while preserving the guest's quartet rounding. |
| Shadow blur and ambient gather | A radius-four paired-sampling blur uses 256×256 RGBA16Float input and compares independent and reused samples in both directions. The full ambient workload compares serial and SIMD32 accumulation over 2,304 cells per point on a 160×90 grid. |

The JSON identifies translated shaders and authored Metal shaders separately.
Representative cases carry their research or PR references in `sources`.
The texture, matrix and light-list fixtures reconstruct the workloads using
authored inputs. They need no local captures, archives, or game cache entries.
The full HairOnly sampler-reuse comparison from
[#71](https://github.com/sahib453/WinMac/pull/71) still requires its original
shader and resource replay. The public tests cover the related vote and
uniform exchange changes without that fixture.

The timed section measures GPU command-buffer timestamps for one dispatch with
the same buffers and grid across variants. It warms pipelines and rotates their
order. The report includes the raw timings, median, p10/p90, output differences
against the baseline, available CPU-reference comparisons, and toolchain and
device metadata. The timings describe the synthetic dispatches. A gameplay
comparison needs measurements from the running title. Bitwise differences on
diagnostic and alternate-rounding paths are observations. Required equality,
CPU-reference or repeat-check failures are recorded in the JSON and return
exit status 3.

The console shows each variant's validation policy and its bitwise comparison
with the GPU baseline on separate parts of the same line. The JSON records
these as `validation.policy_outcome` and `validation.bitwise_matches_baseline`.
An `exact_cpu` check can pass while differing from the GPU baseline.
`numeric_cpu` reports the acceptance limits in `validation.tolerance`.
`observe` reports a diagnostic result. The existing `passed` field combines
the selected policy with the output write, input integrity and repeat checks.

## Adaptive warm-up

Full runs default to a 0.35-second adaptive warm-up timeout per case. Quick
runs use a fixed warm-up of four rounds. Use `--warmup-timeout SECONDS` to
choose an adaptive timeout in either mode, or `--fixed-warmup` for twelve
fixed warm-up rounds on a full run.

```sh
tools/metal/bench-native.sh --warmup-timeout 0.5 --output bench-logs/native-adaptive.json
```

The runner dispatches all variants once per round in rotating order. Each
warm-up block contains at least eight rounds and spans at least 40 ms of
wall time. Warm-up is stable when the last three block medians for every
variant fit within 3% of that variant's lowest median in the window. When
the deadline is reached, the runner finishes the current round and starts
sampling with `warmup.status` set to `timeout`. Both outcomes retain the
completed warm-up block medians and elapsed time. Correctness status is
independent of warm-up status. Measured samples can still drift after a
stable warm-up.

## Batched timing for short kernels

```sh
tools/metal/bench-native.sh --batch-short --output bench-logs/native-batch.json
```

`--batch-short` adds batch measurements for a case when its single-dispatch
baseline median is at most 50 µs. Every variant in an eligible case runs
eight dispatches in one command buffer with a separate output buffer for each
dispatch. Before and after timing, the runner checks all eight outputs against
that variant's single-dispatch output. Batch warm-up uses the selected fixed
or adaptive warm-up policy on its own sequence of command buffers.

The report preserves single-dispatch timings and records batch eligibility,
the baseline median used for the cutoff, the batch size, and the batch warm-up
outcome. Each batched variant includes both `batch_gpu_time` for the full
command buffer and `amortized_gpu_time_per_dispatch` for that time divided by
eight. Compare the latter as throughput under batching. Across Macs, compare
batched figures for cases that qualified on both devices.

## Paired changes and timing drift

Each variant reports a `paired_delta` against the named baseline. For each
measured round, the runner subtracts the baseline time from the variant time
and divides that difference by the baseline time for the percentage change.
The report saves both distributions, with median and p10/p90. Negative values
mean less GPU time. Batched absolute differences are expressed per dispatch
and each percentage compares batches from the same round. The existing
`gpu_time_change_pct` field continues to compare the two overall medians.

The timing report also saves medians from four consecutive blocks of measured
samples. It flags drift when the largest and smallest block medians differ by
more than 3% of the smallest. This is a spread check on the measured region,
separate from the warm-up result and the correctness verdict. The paired
percentage block medians show how the relative change moved over the same
rounds.

`identical_code_controls` lists variants that share a converted Metal library
hash or use the same named Metal kernel. These comparisons use the same
paired method and show how much timing can vary with identical code in that
case. The console displays the paired median and spread, the chronological
timing blocks, and the drift flag for both timing modes.
