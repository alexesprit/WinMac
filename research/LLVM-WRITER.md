# A working LLVM 23 AIR writer for the captured compute layouts

**Decision.** Keep this as an opt-in research backend. One isolated build now handles the graph exporter and the typed MSC cases. Its automatic synchronization pass costs real GPU time on already synchronized matrix graphs. Passing through the source synchronization recovers most of that loss. The older direct backend and the source-optimized MSC path remain competitive.

[Build](direct/scripts/writer_build.py) · [Synthetic GPU test](direct/scripts/writer_fixture.py) · [Source and ABI](ARCHITECTURE.md) · [Device comparison](direct/raw/llvmstudy/abi-native-131.csv) · [Audit](direct/scripts/writer_audit.sh) · [Raw files](direct/raw/llvmstudy/)

## Compiler boundary

**Source.** [imperatormk's experimental target](https://github.com/imperatormk/llvm-project/tree/d817b702abff09aebf2f4754dbdcc6984bde3780/llvm/lib/Target/AIR) was still at d817b702 in the [15 December check](direct/raw/llvmstudy/upstream.tsv). The target accepts LLVM IR, runs GPU legalization and emits a library. The WinMac [graph exporter](direct/src/module.rs) preserves its original decoder, control flow, resource planning, assigned types and folded edges. Its symbolic vocabulary still contains DirectX operations. The [matrix](direct/scripts/ssa.py), [lighting](direct/scripts/light_air.py) and [RT](direct/scripts/rt_air.py) selectors supply AIR operations, address spaces, thread IDs, metadata and the resource contract.

**Verified.** [Five new exports](direct/raw/llvmstudy/from-ssa.json) reached Metal via the [text-only driver](direct/scripts/writer_source.py) without a serialized DXIL stream, MSC, a library template or llvmlite. The driver blocks use of the old writer. It regenerates the graphs from local inputs, checks graph and layout equality, renders pre-cleanup text and passes that text to the new `llc`. The separate [legacy control](direct/scripts/writer_raw.py) uses the identical text with LLVM 14. Switching input filenames changed MTLB bytes even when only the module ID and source filename changed in Apple's IR view.

**Verified separately.** The larger screen starts from saved bitcode. The two sources are 131 MSC libraries and 131 libraries from the existing direct backend. The [final writer](direct/raw/llvmstudy/abi-build-131.csv) passed both LLVM and Apple readback and Apple verification on 262/262. All obtained strict archive hits on M5 Pro. [One combined binary](direct/raw/llvmstudy/unified.csv) reproduced those libraries, five raw exports, twelve synchronization controls and three matrix/lighting libraries byte for byte. The performance runs below cover the dispatchable subset.

| Archived result after re-emission | Resolve MSC | Resolve direct | Gather MSC | Gather direct |
|---|---:|---:|---:|---:|
| Strict loads | 124 | 124 | 7 | 7 |
| Identical main | 0 | 0 | 0 | 0 |
| Identical prefix before main | 73 | 0 | 3 | 0 |
| Median change in main bytes | −5 | 0 | +68 | −38 |
| Lower / higher private-frame field | 11 / 23 | 13 / 25 | 2 / 0 | 2 / 0 |

The [field controls](PRESSURE.md) support reading f14 as a private-frame size proxy. The f0 field was unchanged throughout. These are archived regions and metadata. Exact post-link bytes remain unknown. The main hashes also change with writer-level choices unrelated to performance.

## What broke and what fixed it

1. **Verified correction.** The earlier nested-heap failure was recursive type lookup in an assertions-off build. The [saved frames](direct/raw/llvmstudy/stack.txt) and [enumerator](https://github.com/imperatormk/llvm-project/blob/d817b702abff09aebf2f4754dbdcc6984bde3780/llvm/lib/Target/AIR/AIRWriter/ValueEnumerator.cpp) show why. An opaque constant pointer can name both the outer argument buffer and the inner heap. Treating its own type or its containing struct as its default pointee recurses. [The combined rule](direct/src/llvmstudy/unified.inc) recognizes the outer struct and selects the unique scalar leaf of the AS2 loads. The first fix broke again when a slot cast intervened. Both cases are now regression tests.
2. **Verified.** In MatMul the [unmodified writer](direct/raw/llvmstudy/mat-stock2.log) serialized an integer pointer in a texture call. [Recovering nominal types](direct/src/llvmstudy/texture.inc) alone revealed a [load mismatch](direct/raw/llvmstudy/mat-nominal2.log). Use a [typed key](direct/src/llvmstudy/slots.inc) for each pointer's slot during serialization. Keep typed pointer keys out of LLVM IR. Materialize [explicit address views](direct/src/llvmstudy/targets.inc) for inconsistent GEP bases and memory uses. Three i32 atomic operands still needed explicit casts in direct HairOnly. Both typed readers had rejected those byte GEP operands.
3. **Verified.** [Four guard failures](direct/raw/llvmstudy/formal-build-131.csv) came from 0ae6 and a732 in both routes. 2D and 3D dimensions can have the same opaque signature. [Separate declaration keys](direct/scripts/writer_proto.py) select matching type indices at the call and declaration. The 258 other outputs stayed byte-identical. A synthetic [host](direct/src/llvmstudy/query.m) varied width, height, depth and mip count, tested null queries, reversed declaration order, and used both pointer loads and nested address tables. [All 73,728 words](direct/raw/llvmstudy/query.csv) and 1,024 guards passed. Each layout produced a stable 242-byte main across orders. The two layouts produced different mains.
4. **Verified limitation.** [The two-level conversion test](direct/raw/llvmstudy/unified-heap-results.csv) passed 70 full-buffer checks of 1,048,576 words. The [first heap comparison](direct/raw/llvmstudy/heap-regions.csv) had an identical 84-byte main with 64-byte flat and 128-byte nested prefixes. Automatic reflection still describes the inner data as float. The runner writes 64-bit addresses by hand and declares resource use. A [mixed i32/i64 heap](direct/raw/llvmstudy/mixed-reject-unified2.log) is refused via an LLVM fatal error. Run the PoC out of process and fall back on failure. It supports a limited set of AIR resource classes and prevalidated binding contracts.

**Negative control.** The [system-values pass](https://github.com/imperatormk/llvm-project/blob/d817b702abff09aebf2f4754dbdcc6984bde3780/llvm/lib/Target/AIR/AIRSystemValues.cpp) adds fast math, denormal flushing and framebuffer-fetch options when absent. The local variant suppresses those implicit additions. On the whole MSC matrix case the two Apple readbacks otherwise agree and both give the same 81,168-byte main versus 78,554 originally. All [ten pairs with options](direct/raw/llvmstudy/mat-slots2-pairs.csv) and [ten without](direct/raw/llvmstudy/mat-preserve2-pairs.csv) agree including exceptional payloads. Six overall reports per run still fail, one from the half4 comparator at K1536 and five from the independent exceptional-data oracle. Suppressing defaults on older OS versions remains untested. The fork also changes arithmetic flags, function attributes and control flow. Passing this sample set cannot establish general equivalence.

## Where the time went

**Source.** The fork schedules [AIRTGBarrierInsert](https://github.com/imperatormk/llvm-project/blob/d817b702abff09aebf2f4754dbdcc6984bde3780/llvm/lib/Target/AIR/AIRTGBarrierInsert.cpp) in its [target machine](https://github.com/imperatormk/llvm-project/blob/d817b702abff09aebf2f4754dbdcc6984bde3780/llvm/lib/Target/AIR/AIRTargetMachine.cpp). It can insert before the first store in a block or add synchronization around branches. In this matrix export many small store blocks belong to one source phase. The adapter already emitted a fence and workgroup rendezvous at each end of the phase.

**Verified.** Comparing [LLVM 14 and 23 on identical text](direct/raw/llvmstudy/fresh-native.csv) found 16 extra AIR group barriers in MatMul and 55 in HairOnly. These were the only changes to call counts by name. [Matched builds](direct/scripts/writer_barriers.py) retain the entire rest of the fork and omit just the extra pass. MatMul has 16 fewer group calls and no other opcode-count change. HairOnly also loses 90 branches. [Controlled native windows](agx/scripts/sync_view.py) move from [16 to zero with two rendezvous retained](direct/raw/llvmstudy/explicit-source-mat-native.csv) and [516 to 463](direct/raw/llvmstudy/explicit-source-hair-native.csv) respectively. A window count is not a full disassembly.

**Preliminary.** MatMul 64 × 1536 × 128, median GPU µs. Rows use separate rotating runs of [PR58](https://github.com/sahib453/WinMac/pull/58) with the original heap ABI. Compare within rows.

| Change | First order | Reverse order |
|---|---:|---:|
| Same raw text, [LLVM 14 → 23](direct/raw/llvmstudy/fresh-mat-0-pairs.csv) | 143.75 → 157.75 | [144.31 → 160.10](direct/raw/llvmstudy/fresh-mat-1-pairs.csv) |
| LLVM 23, [inference → explicit](direct/raw/llvmstudy/explicit-source-mat-0-pairs.csv) | 156.13 → 140.21 | [157.63 → 141.21](direct/raw/llvmstudy/explicit-source-mat-1-pairs.csv) |

The extra pass explains a repeatable loss. The control recovers 10.2–10.4% against the modified fork with inference. [Full HairOnly](direct/raw/llvmstudy/explicit-source-hair-0-pairs.csv) moves 621.60 → 617.63 and [615.65 → 617.15](direct/raw/llvmstudy/explicit-source-hair-1-pairs.csv). Both comparisons together gave 68 equal output pairs across ordinary, exceptional and lighting inputs. The [extra comparison arms](direct/scripts/writer_pr.py) retain their own pass/fail status. This result alone supplies no evidence to remove a single synchronization operation from the normal WinMac path.

### Positive request from a synchronized frontend

**Verified.** The [adapter](direct/scripts/writer_sync.py) records the ordered source barrier modes, checks the emitted fence, rendezvous and group sequence, then annotates the kernel. The [private pass](direct/src/llvmstudy/sync.inc) removes the annotation and compares it to the calls it actually sees. All three complete inputs retain the original sequence. Six malformed controls compile identically to the corresponding unannotated inputs. The first implementation declined valid texture fences. The final one leaves that operation intact. Only a frontend with an independent synchronization guarantee should issue this request. Sequence agreement cannot prove convergence or absence of races.

**Preliminary.** The [existing shape runner](replay/scripts/shape_bench.py) rotates six variants through 68 retained shapes. Nine timed trials each, 24 dispatches per sample. Sums of per-shape medians weighted by the 2,592 entries in the original frequency table are in **ms over that schedule**. They are not frame times.

| Order | Original MSC | Source passes → MSC | Same passes → old direct | LLVM 23 inference | LLVM 23 opt-in | Metal reference |
|---|---:|---:|---:|---:|---:|---:|
| [Forward](direct/raw/llvmstudy/sync/full/weighted.csv) | 429.99 | 35.92 | 36.32 | 37.13 | **33.95** | 25.62 |
| [Reverse](direct/raw/llvmstudy/sync/reverse/weighted.csv) | 409.55 | 30.70 | 30.65 | 32.49 | **30.36** | 23.24 |

**Verified.** The [diagnostics](direct/raw/llvmstudy/sync/pilot/checked.json) check 108 arrays including exceptional values and three chained dispatches. All agree with the stock GPU. Some CPU NaN bits differ. [Forward](direct/raw/llvmstudy/sync/full/checked.json) and [reverse](direct/raw/llvmstudy/sync/reverse/checked.json) check a further 816 arrays against the CPU and GPU with no guard errors. The tagged and ablated h0 native mains are identical. The opt-in recovers 8.58% and 6.55% in the weighted totals. Only 29 shapes win both times. Sensitivity to run order and the small margin against source-optimized MSC argue for keeping the backend experimental.

## Lighting and RT boundaries

**Verified.** The [PR68](https://github.com/sahib453/WinMac/pull/68) and [PR71](https://github.com/sahib453/WinMac/pull/71) bindings keep the descriptor table at buffer 0, samplers at 1 and top-level arguments at 2. MSC uses all three. Direct lighting reads samplers through the table address in the root. The writer preserved the outputs of the [MSC](direct/raw/llvmstudy/hair-targets2-pairs.csv) and [direct](direct/raw/llvmstudy/hair-direct-formal2-pairs.csv) lighting cases including the second mask word and two-light tests. The [RT runner](direct/scripts/writer_rt.py) keeps each input's slot metadata and threadgroup size, uses the established synthetic resource bindings and reads the full surfaces.

**Verified.** With freshly generated text, 132 complete library runs across two Resolve programs, eleven input cases and three schedules per input passed the CPU and unchanged-location checks on 290, 292 and 294. Each of four Gather profiles in both orders compared ten planes for each of four libraries, 320 plane checks against the previous MSC GPU reference. The existing Gather CPU differences remain, including [profile 3](direct/raw/llvmstudy/from-ssa/writer-3-0/results.csv). No claim of exact Gather CPU arithmetic. None of this validates other inputs, game scenes or graphics stages.

**Preliminary.** On [Resolve once](direct/raw/llvmstudy/from-ssa/resolve-once.csv) the fresh path beats MSC by 4.6–4.7% but stays within 0.4% of the same text through the older writer. [Gather](direct/raw/llvmstudy/from-ssa/gather-5.csv) changes sign with order. Changing writers cannot account for the larger source-level gains. A useful next test is to preserve operation attributes and the source convergence contract across LLVM versions, then repeat the same matched comparisons.


## Reproduce

Use Bash from the research subdirectory. GNU or Homebrew LLVM supplies `llvm-dis` at `/opt/homebrew/opt/llvm/bin`. Use the installed Metal toolchain's `metal-opt`. The stock LLVM release build used SDK 27.2. When 27.3 became active the old precompiled header was incompatible. [The build adapter](direct/scripts/writer_build.py) reads ninja's commands, selects the active SDK, drops that PCH and compiles modified translation units outside the original tree. It links them ahead of the unmodified static libraries. [Host versions](direct/raw/llvmstudy/host.log) and per-variant `.build` logs record the tools. No changes to Xcode, the stock fork or the runtime are needed.

### Synthetic test from sources

```bash
export PATH="$(dirname "$(xcrun -f metal-opt)"):$PATH"
j=direct/scripts
p=direct/artifacts/llvmstudy
r=direct/raw/llvmstudy
# Only on a fresh machine, prepare the pinned fork and local build tools.
test -x direct/artifacts/build/bin/llc || bash "$j/build.sh"
python3 "$j/writer_build.py" unified
python3 "$j/writer_fixture.py" build
(cd "$p/query" && ./query {flat0,flat1,nested0,nested1}.metallib) > "$r/query.csv" 2> "$r/query.log"
agx/scripts/extract "$p"/query/*.archive > "$r/query-archives.log"
python3 "$j/writer_fixture.py" audit
```

`python3 direct/scripts/writer_fixture.py reject` deliberately starts an unsupported compile and checks that child process's nonzero exit and the exact reason. No GPU work is required for the negative control. Use the diagnostic before considering any support for heterogeneous fields.

### Existing machine

```bash
bash direct/scripts/writer_audit.sh
```

This rechecks the saved files offline, including all archived-body hashes, manifests, timing schedules and outputs in the principal comparisons. It rewrites derived summaries only. The [completed log](direct/raw/llvmstudy/all-checks.log) ends with `completed retained LLVM writer checks`. The inputs and experimental binaries are local and ignored. A clean checkout has no game-derived content.

### Rebuild the screens on a prepared machine

Use the [graph exporters and replay setup](REPRODUCE.md) first. The commands below describe fresh output directories. The runners resume or audit completed jobs. Keep the original evidence tree when changing an input, runner or compiler. A changed binary can invalidate saved compiler hashes.

```bash
# All 131 input pairs. Device capture can reuse only byte-identical outputs.
python3 "$j/writer_suite.py" build run 131 unified
python3 "$j/writer_suite.py" native run 131 unified
python3 "$j/writer_rt.py" run unified gather
python3 "$j/writer_rt.py" run unified resolve

# Five WinMac graphs. The abi binary is the pre-opt-in positive control.
python3 "$j/writer_build.py" abi
python3 "$j/writer_source.py" run
air/scripts/py "$j/writer_raw.py" run
python3 "$j/writer_device.py" run fresh
python3 "$j/writer_pr.py" run mat hair
for group in gather resolve sibling; do
    python3 "$j/writer_rt.py" run from-ssa "$group"
done

# No extra synchronization, controlled ablation on two known sources only.
python3 "$j/writer_build.py" explicit
for name in mat hair; do
    python3 "$j/writer_case.py" "source-$name" explicit "$p/from-ssa/$name.ll"
done
python3 "$j/writer_barriers.py" run mat hair

# Annotated frontend, fallback controls and the independent shape schedule.
python3 "$j/writer_build.py" sync
python3 "$j/writer_sync.py" run
python3 "$j/writer_shapes.py" run pilot full reverse
```

The stored run took the incremental route. `formal` captured 258 outputs, `abi` supplied the four repaired ones, `writer_device.py run join` checked identities before reuse, then `writer_final.py run` rebuilt every member with `unified`. [Stage driver](direct/scripts/writer_case.py) takes a label, compiler variant, input and optional optimization level. The [chronology](PROGRESS.md) preserves the negative controls. To compare with stock on the matrix input run `python3 direct/scripts/writer_case.py mat stock replay/artifacts/current.metallib`. Inspect the log for each reader independently. A zero CLI return code on this diagnostic means the test recorded its result.

**Related upstream work.** The [updated head snapshot](replay/raw/pr-refresh-1603.tsv) and [second page](replay/raw/pr-refresh-1603-2.tsv) retain the same replay heads. The [patches](replay/raw/pr-files-1603.json) concern [prewarm cache persistence](https://github.com/sahib453/WinMac/pull/183), [indirect encoder reuse](https://github.com/sahib453/WinMac/pull/189), [ambient reductions](https://github.com/sahib453/WinMac/pull/194), [occlusion unrolling](https://github.com/sahib453/WinMac/pull/195) and [SDK-aware bridge rebuilding](https://github.com/sahib453/WinMac/pull/196). None changes the above ABI experiment.
