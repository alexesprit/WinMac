# Recognizing the work before DXIL

[Performance and capture coverage](MATRIX.md) · [Direct backend](SSA-AIR.md) · [Concrete layout tests](replay/raw/matrix-hardware/route2/) · [Mutation results](replay/raw/matrix-hardware/pattern-mutations.csv)

**Decision.** A compiler can recover a narrow local FP16 recurrence from live WinMac values. Replacement also needs a memory and control-flow argument. Keep the optimized fallback when either part is unknown.

## How often the pattern occurs

**Verified.** [Screened 2,734 compute IDs](replay/raw/matrix-hardware/extra1/complete.csv), including 1,016 that occur in at least one of eight historical tables. The first exporter returned [2,252 graphs](replay/raw/matrix-hardware/survey-graph.csv). A [temporary inventory build](replay/scripts/matrix_missing.py) recorded atomics and constant tables and recovered 468 more. No change to the runtime or executable backend. Thirteen unobserved RT shadow programs failed on a lane-mask join. The one active missing graph was MinTimestepReduce, rejected on a descriptor read as data. Its [decoded operations](replay/raw/matrix-hardware/compute.csv) include no fused multiplies. There is still no blanket proof about all shader workloads or later game versions.

[The matcher](replay/scripts/matrix_pattern.py) uses no program ID or name to accept a graph. It follows byte selection, packing, shifts, masks, extension and half conversions. Each of six tiled graphs and each of the three retained FP16 baselines has all of the following.

1. Sixty-four rounded odd products feed the third operand of 64 distinct FP32 FMad nodes. Pairs of rounded FMad results feed 32 horizontal sums.
2. Two ordered sets of 16 updates use 64 distinct guarded half inputs from threadgroup memory. Each set contains every combination of four left and four right quartets.
3. Sixteen independently initialized accumulators feed back into the inner and outer loops and reach distinct final adds. [Traced relationships](replay/raw/matrix-hardware/chains.csv).

The same screen found four 1×4 vector forms, two using a wave operation and two using threadgroup memory. In both categories **three programs appear in the captures**. The structural test accepts inactive transpose forms too. It deliberately makes no inference about the weight layout from a pattern name.

## Testing the boundary

**Verified.** [Changing actual graph relationships](replay/scripts/matrix_mutations.py) preserved node counts. Across nine graphs the matcher rejected all 81 arithmetic, pairing, rounding, initializer and feedback corruptions. Swapping all multiplicands retained the local form in all nine. Every one of 27 bad reads, zeroed stores and disabled barriers also retained it. The last result is a reason to require a second check.

**Verified in a bounded interpreter.** The [address tracer](replay/scripts/matrix_route.py) generates private C from the three retained graphs and uses [16-bit origin labels](replay/src/matrix_route.h) in place of arithmetic. It follows executed branches, selected predecessor values, descriptor indices, typed component positions, shared-memory writes and workgroup barriers. For each committed output it requires the actual source labels to describe A[i,k] and B[k,j] in order, a matching C read and a unique write. The arithmetic and address checks are independent of the GPU numerical tests. Labels emulate origin through conversion and packing. They do not emulate NaNs or verify Metal memory visibility.

The union of possible predecessors tainted 30 scalar-program branch and address values. The executed paths retained no such dependence. This is why a path-insensitive test alone would reject e457. Over all 68 sizes with integer views at heap slot 39 and floating-point views at 0 and 137, **20,920,800 ordered pairs and 293,775 output words** passed. The [nine layout and synchronization negatives](replay/raw/matrix-hardware/badRoute/checks.csv) on the retained baselines all failed as intended.

| Trace | Groups checked | Ordered pairs committed | Extra B half reads |
|---|---:|---:|---:|
| [f842](replay/raw/matrix-hardware/route2/all0.csv) | 45 | 15,360,000 | 0 |
| [e457](replay/raw/matrix-hardware/route2/all1.csv) | 195 | 476,640 | 195 |
| [0709](replay/raw/matrix-hardware/route2/all2.csv) | 195 | 5,084,160 | 0 |

**Verified negative and control.** [The initial trace](replay/raw/matrix-hardware/route1/pilot1.log) required every access to fit within the logical matrix. E457 issues a fourth scalar read on the last row of the three-column right operand. The corrected model distinguishes physical backing from logical extent and fails if an excess read contributes to an active output. Every tested e457 group reads one extra half at B[K×N]. This is a modeled source access. The Apple compiler may remove it.

The [GPU probe](replay/scripts/matrix_padding.py) used both typed views, all 32 narrow sizes and six kernels including stock, optimized FP16, reused SIMD and MPP step. Replacing just that padding with eight bit patterns including infinities and NaNs changed **0 of 476,640** output words. Changing the final valid word changed [19,860 of 59,580](replay/raw/matrix-hardware/padACheck/sensitivity.csv), with a difference in every control array. No out-of-allocation read was attempted.

**Scope.** These checks use valid fixtures at recorded sizes, slice zero, known strides, disjoint active ranges and one grid convention per group size. This is an offline discovery and validation method. A general fast path would need a cheaper symbolic proof, deployment and binding guards, and an independent numerical and performance case.

## Other arithmetic and reproduction

**Verified within the screen.** [FP32 geometry](replay/scripts/matrix_geometry.py) compares direct input values, then follows FP32 products, FMads and sums looking for reuse of ordered operand sequences. Of 858 [observed compute graphs](replay/raw/matrix-hardware/geometry.csv) with at least four potential products, 39 had a pair of values each multiplied by at least eight common others. None of those 39 had a complete four-by-four grid in one block or a shared ordered eight-term input series. One other shader, CompressBC7Mip0, has a symmetric eight-term window. [Graphics stage inventory](replay/raw/matrix-hardware/graphics1/metrics.csv) covered 821 pixel, 466 mesh and 197 vertex programs seen in opening and exterior PSO binds. None matched the local FP16 tile recurrence. Graphics counts describe stage presence. They are not draw counts or cost.

**Limits.** This screen does not trace sums through arbitrary PHIs, regrouped terms or extra conversions. It can miss a distributed matrix product or an alias expressed by different SSA names. A four-by-four product in an inner loop can also appear as a single scalar pair in static code. Treat the results as evidence about the investigated representations.

Run `bash replay/scripts/matrix_recognition.sh audit` after the three [hardware studies](MATRIX.md#reproduce). The checks parse retained results and rerun the bounded CPU traces. Substitute `run` in a fresh experiment directory with the same input captures, local compiler fixture and offline Cargo cache to regenerate. [Inventory exporter](replay/scripts/matrix_missing.py) and [graphics inventory](replay/scripts/matrix_stages.py) compile isolated temporary copies. Input graphs are identified by SHA-256. Streaming census files hold resumable row-level results and diagnostics in ignored local storage. [First export](replay/raw/matrix-hardware/survey-graph.jsonl) · [Extended export](replay/raw/matrix-hardware/extra1/additional.jsonl) · [Typed graphics presence](replay/raw/matrix-hardware/graphics1/graphics.csv).

## Do the FP32 hits provide a second matrix dimension?

**Source and graph evidence.** The [reuse screen](replay/scripts/matrix_sharing.py) follows operand dependencies to thread indices and indexed loads. All 17 mesh programs with shared ordered eight-term windows are skinning. In one case a single weight vector multiplies 20 vectors, but the eight weights and 160 factors all reach indexed data. The values could coincide across threads. No static invariant establishes that. [Candidate list](replay/raw/matrix-hardware/sharing.csv).

[Extending the windows](replay/raw/matrix-hardware/contractions.csv) recovers three nine-term dot products sharing a vector in each of the two classified raymarch reconstruction shaders, light atlas sprite, LightMap and DensityShadowUpscale. Even if the coefficients are identical across threads, these yield one output column when stacked. DensityShadowUpscale also has lane dependencies on the shared side.

**Verified exception.** CS_CompressBC7Mip0 contains a symmetric four-by-four Gram matrix per thread. [DXIL and AIR](replay/scripts/matrix_gram_air.py) confirm the ten distinct ordered 16-term products, a select of positive zero on a zero exponent in either first operand, then 15 FP32 FMAs per chain. The captured and locally re-emitted rooted DXIL agree byte for byte. No FP16 packing is involved. Only 16 calls in opening B and 122 in C, none in the other six tables.

**Measured sensitivity.** Both [FP32 matrix implementations](replay/src/matrix_fp32.metal) agreed with the fused reference on 320 integer and 1,280 ordinary finite outputs. Separate roundings changed 610 finite results. Omitting the special first product rule changed [24 of 320](replay/raw/matrix-hardware/gram2/results.csv) stress results on each path. The first unfused control contracted even with fast math disabled. The reported test uses an explicit volatile product to prevent that.

[Contraction benchmark](replay/src/matrix_gram_cost.metal) starts with four vectors per thread and returns ten values to that thread. The cooperative variants stage the vectors, use transposed reads, issue two SIMD-group barriers and keep only diagonal subtiles. They use 18,944 bytes of scratch per 64 threads and fall back for a zero exponent in the first sample or any nonfinite input in the subgroup. [All 163,840 words](replay/raw/matrix-hardware/cost1/diff.csv) matched per path for each of two generated sets. [Ordinary input medians](replay/raw/matrix-hardware/cost1/summary.csv) were 14.15 µs local FP32, 56.90 µs staged scalar, 21.52 µs SIMD and 21.82 µs MPP. These include exchange and guard costs on 16,384 panels. No end-to-end BC7 replay or general floating point equivalence follows.

After recognition run `bash replay/scripts/matrix_secondary.sh audit`. For a clean regeneration use `run` with the existing [demand compiler](replay/scripts/matrix_fixtures.py) and PR 58 adapter. [Saved audit](replay/raw/matrix-hardware/secondary-audit.log).
