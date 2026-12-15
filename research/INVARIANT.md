# Immutable argument-table fields across barriers

## Isolated M5 Pro test

**Verified.** A synthetic Tier 2 argument table contains a device pointer at byte 4096. Its storage never changes. In [four layouts](agx/raw/memory/base-alias.csv) without a barrier, `device const Table &` and `constant Table &` can yield the same main. The device path loads two words at word 1024 in the prefix. The constant path uses the setup record described [here](RESOURCE-BASE.md).

Put either a threadgroup barrier (none, threadgroup or device memory) or a SIMD-group device barrier between two uses. The device library now has two AIR pointer loads and no such prefix read. Its constant counterpart has one load. Holding the pointer in an MSL variable recovers one load in main. This survives removing all intervening stores in the longer fixtures below.

**Verified with Apple tools.** [192 pass probes](air/raw/table/passes.csv) cross 16 layouts/scopes with no annotation, annotation on the second pointer read or both, and four pass choices. Without a promise, GVN and both EarlyCSE modes keep two loads in 48/48 trials. With either promise, these passes reduce to one in 96/96. Verify alone keeps two. [The experiment](air/scripts/table_ir.py) uses the same typed field address throughout. It preserves all barriers.

[80 modified libraries](air/raw/table/results.csv) passed two independent full-buffer executions apiece. Repack and unannotated GVN reproduce the original main. Explicit SSA reuse, flag alone and flag plus GVN all reproduce the explicit MSL hold in the short pair. In particular the final compiler can exploit `!invariant.load` on its own. The explicit fold is scoped to these exact fixtures.

The [LLVM invariant.load rule](https://llvm.org/docs/LangRef.html#invariant-load-metadata) requires a constant value wherever the location is dereferenceable. A read-only access path, a synchronization operation or a repeated address alone cannot establish the rule. These hosts allocate and initialize one stable field, keep pointees alive and declare residency. The flag applies to the address stored in the table. It says nothing about the data it points to.

## Repeated reads

[Unrolled kernels](air/scripts/table_repeat.py) mix N distinct scalar data reads into a checksum over the same 8,192-word region. There are N−1 barriers and one output store. Each arm has the same pointer table and bindings. [48 libraries](air/raw/table/repeat-native.csv) were checked on two patterns. Across [752 candidate windows](air/raw/table/windows.csv) in the archived mains, the device variant has N two-word pointer candidates and the flagged and explicit-hold variants have one each. Exact long-byte matching undercounts. [All 12 long-form flagged mains](air/raw/table/counts.csv) differ from the explicit hold despite equal candidate counts, prefix, metadata and relocation records. These are contextual checks rather than a disassembler.

**Preliminary GPU times.** [Ordered timestamps](air/raw/table/times/) for four rotating arms, both initial orders, four scopes and two sizes. 64 lanes per group. All 2,304 dispatches passed CPU checks including 64 guard words. Trial zero excluded. Values are medians of eight panel medians. Percentages are median paired changes within a panel before aggregation. [Effect ranges and win counts](air/raw/table/effects.csv).

| Groups | N | Unchanged µs | Constant table | AIR flag | Explicit MSL hold |
|---:|---:|---:|---:|---:|---:|
| 4,096 | 2 | 20.04 | −1.97% | −0.63% | 0.00% |
| 4,096 | 8 | 25.96 | −26.63% | −23.25% | −22.81% |
| 4,096 | 24 | 59.81 | −31.92% | −30.39% | −30.16% |
| 512 | 2 | 10.56 | −6.41% | −2.32% | −2.22% |
| 512 | 8 | 15.21 | −16.92% | −14.23% | −13.02% |
| 512 | 24 | 16.96 | −19.83% | −17.95% | −16.34% |

All eight panels improve for the long cases. The two-read case at scale is close to flat. These are deliberately repeated immutable reads on synthetic inputs. The experiment does not by itself show an opportunity in WinMac.

Run `bash air/scripts/table_audit.sh` after `bash agx/scripts/base_audit.sh`. Use `run` on fresh output to build the hosts, create the programs and retime. The saved [audit log](air/raw/table/audit.log) and [runner](air/scripts/table_clock.py) cover archived code, timing order, correctness reports and retained outputs.

**Transfer result.** The [full scan](CORPUS.md) finds no device-stored pointer in the 770 emitted MSC libraries. The 44-program native ablation does not support applying this transformation to WinMac.
