# Matrix work inside M5 Pro archives

[Gameplay relevance](MATRIX.md) · [Complete reproduction and audit](agx/scripts/matrix_native.sh) · [Measurements](agx/raw/matrix/) · [General AGX study](agx/README.md)

**Verified, limited to archived programs.** The [ordinary MPP half and float controls](agx/raw/matrix/bodies1/equality.csv) have identical extracted main bytes for each of the three tiled workloads. The comparable SIMD-group (SG) programs have different bodies. The arithmetic experiments below explain why changing the MPP destination spelling alone cannot recover WinMac's rounding sequence. They do not establish the final in-memory instruction addresses.

## What the regions do

Reused the feasibility archive writer, strict loader and extractor. [Synthetic Metal](agx/src/matrix_probe.metal), [generation and host](agx/scripts/matrix_probe.py). Each threadgroup has 32 threads. Compare guarded output and unchanged inputs. [132 original controls](agx/raw/matrix/ladder2/full.csv) returned all 30,976 small-integer words exactly. Only the synthetic archives receive changes and only from matching compiler outputs. GPU output for each modified archive is read on a strict hit in a fresh process.

**Verified.** [Whole donor substitutions](agx/raw/matrix/flip1/windows.csv) changed only proposed matrix regions in 35 of 38 program pairs. Skipped three 8×16 transpose pairs with broader code changes. All [140 cross-loads](agx/raw/matrix/round1/donors.csv) matched the actual donor on identical inputs, including its differences from a wide CPU sum. In shf100 → shf101 the sole byte +3 changes `1a` to `2a`, exchanging A×B and B×A. In 16³ cooperative MPP, +8 XOR `08` transposes B. Offsets here are decimal from the tested region start, masks hexadecimal.

**Verified in the tested types.** [Mixed operand controls](agx/scripts/matrix_mixed.py) give independent selectors. The 32 unmodified programs and 192 strict loads including 128 swaps all match the expected float result. Each pair differs in just one bit. Same input bytes, two known interpretations, with and without C and transposition.

| FP32 output and 16-bit inputs | Region | A half instead of BF16 | B half instead of BF16 |
|---|---:|---|---|
| [SG](agx/raw/matrix/mixsg1sw/windows.csv) | 14 B | +10 OR `04` | +8 OR `08` |
| [MPP](agx/raw/matrix/mixmp1sw/windows.csv) | 10 B | +6 OR `04` | +7 OR `40` |

Do not classify arbitrary SG inputs from those bits. FP32 and BF16 input controls can have both bits clear. [The public G17g study](https://github.com/ADevWithAnIdea/agx-re/tree/c677ff970ca9d5ab98770100e790f8a62c60a2a0/tools/agx-isa-m5) provided a useful starting point. SG +1 is zero for both shf100 and sbf100 here, and 02 for a half input shh100. Compiler version, register choices and variants can matter. No claim of a G17g versus G17S hardware change.

**Verified.** [Exchange one 10-byte MPP region](agx/scripts/matrix_subtile.py) with the compiler's alternate input formats. For 16×16×32 and 32³, test every possible 16³ contribution against the entire output. [26 locations](agx/raw/matrix/tile1/tiles.csv) identified uniquely on seed 31 predict all 78 further tests on seed 89 and reverse exchanges on 53 and 107. Each location changed one 16×16 output block for a single K range. With a C input the order of output blocks changed. Static offsets alone cannot establish order.

**Preliminary transfer.** [Scanner](agx/scripts/matrix_regions.py) checks windows at even offsets. It never steps past unknown code. Among 624 predicted regions of the 132 controls, a simple `2f/05/20` scan found only 60 and `cf/54,56` none. The tighter field combinations recover the expected counts including zero controls. FP32×FP32 in MPP has the SG-style count (64 in 32³), FP16×FP16 eight 10-byte windows in 32³. [Replay and background](agx/raw/matrix/regions1/inventory.csv) give the expected presence for 105 positive and 117 negative entries from 77 distinct bodies. The broad mask alone misclassifies h1 mxsource at +700 and returns 8,812 hits in 6,660 other archived bodies (2,867 distinct). The stricter rule returns none there. This is a bounded check, with overlapping inputs used to choose filters. Neither a disassembly accuracy estimate nor a dynamic instruction count follows from this. The [local counter enumeration](msc/raw/float-scan.log) reports timestamps. Accelerator occupancy remains unknown.

## Rounding matters

**Verified on generated data.** [16 finite dyadic seeds per program](agx/raw/matrix/round1/models.csv) compared to [15 reference models](agx/scripts/matrix_round.py) with and without C. SG half and SG float each match an ordered series of FMAs at their respective precision, 2,048/2,048 each. MPP half agrees with rounding a wide dot once in all 8,192 cases. MPP float differs from wide on 4,152/8,192 and from sequential FP32 FMA on 4,959. This small panel does not identify a general MPP reduction algorithm.

**Source.** [AMD's RDNA2 ISA, p.172](https://www.amd.com/content/dam/amd/en/documents/radeon-tech-docs/instruction-set-architectures/rdna2-shader-instruction-set-architecture.pdf#page=172) describes the packed fused half operation. [The three active tiled programs](replay/raw/matrix-hardware/compute.csv) each contain 32 v_pk_fma_f16. [WinMac](../crates/winmac-shader/src/emit/lower.rs#L8596) uses FP32 FMad then narrow16. The [source notes](../crates/winmac-shader/src/emit/lower/host16.rs) explain where the intermediate produces a different rounding. We can test both models without claiming to have executed the original GPU.

**Verified discriminant.** [Only one pair active, odd first](agx/scripts/matrix_pair.py), all other positions zero, at both ends of K. [Results](agx/raw/matrix/pair1/summary.csv). SG half matched the fused-half model on all 6,144 random and 128 midpoint values but differed from WinMac on 48 midpoints. On signed zeros, 24 of 128 changed sign. MPP half agreed with translated ties but changed 3,466 of 24,576 random results against both references. Ordinary dense reductions still lose the horizontal half addition and per-quartet accumulator rounding. A nonzero-filled pair cannot simply be concatenated with the next pair.

## Repeat

From `research/` run `bash agx/scripts/matrix_native.sh audit`. Use `run` for a new set on M5 Pro after the matrix and vector packs and the original AGX study are available. [Audit log](agx/raw/matrix/audit1.log). The audit checks hashes, recomputes oracles and rescans the saved file list. All retained .bin files, input bytes, private libraries and raw logs remain local. Apple Metal 32023.922.4, Metal 4, minimum target 26.2 for the synthetic ladder. The original replay shaders retain their own build flags.
