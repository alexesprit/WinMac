# When first-lane reads invalidate local traversal

[Commands](REPRODUCE.md#nested-first-lane-reads) · [Guard](rt/scripts/nested_guard.py) · [Trace checks](rt/scripts/nested_admit.py) · [Compiler](rt/scripts/nested_emit.py) · [Outcomes](rt/raw/nested/timings.csv)

**Verified.** On seven intact Resolve programs, changing only the mask traversal can return another lane’s record. The [original selector](SSA-MASK.md) correctly declined these loops. A new conditional prototype changes the traversal and the internal broadcasts as one unit. It preserves every tested output and saves GPU time when lanes use different records. There is no runtime integration.

## A failure hidden by zero attenuation

**Verified on 9a6e.** The [22-program panel](RESOLVE-PANEL.md) found seven earlier paths where the original guard refused the bit loop. In 9a6e, b488 selects the least significant remaining bit of a wave union. Only owners enter the body. Three first-lane reads at b516 see values computed from the same 512-byte record for every current participant. Local traversal changes the relationship between the record number and iteration. Now lanes at the same instruction can be processing different lights.

- [Trace](rt/raw/nested/lit-shift-1-naive/cpu.log) at the first nested call, v33783. Lane 0 processes bit 8, reading 0.25. Lane 1 processes bit 11, with 0.34375 at record byte 1536. Broadcasting the earlier lane’s value overwrites the latter. The model observed 84 unequal selections at each of two sites for 32 lanes, even with a final output that hid the error on the unlit control.
- [Input generator](rt/scripts/nested_cpu.py) sets three pairs of packed halves at bytes 12, 28 and 40 of each tested slot 73 record. This makes the wrong values observable. [Manual edits](rt/scripts/nested_air.py) compare four policies for each backend on eight inputs. Stock, inner-only, and both edits together agree exactly. The incorrect traversal alone changes 12, 20, 4 and 4 words per group on the four lit fixtures. At 8,192 lanes the corresponding counts are 3,072, 5,120, 1,024 and 1,024. Both GPU paths match all four predicted differences. No other changed outputs. The host also models the later width and mip retry masks separately. On lit-shift, lanes reach those loops in two disjoint sets.
- **Preliminary.** [Manual results](rt/raw/nested/deltas.csv) show no dependable benefit for removing only the nested reads. On lit-plus the paired change took MSC from 166.83 / 166.78 to 150.02 / 150.65 µs. Direct AIR took 168.31 / 169.28 to 151.65 / 151.76 µs.

## Conditional extension at live WinMac SSA

**Source and verified structure.** Apply the earlier certificate for all entry, state, bypass, escape, termination, fixed read and control requirements. Defer only first-lane i32 calls in the ownership body. Verify a single-entry, finite prefix to the bit traversal from the word header and a unique latch with two uniform counters. Both start at zero and advance by one. The real bound is eight and the independent watchdog is 16,384. Accept reversed branches only with complementary comparisons. Require no path from the word exit back to the prefix. Check every deferred operand recursively. Its leaves must resolve to the original broadcast bit index, the uniform word counter, defined literals and raw reads from one entry-fixed read-only descriptor. Check the index arithmetic as well. Reject other phis, dependencies on lanes, chained broadcasts, unknown operations and escaping loop state.

**Conditional reasoning.** If the participants enter together and operations on identical bits give identical results, the selected record and its derived operands agree for all owners at each original nested call. Each owner could therefore have used its own value at that point. Changing the traversal afterwards preserves that lane’s ascending order. The private [emitter hook](rt/src/nested_edit.inc) consumes all identities together. There is no supported mode that performs just the unsafe change. The original program remains the reference.

**Verified.** [457 live use sites](rt/raw/nested/guard.csv) give 85 previously recognized loops and 19 additional conditional loops. Eight contain two extra broadcasts and eleven contain three. Nine inputs initially needed wider preheader or latch handling. Seven met the operand proof, two relied on another broadcast. [237 mutations](rt/raw/nested/negative.csv) of five layouts were refused. [Compiler results](rt/raw/nested/emit.csv) show identical SSA and DXIL on 112 unaffected programs. All layouts and root signatures survive unchanged. [57 stage comparisons](rt/raw/nested/calls.csv) lose exactly two OR reductions and three or four first-lane calls each in DXIL, MSC AIR and direct AIR. All 38 archived mains change. Both 9a6e mains match the corresponding manual edits byte for byte, including a direct main that grows by 628 bytes.

## Seven-program results

**Verified on the selected inputs.** The [panel](rt/scripts/nested_panel.py) reuses existing handle and sampler checks. Three varied or shared inputs per program cover the same counterexample on the host, including a program with two depth comparison samplers. Four actual compiler libraries per panel include MSC and direct, before and after. Strict archive lookup, predicted words, untouched sentinels and the guard agree across 84 one-group and 168 timed comparisons. The manual wrong control runs on GPU only for 9a6e. The [recheck](rt/scripts/nested_verify.sh) also inspects the manual series.

**Preliminary.** Each panel uses 256 groups of 32 lanes, three warmups, twelve rotating intervals per build and eight independently backed dispatches per interval. Values are medians across programs of time per dispatch, in µs. Percentage changes are medians of paired per-program reductions. The two entries are forward and reversed starting orders.

| Fixture | Route | Baseline | Paired edit | Reduction |
|---|---|---:|---:|---:|
| lit-shift | MSC | 177.02 / 177.14 | 158.99 / 158.19 | 10.87 / 10.98% |
| lit-shift | Direct | 179.04 / 178.67 | 159.83 / 159.50 | 10.94 / 10.91% |
| lit-plus | MSC | 166.03 / 165.70 | 148.99 / 149.25 | 10.31 / 10.12% |
| lit-plus | Direct | 168.05 / 169.16 | 151.23 / 151.82 | 10.01 / 10.30% |
| shared | MSC | 150.57 / 150.27 | 152.03 / 151.29 | −0.83 / −0.40% |
| shared | Direct | 153.18 / 153.82 | 153.34 / 153.30 | −0.12 / 0.46% |

**Limitations.** Input buffers must be valid, stable and disjoint from writes. Floating-point uniformity assumes defined, repeatable results, including treatment of exceptional operands. The structural screen cannot guarantee this, entry convergence or later reconvergence for arbitrary pipelines. The initial panel starts in the first mask word with at most 24 records. [Multiword tests](WORDS.md) cover the last legal record and partial participants. All seven dispatched forms have three nested reads. The two-read form has compile evidence only here. The measured mask distributions are synthetic. No timing claim follows for the other programs or scenes.
