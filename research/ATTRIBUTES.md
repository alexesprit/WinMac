# Why the LLVM AIR writer changes the native code

**Decision.** Keep the existing optimization path. LLVM loop strength reduction delivered a small, consistent gain on two Resolve programs and a repeatable loss on HairOnly. Test transfer before changing a compiler default. Basic-block names and pointer representations can change a native hash even when a normalized function is identical.

[Earlier writer](LLVM-WRITER.md) · [Paired effects](direct/raw/attributes/effects.csv) · [Hash identities](direct/raw/attributes/identities.csv) · [Reproduction](#reproduce)

## Holding the front end fixed

**Verified.** The [typed census](direct/raw/attributes/pair.csv) uses five direct programs from the prior WinMac SSA experiments plus three MSC programs. The direct programs are the optimized matrix graph, baseline HairOnly, Resolve 9a6e and 2302, and Gather 776d. The last three also have MSC versions. The direct MatMul and HairOnly use explicit synchronization throughout. Each pair has the same call counts by symbol. All 16 unchanged read/print/repack controls reproduce the corresponding archived main exactly.

**Source.** The experimental [target pipeline](https://github.com/imperatormk/llvm-project/blob/d817b702abff09aebf2f4754dbdcc6984bde3780/llvm/lib/Target/AIR/AIRTargetMachine.cpp) schedules the common LLVM IR passes, then target-specific changes. [AIRPrepare](https://github.com/imperatormk/llvm-project/blob/d817b702abff09aebf2f4754dbdcc6984bde3780/llvm/lib/Target/AIR/AIRPrepare.cpp) separately folds integer values via sparse conditional constant propagation (SCCP). [FunctionWriter](https://github.com/imperatormk/llvm-project/blob/d817b702abff09aebf2f4754dbdcc6984bde3780/llvm/lib/Target/AIR/AIRWriter/FunctionWriter.cpp) emits blocks in reverse postorder and uses restricted operation flags. [BitcodeEmitter](https://github.com/imperatormk/llvm-project/blob/d817b702abff09aebf2f4754dbdcc6984bde3780/llvm/lib/Target/AIR/AIRWriter/BitcodeEmitter.cpp) has special attribute handling for matrix intrinsics. The ordinary AIR declarations in these tests lost their attribute groups. LLVM's reader restores attributes on some LLVM intrinsics.

**Verified across 275 strict archive checks.** These are controlled variants of a small set, with repeated controls. The [audit](direct/scripts/attr_summary.py) compares the extracted main and the separate text prefix. There is no claim that the bytes equal every runtime relocation. The fields f0 and f14 remain [proxies](PRESSURE.md).

| Isolated change | Observation on this M5 Pro |
|---|---|
| [Floating-point permissions](direct/raw/attributes/control-native-all.csv) | No observed main change from removing `reassoc nsz arcp contract afn` in seven originals or restoring the uniform call flags in seven fork outputs. The latter omits 24 non-call sites on each MSC Resolve. Removing integer nowrap/exact alone also preserved all three MSC mains. |
| [Declaration attributes](direct/raw/attributes/groups-native-all.csv) | Removing `readnone` alone reproduced the full declaration removal in all four responsive graphs. Removing `argmemonly readonly writeonly` alone changed none of those four. Dropping `convergent` alone changed three. Compile-only controls here, since weakening convergence can change semantics. |
| [Loop prologue](direct/raw/attributes/loop-all.csv) | `-O2 -disable-lsr` and `-O0` gave the same AIR bitcode in all eight. At `-O2` the prologue reported 1–81 strength reductions per module. The switch also affects loop canonicalization. |
| [SCCP](direct/raw/attributes/fold-all.csv) | A private build reproduces both original prologue controls byte for byte in each graph. Disabling only this target fold changed the main in MatMul, with and without the prologue. All other mains agreed at fixed prologue settings even with 755 fewer comparisons on direct 9a6e. |
| [Block order](direct/raw/attributes/block-layout.csv) | All direct graphs already used reverse postorder. The two MSC Resolve graphs had five switches each. LLVM 14 and 23 lower them to different block counts. That comparison cannot isolate ordering by itself. |

## Local names and pointer reconstruction

**Verified.** [Stripping and renaming](direct/scripts/attr_symbols.py) is local to SSA values, arguments and block labels. The tool checks that each readback normalizes to byte-identical LLVM 14 bitcode. [Only retaining argument names or only result names](direct/raw/attributes/split-native-all.csv) reproduced the unnamed main on all eight. Naming only blocks reproduced the fully named main on all eight, which differed from the unnamed main. A second equal-length spelling of the generated names gave the same result. The effect does not imply a universal naming rule. On the Apple pass outputs later in this study, removing the remaining labels did nothing in 21 controls.

**Verified.** For each direct graph the [opaque functions](direct/raw/attributes/opaque.csv) matched after normalizing local names, identity pointer casts in the same address space, the five floating-point flags, and predecessor comments with both prologue and late fold off. The comparison covers the function body. Separate controls matched the declaration groups and checked metadata. Adding the six AIR module limits and the data layout changed none of the five mains.

**Verified.** This left one unexplained main. In direct 9a6e, the [typed pointer experiment](direct/scripts/attr_views.py) retags 109 pointers loaded from the constant descriptor table as pointers to 32-bit words. It restores a byte view immediately before each of 1,252 byte-offset GEPs. A separate arm duplicates 784 word casts at their consumers. These operations preserve integer offsets, address spaces and the normalized opaque function. Four HairOnly atomic consumers need a distinct case. The tool rejected those uses before dispatch until the case was explicit.

The [retagged 9a6e](direct/raw/attributes/map-native-all.csv) alone reproduces the remaining fork body and prefix, 277,830 → 277,938 main bytes and f14 1664 → 1648. Duplicating casts alone preserves the original body. Sibling 2302 changes its prefix while its main stays equal. Cross-packing and reprinting controls exclude a wrapper-only cause. The Apple compiler's mechanism is unresolved.

**Preliminary.** In [11 Resolve cases](direct/raw/attributes/views-rt/pairs.csv) the four direct arms passed 132 exact output comparisons against the CPU on slots 290 and 292. At 256 groups, switching to the word view cost a median 0.75% over the two orders and both reuse settings on 9a6e. The equivalent-code duplication control was +0.03%. The corresponding numbers on 2302 were +0.06% and −0.05%. A smaller frame field was insufficient to predict a gain.

## Does the loop effect transfer?

**Verified scope.** [Apple pass traces](direct/raw/attributes/oldloop-build.csv) show `loop-reduce` first invokes loop simplification and loop-closed SSA (LCSSA). The [seven MSC controls](direct/raw/attributes/oldloop-native-all.csv) include original, verify-only, prerequisites, and full chain. On each HairOnly the prerequisites alone add seven branches and 78 phi nodes without changing the native main. They change the original MatMul main. The reduction itself changes all seven mains. Use a prerequisite-only arm to isolate that last pass on MSC. The direct comparison includes any loop preparation enabled by the fork's prologue switch.

**Preliminary GPU results.** Positive changes mean longer elapsed time. Values in a cell are the two submission orders. Compare the direct fork internally, independently of the [automatic barriers](LLVM-WRITER.md). The programs, fixtures and raw reports are under [attributes](direct/raw/attributes/).

| Workload | Change enabled | First comparison | Opposite order |
|---|---|---:|---:|
| Direct K1536 | [Fold, no LSR](direct/raw/attributes/fold0-pr.csv) | −1.79% | −1.91% |
| Direct K1536 | [Fold after LSR](direct/raw/attributes/fold1-pr.csv) | −1.19% | −0.46% |
| Direct K1536 | [LSR, no fold](direct/raw/attributes/loop0-pr.csv) | −0.71% | −1.53% |
| Direct K1536 | [LSR with fold](direct/raw/attributes/loop1-pr.csv) | +0.77% | +0.51% |
| Direct HairOnly full | [LSR with fold](direct/raw/attributes/hair-pr.csv) | +5.58% | +4.41% |
| Same, fresh run | [LSR with fold](direct/raw/attributes/pair-repeat.csv) | +2.34% | +1.30% |
| Direct HairOnly full | [Add labels and names only](direct/raw/attributes/pair-labels.csv) | +0.27% | −0.05% |
| MSC K1536 original | [LSR after prerequisites](direct/raw/attributes/pair-reduce.csv) | −0.08% | +16.13% |
| MSC K1536 optimized | [LSR after prerequisites](direct/raw/attributes/pair-srv.csv) | +0.87% | −0.12% |
| MSC HairOnly full | [LSR after prerequisites](direct/raw/attributes/pair-hairclosed.csv) | +0.60% | +0.71% |
| MSC two-slot full | [LSR after prerequisites](direct/raw/attributes/pair-votes.csv) | +5.23% | +3.96% |
| MSC two-slot multi | Same | +3.73% | +4.31% |

**Verified.** All 154 MatMul and 60 HairOnly pairs matched bitwise. All 84 ordinary MatMul cases passed the wider replay checks. The 70 exceptional MatMul cases still differ from other comparison arms, including numerical oracles. Pairwise agreement there gives no independent validation of exceptional behavior. One label-only multi-light pair ran about twice as long in both arms. In the two-slot lighting case, the contained pass removed 1,102 main bytes while f14 rose 352 → 384. Timing on full coverage moved from 585.60 to 616.21 µs and 591.25 to 614.67 µs. The smaller image was slower here. The role of spilling remains a hypothesis.

**Verified correctness, preliminary timing.** The [intact RT comparison](direct/raw/attributes/loop-rt/) used distinct MSC and direct libraries, matched heaps and dispatches, both orders and eleven timed samples after trial zero. The 11 Resolve cases include 132 exact CPU comparisons at 1 or 256 groups. Across two programs, 22 paired medians per route were negative. Median of the within-trial percentage changes by case and order was −1.27% MSC and −0.69% direct. Computing ratios of medians instead gives −1.17% and −0.69%. These are correlated observations. The 320 Gather surface checks use the previous GPU as oracle given the earlier CPU disagreement. Its paired results change sign with order. See [summary and ranges](direct/raw/attributes/effects.csv).

## Reproduce

Start from the [writer build and inputs](LLVM-WRITER.md#reproduce) on the study machine. Run from `research/`. Use `bash direct/scripts/attr_audit.sh` and `python3 direct/scripts/attr_summary.py audit` for the retained outputs. Fresh runs below assume separate empty `direct/{raw,artifacts}/attributes` folders. The private compiler build uses retained objects from `explicit`. It leaves the fork's source tree unchanged.

```bash
export PATH="$(dirname "$(xcrun -f metal-as)"):$PATH"
j=direct/scripts
air/scripts/py "$j/attr_case.py" run
air/scripts/py "$j/attr_native.py" run
python3 "$j/attr_capture.py" run control
air/scripts/py "$j/attr_prologue.py" run
python3 "$j/attr_capture.py" run loop
python3 "$j/attr_build.py"
air/scripts/py "$j/attr_fold.py" run
python3 "$j/attr_capture.py" run fold
air/scripts/py "$j/attr_groups.py" run groups
air/scripts/py "$j/attr_order.py" run
air/scripts/py "$j/attr_symbols.py" run symbols
air/scripts/py "$j/attr_symbols.py" run split
air/scripts/py "$j/attr_pointer.py" run
air/scripts/py "$j/attr_views.py" run
air/scripts/py "$j/attr_oldloop.py" run
for panel in groups block symbols split pointer map oldloop; do
    python3 "$j/attr_capture.py" run "$panel"
done
for panel in replay transfer rt view_rt summary; do
    python3 "$j/attr_$panel.py" run
done
```

**Limits.** The name, typed pointer and attribute editors require these verified single-entry shapes. No general-purpose metadata rewriter is implied. The diagnostic edits that weaken convergence must stay compile-only. Follow-on passes should keep existing synchronization, resource types, calling conventions and flags unless a separate proof permits changing them.
