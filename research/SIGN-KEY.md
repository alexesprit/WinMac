# Specializing guarded view decisions in WinMac

[Motivation and AIR study](VIEW-FORMAT.md) · [Rust matcher](msc/src/study_views.rs) · [Snapshot and admission](msc/src/view_key.rs) · [Local output](msc/raw/view/) · [Libraries](msc/artifacts/view/)

## What the private pass proves

**Source and verified execution.** The [isolated build](msc/scripts/sign_build.py) installs the pass after the optional [lookup prefix pass](PREFIX.md), before either live SSA export or rooted DXIL serialization. It examines complete WinMac compute programs. No shader hash, fixture slot list or captured block identifier appears in the matcher. Ordinary builds, host dispatch and shared replay code are unchanged.

The matcher follows a nonzero test on bit 31 to component zero of the aligned one-word `rawBufferLoad.f32` through `t255` in root space 1. It checks the raw annotation and binding, the four-byte word offset, the clamp at the end of the view heap, a five-bit logical right shift and an optional constant byte displacement. The root must be an in-range user-data CBV word. It reconstructs that same origin independently through the annotated heap handles of both typed operations. Their kinds, coordinates and write masks must agree. Only the selected conditional edge changes. WinMac's existing [block plan](../crates/winmac-shader/src/emit/bitcode.rs) determines reachability, layout and phi inputs for both writers.

**Verified negative and recovery.** The first inspection found 42 of 43 pilot choices. The second store joined two identical computations after the shift. Accept one join only if every incoming calculation independently resolves to the same root word and byte displacement. The matcher still rejects nested joins, cycles and unrecognized expressions. [Before](msc/raw/view/8c9910d177e922b6-off-inspect.log) · [After](msc/raw/view/8c9910d177e922b6-off-join.log). The initial source and binary are in [local history](msc/artifacts/view/history/).

## Key contract

**Verified offline.** The candidate key is one Boolean per distinct root-word and displacement pair within an existing shader, ABI, compiler version and option set. Only the integer-format bit is specialized. Signedness, gap and stride calculations retain their runtime values. The prototype consumes separate build and use snapshots and rewrites no edges when a required value is unknown, changed, overflowing or in the saturated tail. The snapshots are trusted statements of stable, valid bindings, produced for the admitted synthetic host commands. A text header alone cannot prove their truth.

On 8c99, 11 rejected inputs reproduce both original compiler outputs. Changing irrelevant bits, an unused slot or rebasing without changing observed signs reproduces the specialized outputs. An all-float control reverses the removed overloads. Those perturbed records never reach Metal. [Records](msc/raw/view/8c9910d177e922b6-guards.csv) · [Generator](msc/scripts/sign_matrix.py).

[The same Rust key code](msc/src/view_key_test.rs) covered all 8,192 sign assignments for each of 20 tested programs. All 163,840 CPU cases admitted their own key and admitted the original key exactly when signs agreed. The check also covers 8,320 single-bit toggles, 260 missing words and 40 missing roots. [Results](msc/raw/view/key-test.csv). This is logic coverage. The study did not generate a separate pipeline for every assignment.

## Reach

**Verified.** Across [131 retained graphs](msc/raw/view/reach.csv), inspection reproduced each unmodified graph and rooted DXIL. Resolve has 3,326 matched reads out of 3,689 float-load occurrences and 493 matched writes out of 493 float stores. Every one of its 124 programs has 9–14 distinct origin expressions. All seven Gather programs have one or two expressions, covering 13 reads in total. [Per-site records](msc/raw/view/keys.csv). These are static counts. The host proof and GPU transfer initially cover 20 Resolve programs only.

[The 160-variant check](msc/scripts/sign_matrix.py) crosses those 20 programs with unmodified or prefixed WinMac, then inspection, reads, writes or both. Every root signature and binding layout is unchanged. Each prefix state has 856 decisions matching the independently recovered AIR operation, root and displacement counts. The two [compiler routes](msc/scripts/sign_routes.py) use the existing PR58 converter adapter and the retained direct RT backend. All 80 combined libraries preserve the expected typed access counts from SSA through their own pipeline and pass strict archive reload. Switching the stage of selection changes every archived main and every prefix section. The program prefix optimization and the native prefix section are separate concepts.

## Runtime boundary

**Source.** [Native descriptor publication](../crates/winmac-gpu/src/descriptor/metal.rs#L1270) forms the stride and format word and updates it on both normal and cached paths. [View classification](../crates/winmac-gpu/src/descriptor/host.rs#L2073) distinguishes integer formats, raw and structured views. [The Metal binding path](../crates/winmac-gpu/src/list/metal.rs#L929) supplies the view heap's native table. [User-data generation](../crates/winmac-gpu/src/list/metal.rs#L1160) can recompute offsets from current table handles. [Direct dispatch](../crates/winmac-gpu/src/list/metal.rs#L2275) obtains a pipeline before constructing arguments, applying pending heap uses and recording byte fixups. An early CPU stride lookup alone cannot justify the key.

**Unverified.** A production selector needs agreement with the final native table and argument bytes, including fixups and lifetime through execution. It would also need evidence of reuse sufficient to amortize compilation and pipeline storage. Retain the reference path on uncertainty. The prototype neither changes the runtime nor asserts that the observed 13-view configuration is common.

## Controlled failures and native code

**Verified.** A separate [test compiler](msc/scripts/sign_tests.py) changes one field in memory, asks the matcher to reject the affected site and restores it before emission. [Twenty-five checks per site](msc/src/view_shape_tests.inc) cover the edge direction, predicate, mask, component, table, binding, index, coordinate, annotation and uniformity. Each of 20 joins also rejects a recursive incoming value and an independently valid but different descriptor origin. The resulting 21,440 rejections span 856 sites. [Every restored program matches its original DXIL and SSA](msc/raw/view/mutants-panel.csv).

[Section comparisons](msc/raw/view/component-deltas.csv) across 20 programs and two prefix settings found a consistent 36-byte reduction for early MSC selection versus the AIR intervention. Direct main lengths matched, but between nine and 81 byte positions differed. The direct native prefix sections differ at thousands of byte positions. These comparisons describe archived bytes, without assuming instruction boundaries or runtime patch results.

**Verified cleanup control.** [Three programs](msc/scripts/sign_cleanup.py) include the pilot, the next independent program and the first direct metadata mismatch, with both lookup configurations. Running the post-edit cleanup on the compiler-specialized baseline removed 49 conditional branches on MSC in the pilot. In all six MSC cases the [resulting main](msc/raw/view/second-native.csv) exactly matches the corresponding post-processed main and the preamble exactly matches the earlier WinMac intervention. An extra cleanup on all six direct cases preserves all four early components, including relocation records. Matching a main does not establish identical specialization elsewhere.

## Standalone GPU comparison

**Verified.** The [four-arm replay](msc/scripts/sign_device.py) rechecks each source snapshot, proof, ABI, native identity and matched CPU reference. Within each backend compare unchanged stock, format only, lookup prefix only and both compiler edits. Use one group for admission and 256 in both orders on `lit-uneven` and `late-uneven`. Each timed observation covers eight independent outputs. Drop trial zero, use the median of 11 paired changes, then the median across the 80 ordered comparisons. All 2,880 saved planes in these 960 arm checks agree with the CPU.

**Preliminary.** The first two columns below are separate comparisons against each corresponding control. The last two use unmodified stock as the denominator. Negative means faster.

| Backend | Format only | Format after prefix | Both overall | Both on two active sites |
|---|---:|---:|---:|---:|
| MSC | −1.85% | −1.61% | −5.15% | −10.11% |
| Direct | −2.39% | −2.04% | −6.59% | −11.23% |

[All ordered comparisons](msc/raw/view/summary-factor-panel-lit-uneven-late-uneven.csv). The format edit alone wins both orders on 23/40 cases via MSC and 26/40 direct. With prefix already applied those counts are 26 and 27. The series has large outliers, including a +14.47% MSC order after prefix. Among ten cases with two exercised lookup sites, both changes together beat the original in 19/20 MSC orders and 20/20 direct. The aggregate weights each case equally. The timing does not measure variant creation, CPU key selection, live frequency or end-to-end frames.

## Where to specialize

**Verified.** The [second series](msc/raw/view/summary-location-panel-lit-uneven.csv) placed the early and late edits into the same timing experiment at both prefix settings on `lit-uneven`. All 1,440 planes from 480 arm checks match the reference.

**Preliminary.** For early WinMac vs late AIR, the median changes over 40 orders were −0.17% MSC and +0.21% direct with stock lookup, −0.09% MSC and −0.09% direct with prefixed lookup. Early selection wins both orders in just 6, 3, 7 and 7 of 20 cases respectively. The altered [native components](msc/raw/view/component-deltas.csv) do not predict a repeatable placement advantage. Prefer the early analysis for access to WinMac binding semantics if the runtime contract can be met.

## Reproduce

Run from `research/`. Reuse the local [prefix compiler](PREFIX.md), [20-program panel](PREFIX-PANEL.md) and [AIR format and combination records](VIEW-FORMAT.md#reproduce). Use `bash msc/scripts/sign_audit.sh audit` to check saved evidence, including the [negative tests](msc/scripts/sign_tests.py), [library checks](msc/scripts/sign_routes.py) and [both timing series](msc/scripts/sign_device.py). See the [run log](msc/raw/view/audit.log). The `run` mode on a fresh private output directory builds both isolated compilers, then converts, archives and submits device work. It needs native Metal access and the earlier local inputs. Retain the initial inputs and private compiler provenance. Do not dispatch fabricated negative snapshots.
