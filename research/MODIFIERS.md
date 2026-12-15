# Signed unary operands and the limits of static counting

[Commands](REPRODUCE.md#selector-transfer-and-signed-operands) · [Earlier coverage](UNARY.md) · [Frozen detector](agx/scripts/exp_window.py) · [Evidence audit](agx/scripts/exp_verify.sh) · [Synthetic field predictions](agx/scripts/sign_bits.py)

**Verified on this M5 Pro.** A negated argument can survive translation as a single bit in an archived native unary operation. A separate absolute-value field composes with negation on the tested exponential forms. A different operation can place the corresponding bits elsewhere. A log or exp call can also reach several locations in native code, including when the AIR block cannot reach itself. All game-derived tests here stop at compilation or strict PSO creation. Only synthetic, donor-checked archives are modified and executed.

## Static selector transfer

[The original study](UNARY.md) missed 914 selector changes. We left that test and detector intact and used all 262 prior library comparisons as training for a second detector. Its ten-byte windows match each observed position by a subset of allowed byte classes. Freeze SHA-256 `d29679a36a2891596a896c3304264bd6d9a97ef58f7e9855a3b02af693f9e689`. Matching always requires an even selector location and the indicated local context. Recognition of these bytes alone does not prove instruction boundaries.

**Verified.** The [separate corpus](agx/raw/elementary2/candidates.csv) selects one retained library per hash, excluding all 131 previously used hashes. Some shaders have closely related variants, so these are not independent random samples. The [score](agx/raw/elementary2/results.json) compares original main offsets against an interchange of all targeted AIR exp and log operations, requiring an exact control and only aligned A4 ↔ A5 changes with equal lengths.

| Evidence | Prior detector | Revised detector |
|---|---:|---:|
| Training positions | 23,300 / 24,214 | 24,214 / 24,214 |
| New hashes with clean swaps | 1,589 / 1,691 | 1,681 / 1,691 |
| Extra predictions on those swaps | 0 | 0 |
| Matches in 83 modules with no targeted AIR calls | 0 | 0 |

- [31 controls](agx/raw/elementary2/offline.csv) agreed offline. [Runtime archive creation](agx/raw/elementary2/runtime.csv) recovered all ten other controls. Eight more were scorable. In 4a55 and 6a19 the edited program changed length by −1,402 and +1,258 bytes. A separate change to just the final three exp calls gave exactly three flips in each. A constant `log2(0)` at ordinal 29 was sensitive by itself. Excluding it still shifted the body. We kept both full programs outside the score.
- The new detector matched 301 of 311 observations with windows absent from training. It found all 584 log positions and 1,097 of 1,107 exp positions. All [ten misses](agx/raw/elementary2/miss.csv) had signed operands. [Ten single-site controls](agx/raw/elementary2/fneg.csv) bypass the immediate AIR `fneg` without changing the operation. In each case a single byte two positions after the A5 selector lost bit `0x40`. These results explain misses and have no effect on the frozen score.

## Signed fields on hardware

**Verified within the prior saved-input and vector layouts.** Offsets below are relative to the operator selector byte. The [test generator](agx/scripts/sign_controls.py) chooses nonzero signed dyadic inputs. Logarithm and reciprocal square root receive positive values after modifiers. Each of 272 source cases executes two datasets with 64 threads and output guards. Worst scaled error was 1.12 × 10⁻⁷ or less and the maximum observed distance from the rounded host result was two binary32 ULPs.

| Selector | Operation | Input negation | Absolute value |
|---|---|---|---|
| A5 | exp2 | +2 xor 40 | +3 xor 80 |
| A4 | log2 | +2 xor 40 | +3 xor 80 |
| A3 | reciprocal square root | −1 xor 08 | +3 xor 40 |
| A1 | fast reciprocal | size-changing | +3 xor 80 |

**Verified.** Modifier masks are hexadecimal. For A5 both bits set give the negative absolute value on mixed-sign data. Output position, source component and simultaneous independent channels vary. In 28 pilot controls the negative reciprocal input instead grew the main by ten bytes for one scalar or forty for four. The held-out predictions excluded all such negatives in advance. [Other components](agx/raw/modifier/other-edits.csv) and [channel permutations](agx/raw/modifier/mix-edits.csv) matched all 194 supported whole-body predictions including unchanged controls. Across all sets, 186 changed bodies were substituted and tested via 372 fresh strict archive lookups, each identical to an independent donor output. There were 32 unchanged and 54 excluded cases. No universal bit numbering for arbitrary arithmetic follows.

## Count differences with and without loops

**Verified compile-only.** Inspect [the CFG summary](agx/raw/elementary2/cfg.csv) and per-program `individual.csv` files in [the experiment folder](agx/artifacts/elementary2/). The graph reader validates predecessors against AIR labels, computes dominators and natural loop membership, and separately checks whether the block can reach itself. Each reported native relationship uses edits isolated from unrelated selectors and bytes.

- In 1c4b the first six calls flip one selector each. Log value 6941 in acyclic block 6834 flips four at 33890, 35578, 37828 and 39668. [Forcing paths](agx/raw/elementary2/fanin.csv) at an earlier four-predecessor join gave one copy when selecting each of three paths and two on the last. Three incoming edges could still yield four copies. The condition edits are deliberate semantic changes.
- In ff6f, eleven calls cover nineteen selectors. Exp value 9049 reaches six from a block in two loops. Value 9196 reaches four from an acyclic block. In 17af and 5567 one log site in a loop reaches two locations each.
- In fd46, seven calls yield five positions. Four individual edits change length. [Testing all six pairs](agx/artifacts/elementary2/fd46520032208bed/paired.csv) shows the two pairs with identical operands each change just one selector. Every other pairing changes length by −210 bytes.

**Interpretation.** These experiments support both computation sharing and code replication by Apple’s final compiler. They do not identify the internal passes. No dynamic instruction count or benefit from manual deduplication has been demonstrated. For profiling, distinguish a shared native location from multiple locations on exclusive paths.

## End-to-end attribution from Wave64 source

**Verified on five held-out programs.** To test whether the signed form was introduced in translation we used [WinMac’s decoder](msc/src/sign_pcs.rs) on the original containers. All ten missed positions have a corresponding VOP3 `v_exp_f32` using input negation. Six plain VOP1 instructions provide unchanged controls. In a private copy [the experiment](msc/src/sign_tags.rs) toggles just those VOP3 input fields after container patch handling and before range analysis. Each instruction is decoded again. The source buffers on disk are unchanged.

| Program prefix | Source offsets in bytes | Corresponding archived A5 offsets |
|---|---|---|
| 0452 | 3380, 3488 | 13442, 13746 |
| 73ac | 3384, 3476 | 11798, 11914 |
| 87bf | 3512, 3620 | 13202, 13506 |
| 9f01 | 3276, 3384 | 12762, 13066 |
| cbf9 | 4656, 4752 | 14318, 14424 |

The [16 masks per program](msc/raw/signs/emit.csv) toggle sign 0 and 1 in the low two bits, then set abs 0 and 1 in the high two. All five original DXIL, library and AIR controls matched earlier digests. [Walking all 256 call chains](msc/raw/signs/intermediate.csv) shows that WinMac emits DXIL unary 6 then subtracts from negative zero when both fields are present. MSC produces `air.fast_fabs.f32` then `fneg` before `air.fast_exp2.f32`. Each combination occurs 40 times, with 96 additional plain controls.

The [prediction](msc/scripts/sign_score.py) starts from each previous main with the previous per-call location. It applies XOR `0x40` at selector +2 when negation is removed and `0x80` at +3 for absolute value. The resulting **entire main** agrees 80/80 times on [G17g](msc/raw/signs/g17g.csv), 80/80 on [G17S](msc/raw/signs/g17s.csv) and 80/80 on [M5 Pro runtime archive creation](msc/raw/signs/runtime.csv), 160 byte changes per route. Clearing just one negation also reproduces all ten earlier AIR-only edits. The two extra IR operations can thus cost zero extra code bytes on these inputs. Dynamic cost is unknown. These are compile-only semantic perturbations, outside the original blind score. [Reproduce](REPRODUCE.md#source-modifier-transfer).
