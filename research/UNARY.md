# Unary arithmetic across synthetic and retained pipelines

[Commands](REPRODUCE.md#unary-fields) · [Synthetic results](agx/raw/elementary/) · [Local maps and controls](agx/artifacts/elementary/sites/) · [Source](agx/scripts/elementary_view.py) · [Gather rounding study](EXP.md)

## Controlled fields

**Verified on M5 Pro.** The 186 control kernels exercise scalar, saved-input and vector forms with two positive dyadic datasets, 64 threads, guard words, CPU reference and strict archive lookup. The control set includes regular division, square root and precise forms. All 372 results passed a scaled error limit of 2 × 10⁻⁶. The offline G17g and G17S compiles of the exact embedded libraries agreed with the runtime archive main in every case. No G17g GPU ran these probes.

**Verified for two specific layouts.** The [predictor](agx/scripts/elementary_view.py) builds a 10-byte region from an operation and an input component in the saved and four-result vector layouts. Byte 6 selects A5 for exp2, A4 for log2, A3 for fast reciprocal square root and A1 for fast reciprocal. Component bit 0 affects byte 1. In the saved form byte 3 equals 0A or 1A for exp/log and 18 or 38 for reciprocal forms. Hex values, zero-based positions. This does not establish a universal register number or even that the entire window is one instruction. The bare scalar control folds component selection into the load.

| Synthetic check | Changed cases | Result |
|---|---:|---|
| Saved input, change source component | 48 | Each changes the expected output, leaves the input copy intact |
| Scalar operator substitution | 64 | Independent target body and output match |
| Vector masks and mixed permutations | 32 + 24 | Independent target body and output match |
| Original WinMac, two edited MSC libraries, direct AIR and two MSL paths | 54 + 6 unchanged | Exact controls and outputs on two dispatches each |

For the first 168 edits the entire predicted native body had to match the independently compiled donor. A new process then requested the original PSO with only the edited archive. The last six PSOs used the [synthetic GFX10 probe](EXP.md). They had different entry-point ABIs. Twenty additional offline direct and MSL controls verified the predicted full bodies before execution. The positive-input substitutions remain separate from the negative arguments in Gather. No modified game-derived unary operation was dispatched.

## Attribution in full shaders

**Verified compile-only.** The final Apple compiler maps the three exponential weight operations in the [Gather trace](EXP.md) to different selectors. Changing one AIR call to log2 changes only A5 to A4. The numbers below are bytes from the start of the archived main, in AIR order for 776d. In both schedules the third appears before the second.

| Path | AIR values | Selector positions |
|---|---|---|
| MSC | 7932, 7934, 7936 | 39470, 39566, 39494 |
| Direct | v15211, v15213, v15215 | 40732, 40808, 40750 |

**Verified.** All 148 exp/log calls from two Gather hashes through both paths gave single-byte differentials. Four rsqrt → log2 controls changed two fields each. A [binary grouping test](agx/scripts/elementary_codes.py) assigns a distinct number to each AIR call. Compile once per bit and twice more with independent hash masks, plus the all-call swap. Recover the indices from the changed bytes and require all checksums, selector direction, the all-call set and exact unmodified control. This recovers all 148 individual results.

**Verified negative and recovery.** In Resolve 9a6e the MSC offline control differed in 66 bytes. Runtime PSO archiving reproduced the original. Direct offline compilation matched. Changing alternating sites perturbed direct length by 58 bytes. Bisection implicated four calls in both paths. Swapping the two distant log calls together changes one selector. Swapping the two associated exp calls together changes one more. [Pair-constrained grouping](agx/scripts/elementary_pairs.py) maps 164 calls to 162 native selectors per path. All 28 masks pass. On direct the shared log/exp selectors are at 50726 and 50836. On MSC they are at 52302 and 52414.

**Source and preliminary interpretation.** In the generated direct AIR, blocks b542 and b1178 load through the same v11864.a2 pointer and apply similar masked arithmetic and the same quarter exponent. Both logical expressions are sensitive to the same native region. This is consistent with Apple sharing computation. These tests cannot identify the internal pass or measure dynamic issue counts. They give no reason to introduce an analogous WinMac optimization without a device benefit.
