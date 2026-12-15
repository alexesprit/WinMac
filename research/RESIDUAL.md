# The last sixteen FP16 repairs

[Rejections](msc/raw/residual/rejections.csv) · [Exhaustive checks](air/raw/residual/summary-1024-012.csv) · [Counterexamples](air/raw/residual/summary-4-01234.csv) · [Full MatMul](air/raw/residual/matrix/comparisons.csv) · [Recorded shapes](air/raw/residual/shapes/forward-back-effects.csv)

## Reason to test the producer

**Source.** The existing [use proof](msc/src/demand.rs) can drop the correction to a nearest-even f32→half result if every live path discards it or widens it via a measured canonicalizing operation. Its conservatism matters when an integer or store can observe NaN bits. [Tracing](msc/scripts/residual_trace.py) the first reason for refusal gives 1,345 remaining repairs on 126 programs. Of these, 735 first reached stores, 215 an OR, 81 a left shift and 44 an arithmetic right shift. These counts use the live module actually returned, among 217 programs with the candidate lowering from the 770-input screen. The final 16 in f842 reach the arithmetic shift. [Updated PR 45](https://github.com/sahib453/WinMac/pull/45) at eaf228a retained the same lowering and bitcode sources as fae81fc. [File check](msc/raw/residual/pr45.csv). The GPU glue and emit/mod.rs differ. The study uses the pinned private compiler.

**Hypothesis.** If both operands of a plain FP32 addition are direct half widenings, every FP32 NaN it produces on this target may already be 0x7fc00000. The signed NaN correction and bare conversion would then agree at the **raw output**, including for non-widening consumers.

## Check before simplifying

**Verified on Apple M5 Pro.** [Three separate pipelines](air/scripts/residual_pair.py) write the repaired result, bare native narrowing and original FP32 result respectively. They retain the same MSC raw buffer entry and strict archive checks. The [CPU oracle](air/src/residual_oracle.inc) decodes the two halves in a 32-bit counter, uses FP32 arithmetic with contraction disabled, predicts canonical NaNs and implements the signed payload and round-to-nearest-even rules with integer operations. The observed FP32 arm independently checks that canonicalization assumption. All 65,536 decoded words round-trip through the reference, with NaNs mapped to 0x7e00.

| Producer | Inputs | Observed FP32 NaNs | Noncanonical NaNs | Incorrect bare results |
|---|---:|---:|---:|---:|
| Plain add | 4,294,967,296 | 263,987,198 | 0 | 0 |
| Plain subtract | 4,294,967,296 | 263,987,198 | 0 | 0 |
| Plain multiply | 4,294,967,296 | 263,987,204 | 0 | 0 |
| Negate after add, four chunks | 16,777,216 | 4,587,136 | 4,587,136 | 4,587,136 |
| Interpret arbitrary input as FP32, four chunks | 16,777,216 | 4,194,304 | 4,194,304 | 4,194,304 |

All repaired, FP32 and guard checks passed. Each full sweep visits every ordered pair once in 1,024 chunks. The controls use four selected chunks, including the last. They are counterexamples to generalizing the result across operations. The test covers the emitted kernels, device and compiler versions here. It cannot guarantee that all optimized contexts preserve these semantics. The kernels do not justify folding a negated result, a contracted expression or a raw FP32 input.

## Check the full translated programs

**Verified.** [Match the exact AIR data flow](air/scripts/residual_matrix.py) from two half conversions through unflagged fadd, signed correction, native truncation and select. Redirect the 16 selects to their already computed native alternatives. Let the Apple compiler eliminate dead operations. Compare against both the untouched library and the same writer with no edits. Re-read embedded direct bitcode with LLVM 14. A saved text rendering lost a type suffix. Optimized direct libraries can change bitcode on reassembly while reproducing the same text.

The [guarded PR 71 descendant runner](GUARDED.md) compares 13 arms, including stock. Each uses the same converted heap ABI. All 195 arrays from [15 difficult fixtures](air/raw/residual/matrix/edge/words.csv) matched stock bitwise with guards. This includes every possible initial half value with zero multiplicands, signed zeros, tiny, finite, mixed, long, NaN and infinity cases. The CPU field is a placeholder in those fixtures. Both ordinary orders matched stock and the real CPU reference on another 156 arrays. The four [no-edit archives](air/raw/residual/matrix/forward/layout-8-32-8/native.csv) preserve main, prefix, GPU metadata and relocations. Edits reduced the mains by 1,198–1,248 bytes. The tagged path also changes its prefix.

**Preliminary.** 39 rotated samples per order, 78 pairs total. At 8 × 32 × 8 the change saved 4.22/8.02/7.88/8.71% over reassembly in tagged, combined source, direct graph and optimized MSC AIR respectively. At 64 × 1536 × 128 the equivalent savings were 1.00/0.41/1.14/1.13%. These use the 16 × 16 program. The recorded short matrices use distinct 8 × 8 programs.

## Recorded dimensions and two dispatch schedules

**Verified.** The [shape adapter](air/scripts/residual_shapes.py) reuses the [earlier shape harness and checker](SHAPES.md) on private library copies. Compare three programs with four lowering profiles, each before and after reprinting and with the edit. Add current WinMac and handwritten Metal controls for 14 modes. Tagged uses the existing half proof. Combined adds LDS bounds and reader analysis. Graph sends matching WinMac SSA to AIR. View is the guarded direct [viewthrp experiment](direct/scripts/ssa_views.py) with the product fence retained. Each uses the original heap interface, checked disjoint active ranges, 8 × 8 or 16 × 16 groups, one output owner, identical inputs, shapes and constants.

All 12 [no-edit controls](air/raw/residual/shapes/diag/native.csv) matched archived mains, prefixes, GPU metadata and relocations. The diagnostic included one and three accumulations. All 252 arrays agreed with stock. Across 2,306,220 checked words, every one of 577,080 CPU disagreements was NaN vs NaN. All 3,808 ordinary arrays in four timing cohorts matched stock and the CPU bitwise, including 5,483,800 half words. All guards passed. Timed trials were separate from validation. The runners report dispatch counters unavailable.

**Preliminary.** Each cell below is the change relative to a reassembled, unedited control in a frequency-weighted serial sum. Each order uses two warm-ups and 14 rotated trials per shape. Reverse both the size sequence and order of variants. The 32-dispatch commands retain inter-dispatch buffer and texture barriers. [Batched](air/raw/residual/shapes/forward-back-serial.csv) · [Single](air/raw/residual/shapes/one-oneback-serial.csv) · [Analysis](air/scripts/residual_weights.py).

| Profile | 32 forward | 32 reverse | Single forward | Single reverse |
|---|---:|---:|---:|---:|
| Tagged | −4.10% | −2.03% | −3.77% | −5.52% |
| Combined | −1.51% | −2.69% | −4.37% | −5.08% |
| Graph | −1.73% | −2.51% | −5.44% | −4.65% |
| View | −1.70% | −1.84% | −6.25% | −3.87% |

For example, tagged decreased from 52.14 to 50.00 ms summed across the 2,592 counts in the first batched cohort and from 51.92 to 50.87 in reverse. Its paired shape medians improved on 68 then 66 of 68 sizes. Across profiles the absolute duplicate shift reached 0.38% batched and 1.86% single. Single-dispatch absolute times were unusually high in this session, including stock and handwritten Metal. Compare within a cohort. Synthetic inputs and the serial weights cannot establish gameplay speed or GPU overlap. The directional result warrants an isolated compiler trial.

## Reproduce

Run from `research/`. Keep the writer pinned. [Storage](STORAGE.md) describes local recovery. Requires the [demand census](REPRODUCE.md), `direct/artifacts/full/round.demand` inputs, saved [guarded](GUARDED.md), [recorded shape](SHAPES.md) and [direct graph](SSA-AIR.md) studies. The previous run remains on disk. Use `audit` for existing data. `run` reuses complete bundles, refuses partial measurements and writes only inside the private study or temporary replay staging.

```sh
for d in /var/run/com.apple.security.cryptexd/mnt/com.apple.MobileAsset.MetalToolchain-*/Metal.xctoolchain/usr/bin
do
  if "$d/metal-opt" --version | grep -q '32023.922.4'
  then export PATH="$d:$PATH" && break
  fi
done
metal-opt --version
bash air/scripts/residual_audit.sh
```

On a fresh study with the prerequisites, set the same PATH and run the following. For the archived failures see [the initial path refusal](air/raw/residual/matrix/pilot/layout-64-128-128/run.log). The successful runner honors the upstream requirement for a new output directory outside the checkout and immediately copies results to ignored local storage.

```sh
set -e
python3 msc/scripts/residual_trace.py run
a=air/scripts
python3 "$a/residual_pair.py" run build
python3 "$a/residual_pair.py" run 4
python3 "$a/residual_pair.py" run 1024 add sub mul
python3 "$a/residual_matrix.py" run build
for k in smoke edge forward back
do python3 "$a/residual_run.py" run "$k"
done
python3 "$a/residual_score.py" run
for k in build diag forward back one oneback
do python3 "$a/residual_shapes.py" run "$k"
done
python3 "$a/residual_weights.py" run forward
python3 "$a/residual_weights.py" run forward back
python3 "$a/residual_weights.py" run one
python3 "$a/residual_weights.py" run one oneback
bash "$a/residual_audit.sh"
```
